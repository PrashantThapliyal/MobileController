//! Messages between the controller and the configuration page, over a second USB
//! interface, so that games only ever see a plain gamepad.
//!
//! Both directions use 32 bytes: a command, then its data. An answer repeats the
//! command and adds a status byte before its data.

use crate::engine::{Engine, Event};
use crate::settings::{Profile, Settings, PROFILE_LEN};

pub const MESSAGE_LEN: usize = 32;
pub const PROTOCOL_VERSION: u8 = 1;

/// A vendor-defined interface with one 32-byte message each way.
#[rustfmt::skip]
pub const DESCRIPTOR: &[u8] = &[
    0x06, 0x00, 0xFF, // Usage Page (Vendor Defined)
    0x09, 0x01,       // Usage (1)
    0xA1, 0x01,       // Collection (Application)
    0x15, 0x00,       //   Logical Minimum (0)
    0x26, 0xFF, 0x00, //   Logical Maximum (255)
    0x75, 0x08,       //   Report Size (8)
    0x95, 0x20,       //   Report Count (32)
    0x09, 0x01,       //   Usage (1)
    0x81, 0x02,       //   Input (Data, Variable, Absolute)
    0x09, 0x02,       //   Usage (2)
    0x91, 0x02,       //   Output (Data, Variable, Absolute)
    0xC0,             // End Collection
];

pub mod command {
    pub const INFO: u8 = 0x01;
    pub const GET_PROFILE: u8 = 0x02;
    pub const SET_PROFILE: u8 = 0x03;
    pub const SAVE: u8 = 0x04;
    pub const CALIBRATE: u8 = 0x05;
    pub const RAW: u8 = 0x06;
    pub const DEFAULTS: u8 = 0x07;
    pub const UPDATE_MODE: u8 = 0x7F;
}

pub mod status {
    pub const OK: u8 = 0;
    pub const UNKNOWN_COMMAND: u8 = 1;
    pub const BAD_DATA: u8 = 2;
    pub const CALIBRATION_STARTED: u8 = 3;
    pub const CALIBRATION_FAILED: u8 = 4;
}

/// Must follow UPDATE_MODE, so that a stray message can't stop the controller.
pub const UPDATE_KEY: [u8; 4] = *b"BOOT";

/// What the hardware side has to do after a message.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Action {
    None,
    Save,
    EnterUpdateMode,
}

