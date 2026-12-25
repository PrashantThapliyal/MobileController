//! Reads the left grip's controls and sends them to the main chip, about 2,000 times a second.
//! The main chip does everything else: debouncing, calibration, shaping and USB.
//! The pins match hardware/electronics/left-pinout.csv, and a test there checks it.
#![no_std]
#![no_main]

use cortex_m_rt::entry;
use embedded_hal_02::adc::OneShot;
use embedded_hal_02::blocking::delay::DelayUs;
use embedded_hal_02::digital::v2::InputPin;
use embedded_hal_02::serial::Write;
use gamepad_core::buttons::Button;
use gamepad_core::link::{self, LeftInputs};
use panic_reset as _;
use py32f0xx_hal::adc::{Adc, AdcClockMode, AdcSampleTime};
use py32f0xx_hal::{pac, prelude::*, watchdog::Watchdog};

/// Pause between frames. Reading the controls and sending a frame takes another 0.2 ms or so.
const PAUSE_US: u16 = 300;

#[entry]
fn main() -> ! {
    let p = pac::Peripherals::take().unwrap();
    let core = cortex_m::Peripherals::take().unwrap();
    let mut flash = p.FLASH;
    let mut rcc = p.RCC.configure().sysclk(24.MHz()).freeze(&mut flash);
    // If anything below hangs, the chip starts again and the grip is back in a moment.
    let mut watchdog = Watchdog::new(&mut rcc, p.IWDG);
    watchdog.start(50.Hz().into());

    let gpioa = p.GPIOA.split(&mut rcc);
    let gpiob = p.GPIOB.split(&mut rcc);
    let gpiof = p.GPIOF.split(&mut rcc);

    let mut x = gpioa.pa0.into_analog();
    let mut y = gpioa.pa1.into_analog();
    let mut trigger = gpioa.pa4.into_analog();
    let mut adc = Adc::new(p.ADC, AdcClockMode::PclkDiv4, &mut rcc);
    adc.set_sample_time(AdcSampleTime::T_28);

    // Every switch pulls its pin to ground.
    let l1 = gpiof.pf1.into_pull_up_input();
    let l3 = gpioa.pa5.into_pull_up_input();
    let l4 = gpiof.pf0.into_pull_up_input();
    let view = gpioa.pa6.into_pull_up_input();
    let share = gpiob.pb7.into_pull_up_input();
    let up = gpioa.pa7.into_pull_up_input();
    let down = gpiob.pb6.into_pull_up_input();
    let left = gpiob.pb5.into_pull_up_input();
    let right = gpioa.pa12.into_pull_up_input();
    let switches: [(Button, &dyn InputPin<Error = _>); 9] = [
        (Button::L1, &l1),
        (Button::L3, &l3),
        (Button::L4, &l4),
        (Button::View, &view),
        (Button::Share, &share),
        (Button::Up, &up),
        (Button::Down, &down),
        (Button::Left, &left),
        (Button::Right, &right),
    ];

    let mut wire = p
        .USART1
        .tx(gpioa.pa2.into_alternate_af1(), link::BAUD.bps(), &mut rcc);
    let mut delay = core.SYST.delay(&mut rcc);

    loop {
        watchdog.feed();
        let mut inputs = LeftInputs::default();
        for (button, pin) in switches {
            if pin.is_low() == Ok(true) {
                inputs.buttons |= button.mask();
            }
        }
        // The mean of four readings, which halves the noise.
        let mut sum = [0u16; 3];
        for _ in 0..4 {
            sum[0] += nb::block!(adc.read(&mut x)).unwrap_or(2048);
            sum[1] += nb::block!(adc.read(&mut y)).unwrap_or(2048);
            sum[2] += nb::block!(adc.read(&mut trigger)).unwrap_or(0);
        }
        inputs.analog = sum.map(|s| s / 4);
        for byte in inputs.encode() {
            let _ = nb::block!(wire.write(byte));
        }
        delay.delay_us(PAUSE_US);
    }
}
