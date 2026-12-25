//! Hardware side of the controller: reads the pins, and talks USB.
//! All decisions about input live in `gamepad-core`, where they are tested.
#![no_std]
#![no_main]

mod audio;
mod board;
mod store;
mod update_mode;

use core::cell::RefCell;

use board::Board;
use embassy_executor::Spawner;
use embassy_futures::join::join4;
use embassy_rp::{bind_interrupts, dma, peripherals, pio, usb};
use embassy_time::{Duration, Instant, Ticker, Timer};
use embassy_usb::class::hid::{self, HidBootProtocol, HidReaderWriter, HidSubclass, HidWriter};
use embassy_usb::class::uac1::speaker;
use gamepad_core::audio::PlugWatch;
use gamepad_core::engine::{Engine, Event};
use gamepad_core::protocol::{self, Action, MESSAGE_LEN};
use gamepad_core::report::{self, REPORT_LEN};
use panic_reset as _;
use store::Store;

/// 0x1209:0x0001 is the pid.codes number for private testing. It must be replaced with
/// the company's own numbers before any unit leaves the lab.
const USB_VID: u16 = 0x1209;
const USB_PID: u16 = 0x0001;
const VERSION: [u8; 3] = [0, 1, 0];
/// An unchanged report is repeated this often, so that a host that missed one catches up.
const REPEAT: Duration = Duration::from_millis(100);

bind_interrupts!(struct Irqs {
    USBCTRL_IRQ => usb::InterruptHandler<peripherals::USB>;
    PIO0_IRQ_0 => pio::InterruptHandler<peripherals::PIO0>;
    DMA_IRQ_0 => dma::InterruptHandler<peripherals::DMA_CH0>;
});

#[embassy_executor::main]
async fn main(_spawner: Spawner) {
    let p = embassy_rp::init(Default::default());

    let driver = usb::Driver::new(p.USB, Irqs);
    let mut board = Board::new(board::Pins {
        adc: p.ADC,
        b: p.PIN_0,
        a: p.PIN_1,
        y: p.PIN_2,
        x: p.PIN_3,
        r1: p.PIN_4,
        jack: p.PIN_18,
        r4: p.PIN_11,
        r3: p.PIN_12,
        led: p.PIN_13,
        menu: p.PIN_14,
        home: p.PIN_15,
        view: p.PIN_16,
        share: p.PIN_17,
        right: p.PIN_6,
        left: p.PIN_7,
        down: p.PIN_8,
        up: p.PIN_9,
        l4: p.PIN_22,
        l3: p.PIN_23,
        l1: p.PIN_24,
        mux: p.PIN_25,
        adc_a: p.PIN_26,
        adc_b: p.PIN_27,
        adc_c: p.PIN_28,
        adc_d: p.PIN_29,
    });
    // The pull-up needs a moment to lift the jack's contact.
    Timer::after_millis(5).await;
    let plugged = board.headphones_plugged();
    let (store, settings) = Store::open(p.FLASH);
    let store = RefCell::new(store);
    let engine = RefCell::new(Engine::new(settings));

    let mut usb_config = embassy_usb::Config::new(USB_VID, USB_PID);
    usb_config.manufacturer = Some("Prototype");
    usb_config.product = Some("Mobile Controller");
    usb_config.max_power = 100;

    let (mut config_buf, mut bos_buf, mut msos_buf, mut control_buf) =
        ([0; 320], [0; 64], [0; 64], [0; 64]);
    let (mut pad_state, mut setup_state) = (hid::State::new(), hid::State::new());
    let mut speaker_state = speaker::State::new();
    let mut builder = embassy_usb::Builder::new(
        driver,
        usb_config,
        &mut config_buf,
        &mut bos_buf,
        &mut msos_buf,
        &mut control_buf,
    );
    let mut pad = HidWriter::<_, REPORT_LEN>::new(
        &mut builder,
        &mut pad_state,
        hid_config(report::DESCRIPTOR, 1),
    );
    let setup = HidReaderWriter::<_, MESSAGE_LEN, MESSAGE_LEN>::new(
        &mut builder,
        &mut setup_state,
        hid_config(protocol::DESCRIPTOR, 10),
    );
    let speaker = plugged.then(|| audio::Usb::new(&mut builder, &mut speaker_state));
    let mut device = builder.build();
    if plugged {
        audio::start(audio::Pins {
            pio: p.PIO0,
            dma: p.DMA_CH0,
            data: p.PIN_19,
            bit_clock: p.PIN_20,
            word_clock: p.PIN_21,
        });
    }

    let save = || store.borrow_mut().save(&engine.borrow().settings);

    let play = async {
        let mut ticker = Ticker::every(Duration::from_millis(1));
        let mut last = [0; REPORT_LEN];
        let mut plug = PlugWatch::new(plugged);
        let mut sent_at = Instant::now();
        loop {
            ticker.next().await;
            if plug.changed(board.headphones_plugged()) {
                // Start again, with or without the speaker.
                cortex_m::peripheral::SCB::sys_reset();
            }
            let raw = board.read();
            let (state, event) = engine.borrow_mut().tick(raw);
            if event == Some(Event::CalibrationDone) {
                save();
                ticker.reset();
            }
            board.set_led(engine.borrow().is_calibrating());

            let report = state.to_report();
            if report != last || sent_at.elapsed() >= REPEAT {
                let started = Instant::now();
                match pad.write(&report).await {
                    Ok(()) => last = report,
                    // Unplugged or not configured yet.
                    Err(_) => pad.ready().await,
                }
                sent_at = Instant::now();
                if started.elapsed() > Duration::from_millis(2) {
                    // The host was not polling. Go on from now instead of catching up.
                    ticker.reset();
                }
            }
        }
    };

    let configure = async {
        let (mut reader, mut writer) = setup.split();
        let mut buf = [0; MESSAGE_LEN];
        loop {
            let Ok(n) = reader.read(&mut buf).await else {
                reader.ready().await;
                continue;
            };
            let (answer, action) = protocol::handle(&mut engine.borrow_mut(), VERSION, &buf[..n]);
            if action == Action::Save {
                save();
            }
            let _ = writer.write(&answer).await;
            if action == Action::EnterUpdateMode {
                update_mode::request();
            }
        }
    };

    let sound = async {
        if let Some(speaker) = speaker {
            speaker.run().await;
        }
    };

    join4(device.run(), play, configure, sound).await;
}

fn hid_config<'a>(descriptor: &'a [u8], poll_ms: u8) -> hid::Config<'a> {
    hid::Config {
        report_descriptor: descriptor,
        request_handler: None,
        poll_ms,
        max_packet_size: 64,
        hid_subclass: HidSubclass::No,
        hid_boot_protocol: HidBootProtocol::None,
    }
}
