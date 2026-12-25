//! Pin assignment. It matches hardware/electronics/pinout.csv, and a test there checks it.

use embassy_rp::adc::{Adc, Blocking, Channel, Config};
use embassy_rp::gpio::{Input, Level, Output, Pull};
use embassy_rp::peripherals::*;
use embassy_rp::Peri;
use embassy_time::{block_for, Duration};
use gamepad_core::buttons::{Button, BUTTON_COUNT};
use gamepad_core::engine::RawInputs;

pub struct Pins {
    pub adc: Peri<'static, ADC>,
    pub b: Peri<'static, PIN_0>,
    pub a: Peri<'static, PIN_1>,
    pub y: Peri<'static, PIN_2>,
    pub x: Peri<'static, PIN_3>,
    pub r1: Peri<'static, PIN_4>,
    pub jack: Peri<'static, PIN_18>,
    pub r4: Peri<'static, PIN_11>,
    pub r3: Peri<'static, PIN_12>,
    pub led: Peri<'static, PIN_13>,
    pub menu: Peri<'static, PIN_14>,
    pub home: Peri<'static, PIN_15>,
    pub view: Peri<'static, PIN_16>,
    pub share: Peri<'static, PIN_17>,
    pub right: Peri<'static, PIN_6>,
    pub left: Peri<'static, PIN_7>,
    pub down: Peri<'static, PIN_8>,
    pub up: Peri<'static, PIN_9>,
    pub l4: Peri<'static, PIN_22>,
    pub l3: Peri<'static, PIN_23>,
    pub l1: Peri<'static, PIN_24>,
    pub mux: Peri<'static, PIN_25>,
    pub adc_a: Peri<'static, PIN_26>,
    pub adc_b: Peri<'static, PIN_27>,
    pub adc_c: Peri<'static, PIN_28>,
    pub adc_d: Peri<'static, PIN_29>,
}

pub struct Board {
    adc: Adc<'static, Blocking>,
    /// Left x, left y, then two inputs that `mux` switches: the triggers when it is low,
    /// and right x and right y when it is high.
    analog: [Channel<'static>; 4],
    mux: Output<'static>,
    /// Every switch pulls its pin to ground.
    switches: [(Button, Input<'static>); BUTTON_COUNT],
    led: Output<'static>,
    /// A contact in the headphone jack. It rests on ground until a plug lifts it.
    jack: Input<'static>,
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
                Channel::new_pin(p.adc_a, Pull::None),
                Channel::new_pin(p.adc_b, Pull::None),
                Channel::new_pin(p.adc_c, Pull::None),
                Channel::new_pin(p.adc_d, Pull::None),
            ],
            mux: Output::new(p.mux, Level::Low),
            switches: switches![
                A a, B b, X x, Y y, L1 l1, R1 r1, L3 l3, R3 r3, View view, Menu menu, Home home,
                Share share, Up up, Down down, Left left, Right right, L4 l4, R4 r4,
            ],
            led: Output::new(p.led, Level::Low),
            jack: Input::new(p.jack, Pull::Up),
        }
    }

    pub fn read(&mut self) -> RawInputs {
        let mut raw = RawInputs::default();
        for (button, pin) in &self.switches {
            if pin.is_low() {
                raw.buttons |= button.mask();
            }
        }
        self.select(Level::Low);
        raw.analog[0] = self.sample(0);
        raw.analog[1] = self.sample(1);
        raw.analog[4] = self.sample(2);
        raw.analog[5] = self.sample(3);
        self.select(Level::High);
        raw.analog[2] = self.sample(2);
        raw.analog[3] = self.sample(3);
        raw
    }

    /// Points the two shared inputs at the triggers (low) or the right stick (high).
    /// The filter capacitors sit before the switch, so the inputs settle in well under 2 us.
    fn select(&mut self, level: Level) {
        self.mux.set_level(level);
        block_for(Duration::from_micros(2));
    }

    /// The mean of four readings, which halves the noise. All six signals take about 50 us
    /// of the 1 ms tick. A failed reading counts as the middle, so a stick can't jump.
    fn sample(&mut self, input: usize) -> u16 {
        let channel = &mut self.analog[input];
        let sum: u16 = (0..4)
            .map(|_| self.adc.blocking_read(channel).unwrap_or(2048))
            .sum();
        sum / 4
    }

    pub fn headphones_plugged(&self) -> bool {
        self.jack.is_high()
    }

    pub fn set_led(&mut self, on: bool) {
        self.led.set_level(on.into());
    }
}