pub fn handle(engine: &mut Engine, firmware: [u8; 3], msg: &[u8]) -> ([u8; MESSAGE_LEN], Action) {
    let mut out = [0; MESSAGE_LEN];
    let cmd = msg.first().copied().unwrap_or(0);
    let data = msg.get(1..).unwrap_or(&[]);
    let mut action = Action::None;
    out[0] = cmd;
    out[1] = match cmd {
        command::INFO => {
            out[2] = PROTOCOL_VERSION;
            out[3..6].copy_from_slice(&firmware);
            status::OK
        }
        command::GET_PROFILE => {
            out[2..2 + PROFILE_LEN].copy_from_slice(&engine.settings.profile.to_bytes());
            status::OK
        }
        command::SET_PROFILE => match Profile::from_bytes(data) {
            Some(p) => {
                engine.settings.profile = p;
                status::OK
            }
            None => status::BAD_DATA,
        },
        command::SAVE => {
            action = Action::Save;
            status::OK
        }
        command::CALIBRATE => match engine.toggle_calibration() {
            Event::CalibrationStarted => status::CALIBRATION_STARTED,
            Event::CalibrationFailed => status::CALIBRATION_FAILED,
            Event::CalibrationDone => {
                action = Action::Save;
                status::OK
            }
        },
        command::RAW => {
            let raw = engine.last_raw();
            for (i, v) in raw.analog.iter().enumerate() {
                out[2 + 2 * i..4 + 2 * i].copy_from_slice(&v.to_le_bytes());
            }
            out[14..18].copy_from_slice(&raw.buttons.to_le_bytes());
            status::OK
        }
        command::DEFAULTS => {
            // Keeps the calibration, which belongs to this unit's sensors.
            engine.settings.profile = Settings::DEFAULT.profile;
            status::OK
        }
        command::UPDATE_MODE if data.starts_with(&UPDATE_KEY) => {
            action = Action::EnterUpdateMode;
            status::OK
        }
        command::UPDATE_MODE => status::BAD_DATA,
        _ => status::UNKNOWN_COMMAND,
    };
    (out, action)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::buttons::Button;
    use crate::engine::RawInputs;

    fn send(e: &mut Engine, msg: &[u8]) -> ([u8; MESSAGE_LEN], Action) {
        handle(e, [1, 2, 3], msg)
    }

    #[test]
    fn info_reports_versions() {
        let mut e = Engine::new(Settings::DEFAULT);
        assert_eq!(
            send(&mut e, &[command::INFO]).0[..6],
            [1, 0, PROTOCOL_VERSION, 1, 2, 3]
        );
    }

    #[test]
    fn profile_can_be_changed_and_read_back() {
        let mut e = Engine::new(Settings::DEFAULT);
        let mut p = Profile::DEFAULT;
        p.l4 = Some(Button::A);
        p.sticks[0].curve = 40;
        let mut msg = [0; MESSAGE_LEN];
        msg[0] = command::SET_PROFILE;
        msg[1..1 + PROFILE_LEN].copy_from_slice(&p.to_bytes());
        assert_eq!(send(&mut e, &msg).0[1], status::OK);
        let (out, _) = send(&mut e, &[command::GET_PROFILE]);
        assert_eq!(Profile::from_bytes(&out[2..]), Some(p));
        assert_eq!(send(&mut e, &[command::DEFAULTS]).0[1], status::OK);
        assert_eq!(e.settings.profile, Profile::DEFAULT);
    }

    #[test]
    fn bad_messages_change_nothing() {
        let mut e = Engine::new(Settings::DEFAULT);
        assert_eq!(
            send(&mut e, &[command::SET_PROFILE; MESSAGE_LEN]).0[1],
            status::BAD_DATA
        );
        assert_eq!(send(&mut e, &[command::SET_PROFILE]).0[1], status::BAD_DATA);
        assert_eq!(send(&mut e, &[0x55]).0[1], status::UNKNOWN_COMMAND);
        assert_eq!(send(&mut e, &[]).0[1], status::UNKNOWN_COMMAND);
        assert_eq!(e.settings, Settings::DEFAULT);
    }

    #[test]
    fn update_mode_needs_its_key() {
        let mut e = Engine::new(Settings::DEFAULT);
        assert_eq!(send(&mut e, &[command::UPDATE_MODE]).1, Action::None);
        assert_eq!(send(&mut e, b"\x7FBOOT").1, Action::EnterUpdateMode);
    }

    #[test]
    fn raw_readings_are_passed_on() {
        let mut e = Engine::new(Settings::DEFAULT);
        e.tick(RawInputs {
            left_missing: false,
            buttons: Button::R4.mask(),
            analog: [1, 2, 3, 4, 5, 4095],
        });
        let (out, _) = send(&mut e, &[command::RAW]);
        assert_eq!(
            out[2..18],
            [1, 0, 2, 0, 3, 0, 4, 0, 5, 0, 0xFF, 0x0F, 0, 0, 2, 0]
        );
    }

    #[test]
    fn finished_calibration_is_saved() {
        let mut e = Engine::new(Settings::DEFAULT);
        assert_eq!(
            send(&mut e, &[command::CALIBRATE]),
            send_expect(status::CALIBRATION_STARTED, Action::None)
        );
        for _ in 0..64 {
            e.tick(RawInputs {
                left_missing: false,
                buttons: 0,
                analog: [2000; 6],
            });
        }
        e.tick(RawInputs {
            left_missing: false,
            buttons: 0,
            analog: [500; 6],
        });
        e.tick(RawInputs {
            left_missing: false,
            buttons: 0,
            analog: [3600; 6],
        });
        assert_eq!(
            send(&mut e, &[command::CALIBRATE]),
            send_expect(status::OK, Action::Save)
        );
    }

    fn send_expect(st: u8, action: Action) -> ([u8; MESSAGE_LEN], Action) {
        let mut out = [0; MESSAGE_LEN];
        out[0] = command::CALIBRATE;
        out[1] = st;
        (out, action)
    }
}
