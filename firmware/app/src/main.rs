//! Hardware side of the controller: reads the pins, and talks USB.
//! All decisions about input live in `gamepad-core`, where they are tested.
#![no_std]
#![no_main]

mod board;
mod store;
mod update_mode;

use core::cell::RefCell;

use board::Board;
use embassy_executor::Spawner;
use embassy_futures::join::join3;
use embassy_stm32::rcc::{mux, Hsi, Hsi48Config, HsiKerDiv, HsiSysDiv};
use embassy_stm32::{bind_interrupts, peripherals, usb};
use embassy_time::{Duration, Instant, Ticker};
use embassy_usb::class::hid::{self, HidBootProtocol, HidReaderWriter, HidSubclass, HidWriter};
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
    USB_DRD_FS => usb::InterruptHandler<peripherals::USB>;
});

#[embassy_executor::main]
async fn main(_spawner: Spawner) {
    update_mode::enter_if_requested();

    let mut config = embassy_stm32::Config::default();
    config.rcc.hsi = Some(Hsi {
        sys_div: HsiSysDiv::DIV1,
        ker_div: HsiKerDiv::DIV3,
    });
    // USB runs without a crystal: the oscillator is trimmed against the host's frames.
    config.rcc.hsi48 = Some(Hsi48Config {
        sync_from_usb: true,
    });
    config.rcc.mux.usbsel = mux::Usbsel::HSI48;
    let p = embassy_stm32::init(config);

    let driver = usb::Driver::new(p.USB, Irqs, p.PA12, p.PA11);
    let mut board = Board::new(board::Pins {
        adc: p.ADC1,
        left_x: p.PA0,
        left_y: p.PA1,
        left_trigger: p.PA2,
        right_x: p.PA3,
        right_y: p.PA4,
        right_trigger: p.PA5,
        a: p.PB0,
        b: p.PB1,
        x: p.PB2,
        y: p.PB10,
        r1: p.PB11,
        r3: p.PB12,
        menu: p.PB13,
        home: p.PB14,
        r4: p.PB15,
        l1: p.PA8,
        l3: p.PC6,
        view: p.PC7,
        l4: p.PD0,
        up: p.PD1,
        down: p.PD2,
        left: p.PD3,
        right: p.PB3,
        share: p.PB4,
        led: p.PB5,
    });
    let (store, settings) = Store::open(p.FLASH);
    let store = RefCell::new(store);
    let engine = RefCell::new(Engine::new(settings));

    let mut usb_config = embassy_usb::Config::new(USB_VID, USB_PID);
    usb_config.manufacturer = Some("Prototype");
    usb_config.product = Some("Mobile Controller");
    usb_config.max_power = 100;

    let (mut config_buf, mut bos_buf, mut msos_buf, mut control_buf) =
        ([0; 256], [0; 64], [0; 64], [0; 64]);
    let (mut pad_state, mut setup_state) = (hid::State::new(), hid::State::new());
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
    let mut device = builder.build();

    let save = || store.borrow_mut().save(&engine.borrow().settings);

    let play = async {
        let mut ticker = Ticker::every(Duration::from_millis(1));
        let mut last = [0; REPORT_LEN];
        let mut sent_at = Instant::now();
        loop {
            ticker.next().await;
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

    join3(device.run(), play, configure).await;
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
