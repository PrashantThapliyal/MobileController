//! Headphone sound: a USB speaker whose samples go to the converter chip beside the jack.
//!
//! The controller only shows itself as a speaker while a plug is in the jack. Otherwise the phone
//! would send its sound to an empty jack. A change restarts the chip, because a USB device
//! can't add or drop a function while it is connected.

use core::cell::RefCell;

use critical_section::Mutex;
use embassy_executor::InterruptExecutor;
use embassy_futures::join::join3;
use embassy_rp::interrupt::{InterruptExt, Priority};
use embassy_rp::peripherals::{DMA_CH0, PIN_19, PIN_20, PIN_21, PIO0, USB};
use embassy_rp::pio::Pio;
use embassy_rp::pio_programs::i2s::{PioI2sOut, PioI2sOutProgram};
use embassy_rp::{interrupt, usb, Peri};
use embassy_usb::class::uac1::speaker::{ControlMonitor, Feedback, Speaker, State, Stream, Volume};
use embassy_usb::class::uac1::{Channel, FeedbackRefresh, SampleWidth};
use embassy_usb::Builder;
use gamepad_core::audio::{self, Queue, FRAMES_PER_MS, MAX_PACKET_LEN, SAMPLE_RATE, UNITY};

type Driver<'d> = usb::Driver<'d, USB>;

static QUEUE: Mutex<RefCell<Queue>> = Mutex::new(RefCell::new(Queue::new()));
static EXECUTOR: InterruptExecutor = InterruptExecutor::new();

/// Runs `play`, so that reading the controls can't make the sound stutter.
#[interrupt]
unsafe fn SWI_IRQ_0() {
    EXECUTOR.on_interrupt()
}

pub struct Pins {
    pub pio: Peri<'static, PIO0>,
    pub dma: Peri<'static, DMA_CH0>,
    pub data: Peri<'static, PIN_19>,
    pub bit_clock: Peri<'static, PIN_20>,
    pub word_clock: Peri<'static, PIN_21>,
}

/// The USB side of the speaker.
pub struct Usb<'d> {
    stream: Stream<'d, Driver<'d>>,
    feedback: Feedback<'d, Driver<'d>>,
    control: ControlMonitor<'d>,
}

impl<'d> Usb<'d> {
    pub fn new(builder: &mut Builder<'d, Driver<'d>>, state: &'d mut State<'d>) -> Self {
        let (stream, feedback, control) = Speaker::new(
            builder,
            state,
            MAX_PACKET_LEN as u16,
            SampleWidth::Width2Byte,
            &[SAMPLE_RATE],
            &[Channel::LeftFront, Channel::RightFront],
            FeedbackRefresh::Period8Frames,
        );
        Self {
            stream,
            feedback,
            control,
        }
    }

    pub async fn run(self) {
        let Self {
            mut stream,
            mut feedback,
            control,
        } = self;
        let receive = async {
            let mut packet = [0; MAX_PACKET_LEN];
            loop {
                match stream.read_packet(&mut packet).await {
                    Ok(n) => with_queue(|queue| queue.push(&packet[..n])),
                    Err(_) => stream.wait_connection().await,
                }
            }
        };
        let correct_speed = async {
            loop {
                let value = with_queue(|queue| queue.feedback());
                if feedback.write_packet(&value).await.is_err() {
                    feedback.wait_connection().await;
                }
            }
        };
        let follow_volume = async {
            loop {
                control.changed().await;
                let gain = match control.volume(Channel::LeftFront) {
                    Some(Volume::Muted) => 0,
                    Some(Volume::DeciBel(db)) => audio::gain((db * 256.0) as i32),
                    None => UNITY,
                };
                with_queue(|queue| queue.set_gain(gain));
            }
        };
        join3(receive, correct_speed, follow_volume).await;
    }
}

fn with_queue<T>(f: impl FnOnce(&mut Queue) -> T) -> T {
    critical_section::with(|cs| f(&mut QUEUE.borrow_ref_mut(cs)))
}

/// Starts the clocks and the stream of samples to the converter chip.
pub fn start(pins: Pins) {
    interrupt::SWI_IRQ_0.set_priority(Priority::P2);
    let spawner = EXECUTOR.start(interrupt::SWI_IRQ_0);
    spawner.spawn(play(pins).unwrap());
}

#[embassy_executor::task]
async fn play(pins: Pins) {
    let Pio {
        mut common, sm0, ..
    } = Pio::new(pins.pio, crate::Irqs);
    let program = PioI2sOutProgram::new(&mut common);
    // 32 bits a channel makes the bit clock 64 times the sample rate, which the ES8156 also
    // accepts as its master clock.
    let mut out = PioI2sOut::new(
        &mut common,
        sm0,
        pins.dma,
        crate::Irqs,
        pins.data,
        pins.bit_clock,
        pins.word_clock,
        SAMPLE_RATE,
        32,
        &program,
    );
    out.start();
    let (mut now, mut next) = ([0; 2 * FRAMES_PER_MS], [0; 2 * FRAMES_PER_MS]);
    loop {
        let sending = out.write(&now);
        with_queue(|queue| queue.fill(&mut next));
        sending.await;
        core::mem::swap(&mut now, &mut next);
    }
}
