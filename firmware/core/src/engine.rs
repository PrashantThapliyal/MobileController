//! One tick of the controller: raw readings in, USB report out.

use crate::buttons::{apply_rear_map, Button, Chord, Debouncer};
use crate::calibration::Calibrator;
use crate::link::{LeftInputs, LEFT_MASK};
use crate::report::GamepadState;
use crate::settings::Settings;
use crate::shaping::TriggerSwitch;

/// Ticks are 1 ms, the shortest interval of a full-speed USB device.
pub const DEBOUNCE_TICKS: u8 = 5;
const CHORD_TICKS: u16 = 3000;

/// Everything read from the hardware in one tick.
#[derive(Clone, Copy, Debug, Default)]
pub struct RawInputs {
    /// Mask of [`Button`]s, 1 = pressed.
    pub buttons: u32,
    /// Left x, left y, right x, right y, left trigger, right trigger.
    pub analog: [u16; 6],
    /// The left grip has stopped sending, so its values above mean nothing.
    pub left_missing: bool,
}

impl RawInputs {
    /// Adds what the left grip sent, or marks it as missing.
    pub fn set_left(&mut self, left: Option<LeftInputs>) {
        self.left_missing = left.is_none();
        let left = left.unwrap_or_default();
        self.buttons = self.buttons & !LEFT_MASK | left.buttons;
        [self.analog[0], self.analog[1], self.analog[4]] = left.analog;
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Event {
    CalibrationStarted,
    /// The new calibration is in use and should be saved.
    CalibrationDone,
    /// The controls were not moved far enough, and the old calibration stays.
    CalibrationFailed,
}

pub struct Engine {
    pub settings: Settings,
    debouncer: Debouncer,
    switches: [TriggerSwitch; 2],
    chord: Chord,
    calibrator: Option<Calibrator>,
    last_raw: RawInputs,
}

impl Engine {
    pub fn new(settings: Settings) -> Self {
        Self {
            settings,
            debouncer: Debouncer::new(DEBOUNCE_TICKS),
            switches: Default::default(),
            chord: Chord::new(
                Button::View.mask() | Button::Menu.mask() | Button::Home.mask(),
                CHORD_TICKS,
            ),
            calibrator: None,
            last_raw: RawInputs::default(),
        }
    }

    pub fn last_raw(&self) -> &RawInputs {
        &self.last_raw
    }

    pub fn is_calibrating(&self) -> bool {
        self.calibrator.is_some()
    }

    /// Starts calibration, or finishes the one that is running. The user can do the same
    /// without an app by holding View, Menu and Home for three seconds.
    pub fn toggle_calibration(&mut self) -> Event {
        match self.calibrator.take() {
            None => {
                self.calibrator = Some(Calibrator::new());
                Event::CalibrationStarted
            }
            Some(c) => match c.finish() {
                Some((axes, triggers)) => {
                    self.settings.axes = axes;
                    self.settings.trigger_cal = triggers;
                    Event::CalibrationDone
                }
                None => Event::CalibrationFailed,
            },
        }
    }

    pub fn tick(&mut self, raw: RawInputs) -> (GamepadState, Option<Event>) {
        self.last_raw = raw;
        let pressed = self.debouncer.update(raw.buttons);
        let event = self
            .chord
            .update(pressed)
            .then(|| self.toggle_calibration());

        if let Some(c) = &mut self.calibrator {
            // Games must not see the sticks being circled.
            if !raw.left_missing {
                c.update(&raw.analog);
            }
            return (GamepadState::default(), event);
        }

        let s = &self.settings;
        let p = &s.profile;
        // A grip that has gone silent reads as released, so that nothing stays held down.
        let missing = |i: usize| raw.left_missing && matches!(i, 0 | 1 | 4);
        let axis = |i: usize| match missing(i) {
            true => 0,
            false => s.axes[i].apply(raw.analog[i]),
        };
        let trigger = |i: usize| match missing(4 + i) {
            true => 0,
            false => p.triggers[i].apply(s.trigger_cal[i].apply(raw.analog[4 + i])),
        };
        let triggers = (trigger(0), trigger(1));
        let state = GamepadState {
            buttons: apply_rear_map(pressed, p.l4, p.r4),
            left: p.sticks[0].apply(axis(0), axis(1)),
            right: p.sticks[1].apply(axis(2), axis(3)),
            triggers,
            l2: self.switches[0].update(triggers.0),
            r2: self.switches[1].update(triggers.1),
        };
        (state, event)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    const REST: [u16; 6] = [2048, 2048, 2048, 2048, 900, 900];

    fn tick(e: &mut Engine, buttons: u32, analog: [u16; 6]) -> (GamepadState, Option<Event>) {
        e.tick(RawInputs {
            buttons,
            analog,
            left_missing: false,
        })
    }

    #[test]
    fn at_rest_nothing_is_reported() {
        let mut e = Engine::new(Settings::DEFAULT);
        assert_eq!(tick(&mut e, 0, REST).0, GamepadState::default());
    }

    #[test]
    fn inputs_reach_the_report_on_the_same_tick() {
        let mut e = Engine::new(Settings::DEFAULT);
        let (s, _) = tick(
            &mut e,
            Button::B.mask() | Button::R4.mask(),
            [3495, 2048, 2048, 600, 900, 3200],
        );
        assert_eq!(s.buttons, Button::B.mask() | Button::R3.mask());
        assert_eq!((s.left, s.right), ((32767, 0), (0, -32767)));
        assert_eq!((s.triggers, s.l2, s.r2), ((0, 255), false, true));
    }

    #[test]
    fn a_silent_left_grip_lets_go_and_the_right_grip_goes_on() {
        let mut e = Engine::new(Settings::DEFAULT);
        let mut raw = RawInputs {
            buttons: Button::A.mask(),
            analog: [0, 0, 3495, 2048, 0, 3200],
            left_missing: false,
        };
        raw.set_left(Some(LeftInputs {
            buttons: Button::L1.mask(),
            analog: [3495, 2048, 3200],
        }));
        let (s, _) = e.tick(raw);
        assert_eq!((s.left, s.right), ((32767, 0), (32767, 0)));
        assert_eq!(s.triggers, (255, 255));
        assert_eq!(s.buttons, Button::A.mask() | Button::L1.mask());

        raw.set_left(None);
        for _ in 0..DEBOUNCE_TICKS {
            e.tick(raw);
        }
        let (s, _) = e.tick(raw);
        assert_eq!((s.left, s.right), ((0, 0), (32767, 0)));
        assert_eq!((s.triggers, s.l2), ((0, 255), false));
        assert_eq!(s.buttons, Button::A.mask());
    }

    #[test]
    fn calibration_by_button_chord() {
        let mut e = Engine::new(Settings::DEFAULT);
        let chord = Button::View.mask() | Button::Menu.mask() | Button::Home.mask();
        let hold = |e: &mut Engine| {
            (0..CHORD_TICKS + 10)
                .filter_map(|_| tick(e, chord, REST).1)
                .collect::<Vec<_>>()
        };
        assert_eq!(hold(&mut e), [Event::CalibrationStarted]);
        for _ in 0..10 {
            tick(&mut e, 0, REST);
        }
        // Moves are hidden from the game meanwhile.
        assert_eq!(
            tick(&mut e, 0, [300, 300, 300, 300, 900, 900]).0,
            GamepadState::default()
        );
        tick(&mut e, 0, [3800, 3800, 3800, 3800, 3500, 3500]);
        assert_eq!(hold(&mut e), [Event::CalibrationDone]);
        assert_eq!(e.settings.axes[0].center, 2048);
        assert!(e.settings.axes[0].max > 3700);
    }

    #[test]
    fn failed_calibration_changes_nothing() {
        let mut e = Engine::new(Settings::DEFAULT);
        assert_eq!(e.toggle_calibration(), Event::CalibrationStarted);
        for _ in 0..100 {
            tick(&mut e, 0, REST);
        }
        assert_eq!(e.toggle_calibration(), Event::CalibrationFailed);
        assert_eq!(e.settings, Settings::DEFAULT);
        assert!(!e.is_calibrating());
    }
}
