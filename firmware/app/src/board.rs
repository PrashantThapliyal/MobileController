//! Pin assignment. It matches hardware/electronics/pinout.csv, and a test there checks it.

use embassy_stm32::adc::{Adc, AdcChannel, AnyAdcChannel, Resolution, SampleTime};
use embassy_stm32::gpio::{Input, Level, Output, Pull, Speed};
use embassy_stm32::peripherals::*;
use embassy_stm32::Peri;
use gamepad_core::buttons::{Button, BUTTON_COUNT};
use gamepad_core::engine::RawInputs;

pub struct Pins {
    pub adc: Peri<'static, ADC1>,
    pub left_x: Peri<'static, PA0>,
    pub left_y: Peri<'static, PA1>,
    pub left_trigger: Peri<'static, PA2>,
    pub right_x: Peri<'static, PA3>,
    pub right_y: Peri<'static, PA4>,
    pub right_trigger: Peri<'static, PA5>,
    pub a: Peri<'static, PB0>,
    pub b: Peri<'static, PB1>,
    pub x: Peri<'static, PB2>,
    pub y: Peri<'static, PB10>,
    pub r1: Peri<'static, PB11>,
    pub r3: Peri<'static, PB12>,
    pub menu: Peri<'static, PB13>,
    pub home: Peri<'static, PB14>,
    pub r4: Peri<'static, PB15>,
    pub l1: Peri<'static, PA8>,
    pub l3: Peri<'static, PC6>,
    pub view: Peri<'static, PC7>,
    pub l4: Peri<'static, PD0>,
    pub up: Peri<'static, PD1>,
    pub down: Peri<'static, PD2>,
    pub left: Peri<'static, PD3>,
    pub right: Peri<'static, PB3>,
    pub share: Peri<'static, PB4>,
    pub led: Peri<'static, PB5>,
}

pub struct Board {
    adc: Adc<'static, ADC1>,
    /// Left x, left y, right x, right y, left trigger, right trigger.
    analog: [AnyAdcChannel<'static, ADC1>; 6],
    /// Every switch pulls its pin to ground.
    switches: [(Button, Input<'static>); BUTTON_COUNT],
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
            adc: Adc::new(p.adc, Resolution::BITS12),
            analog: [
                p.left_x.degrade_adc(),
                p.left_y.degrade_adc(),
                p.right_x.degrade_adc(),
                p.right_y.degrade_adc(),
                p.left_trigger.degrade_adc(),
                p.right_trigger.degrade_adc(),
            ],
            switches: switches![
                A a, B b, X x, Y y, L1 l1, R1 r1, L3 l3, R3 r3, View view, Menu menu, Home home,
                Share share, Up up, Down down, Left left, Right right, L4 l4, R4 r4,
            ],
            led: Output::new(p.led, Level::Low, Speed::Low),
        }
    }

    pub fn read(&mut self) -> RawInputs {
        let mut raw = RawInputs::default();
        for (button, pin) in &self.switches {
            if pin.is_low() {
                raw.buttons |= button.mask();
            }
        }
        for (channel, value) in self.analog.iter_mut().zip(&mut raw.analog) {
            // The mean of four readings halves the noise, and all six channels take well
            // under a tenth of the 1 ms tick.
            let sum: u16 = (0..4)
                .map(|_| self.adc.blocking_read(channel, SampleTime::CYCLES12_5))
                .sum();
            *value = sum / 4;
        }
        raw
    }

    pub fn set_led(&mut self, on: bool) {
        self.led.set_level(on.into());
    }
}
