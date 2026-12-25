//! Pin assignment. It matches hardware/electronics/pinout.csv, and a test there checks it.

use embassy_rp::adc::{Adc, Blocking, Channel, Config};
use embassy_rp::gpio::{Input, Level, Output, Pull};
use embassy_rp::peripherals::*;
use embassy_rp::Peri;
use gamepad_core::buttons::Button;
use gamepad_core::engine::RawInputs;

pub struct Pins {
    pub adc: Peri<'static, ADC>,
    pub b: Peri<'static, PIN_0>,
    pub a: Peri<'static, PIN_1>,
    pub y: Peri<'static, PIN_2>,
    pub x: Peri<'static, PIN_3>,
    pub r1: Peri<'static, PIN_4>,
    pub r4: Peri<'static, PIN_11>,
    pub r3: Peri<'static, PIN_12>,
    pub led: Peri<'static, PIN_13>,
    pub menu: Peri<'static, PIN_14>,
    pub home: Peri<'static, PIN_15>,
    pub adc_rx: Peri<'static, PIN_26>,
    pub adc_ry: Peri<'static, PIN_27>,
    pub adc_rt: Peri<'static, PIN_28>,
}

pub struct Board {
    adc: Adc<'static, Blocking>,
    /// Right x, right y and right trigger.
    analog: [Channel<'static>; 3],
    /// Every switch pulls its pin to ground.
    switches: [(Button, Input<'static>); 9],
    led: Output<'static>,
}

impl Board {
    pub fn new(p: Pins) -> Self {
        macro_rules! switches {
            ($($button:ident $pin:ident),* $(,)?) => {
                [$((Button::$button, Input::new(p.$pin, Pull::Up))),*]
            };
        }
        Self {
            adc: Adc::new_blocking(p.adc, Config::default()),
            analog: [
                Channel::new_pin(p.adc_rx, Pull::None),
                Channel::new_pin(p.adc_ry, Pull::None),
                Channel::new_pin(p.adc_rt, Pull::None),
            ],
            switches: switches![
                A a, B b, X x, Y y, R1 r1, R3 r3, R4 r4, Menu menu, Home home,
            ],
            led: Output::new(p.led, Level::Low),
        }
    }

    /// Reads the right grip. The left grip sends its own readings, see `left_grip.rs`.
    pub fn read(&mut self) -> RawInputs {
        let mut raw = RawInputs::default();
        for (button, pin) in &self.switches {
            if pin.is_low() {
                raw.buttons |= button.mask();
            }
        }
        raw.analog[2] = self.sample(0);
        raw.analog[3] = self.sample(1);
        raw.analog[5] = self.sample(2);
        raw
    }

    /// The mean of four readings, which halves the noise. The three signals take about
    /// 25 us of the 1 ms tick. A failed reading counts as the middle, so a stick can't jump.
    fn sample(&mut self, input: usize) -> u16 {
        let channel = &mut self.analog[input];
        let sum: u16 = (0..4)
            .map(|_| self.adc.blocking_read(channel).unwrap_or(2048))
            .sum();
        sum / 4
    }

    pub fn set_led(&mut self, on: bool) {
        self.led.set_level(on.into());
    }
}
