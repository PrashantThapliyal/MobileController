//! The USB gamepad: its descriptor and its report.
//!
//! There is one fixed descriptor for every host. The controller deliberately does not
//! guess which operating system it is plugged into: see docs/03-certification-and-ip.md.

use crate::buttons::{hat, Button};

pub const REPORT_LEN: usize = 13;

/// Button usages follow the order that the Linux kernel gives to HID gamepads, which
/// Android builds on: 1 A, 2 B, 4 X, 5 Y, 7 L1, 8 R1, 9 L2, 10 R2, 11 select, 12 start,
/// 13 home, 14 and 15 the stick clicks. The right stick is Z and Rz, and the triggers
/// are Brake and Accelerator, which Android documents as AXIS_BRAKE and AXIS_GAS.
#[rustfmt::skip]
pub const DESCRIPTOR: &[u8] = &[
    0x05, 0x01,       // Usage Page (Generic Desktop)
    0x09, 0x05,       // Usage (Gamepad)
    0xA1, 0x01,       // Collection (Application)
    // 16 buttons
    0x05, 0x09,       //   Usage Page (Button)
    0x19, 0x01,       //   Usage Minimum (1)
    0x29, 0x10,       //   Usage Maximum (16)
    0x15, 0x00,       //   Logical Minimum (0)
    0x25, 0x01,       //   Logical Maximum (1)
    0x75, 0x01,       //   Report Size (1)
    0x95, 0x10,       //   Report Count (16)
    0x81, 0x02,       //   Input (Data, Variable, Absolute)
    // Directional pad
    0x05, 0x01,       //   Usage Page (Generic Desktop)
    0x09, 0x39,       //   Usage (Hat switch)
    0x15, 0x00,       //   Logical Minimum (0)
    0x25, 0x07,       //   Logical Maximum (7)
    0x35, 0x00,       //   Physical Minimum (0)
    0x46, 0x3B, 0x01, //   Physical Maximum (315)
    0x65, 0x14,       //   Unit (Degrees)
    0x75, 0x04,       //   Report Size (4)
    0x95, 0x01,       //   Report Count (1)
    0x81, 0x42,       //   Input (Data, Variable, Absolute, Null State)
    0x65, 0x00,       //   Unit (None)
    0x45, 0x00,       //   Physical Maximum (0)
    0x81, 0x03,       //   Input (Constant), 4 bits of padding
    // Sticks
    0x09, 0x30,       //   Usage (X)
    0x09, 0x31,       //   Usage (Y)
    0x09, 0x32,       //   Usage (Z)
    0x09, 0x35,       //   Usage (Rz)
    0x16, 0x01, 0x80, //   Logical Minimum (-32767)
    0x26, 0xFF, 0x7F, //   Logical Maximum (32767)
    0x75, 0x10,       //   Report Size (16)
    0x95, 0x04,       //   Report Count (4)
    0x81, 0x02,       //   Input (Data, Variable, Absolute)
    // Triggers
    0x05, 0x02,       //   Usage Page (Simulation Controls)
    0x09, 0xC5,       //   Usage (Brake), the left trigger
    0x09, 0xC4,       //   Usage (Accelerator), the right trigger
    0x15, 0x00,       //   Logical Minimum (0)
    0x26, 0xFF, 0x00, //   Logical Maximum (255)
    0x75, 0x08,       //   Report Size (8)
    0x95, 0x02,       //   Report Count (2)
    0x81, 0x02,       //   Input (Data, Variable, Absolute)
    0xC0,             // End Collection
];

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct GamepadState {
    /// Mask of [`Button`]s after remapping.
    pub buttons: u32,
    pub left: (i16, i16),
    pub right: (i16, i16),
    pub triggers: (u8, u8),
    /// The on/off versions of the triggers.
    pub l2: bool,
    pub r2: bool,
}

const USAGES: [(Button, u8); 12] = [
    (Button::A, 1),
    (Button::B, 2),
    (Button::X, 4),
    (Button::Y, 5),
    (Button::L1, 7),
    (Button::R1, 8),
    (Button::View, 11),
    (Button::Menu, 12),
    (Button::Home, 13),
    (Button::L3, 14),
    (Button::R3, 15),
    (Button::Share, 16),
];

impl GamepadState {
    pub fn to_report(&self) -> [u8; REPORT_LEN] {
        let mut b: u16 = (self.l2 as u16) << 8 | (self.r2 as u16) << 9;
        for (button, usage) in USAGES {
            if self.buttons & button.mask() != 0 {
                b |= 1 << (usage - 1);
            }
        }
        let mut r = [0; REPORT_LEN];
        r[0..2].copy_from_slice(&b.to_le_bytes());
        r[2] = hat(self.buttons);
        for (i, v) in [self.left.0, self.left.1, self.right.0, self.right.1]
            .into_iter()
            .enumerate()
        {
            r[3 + 2 * i..5 + 2 * i].copy_from_slice(&v.to_le_bytes());
        }
        r[11] = self.triggers.0;
        r[12] = self.triggers.1;
        r
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Adds up the report size that the descriptor declares, as a host would.
    #[test]
    fn descriptor_matches_the_report_length() {
        let (mut i, mut size, mut count, mut bits, mut depth) = (0, 0u32, 0u32, 0u32, 0i32);
        while i < DESCRIPTOR.len() {
            let head = DESCRIPTOR[i];
            let n = [0usize, 1, 2, 4][(head & 3) as usize];
            let v = DESCRIPTOR[i + 1..i + 1 + n]
                .iter()
                .rev()
                .fold(0u32, |a, &b| a << 8 | b as u32);
            match head & 0xFC {
                0x74 => size = v,
                0x94 => count = v,
                0x80 => bits += size * count,
                0xA0 => depth += 1,
                0xC0 => depth -= 1,
                _ => {}
            }
            i += 1 + n;
        }
        assert_eq!(i, DESCRIPTOR.len());
        assert_eq!(depth, 0);
        assert_eq!(bits as usize, REPORT_LEN * 8);
    }

    #[test]
    fn idle_report_is_neutral() {
        assert_eq!(
            GamepadState::default().to_report(),
            [0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
        );
    }

    #[test]
    fn fields_land_in_their_bytes() {
        let s = GamepadState {
            buttons: Button::A.mask()
                | Button::Y.mask()
                | Button::Home.mask()
                | Button::Left.mask(),
            left: (-32767, 1),
            right: (0x1234, -2),
            triggers: (7, 255),
            l2: false,
            r2: true,
        };
        assert_eq!(
            s.to_report(),
            [
                0b0001_0001,
                0b0001_0010,
                6,
                0x01,
                0x80,
                0x01,
                0x00,
                0x34,
                0x12,
                0xFE,
                0xFF,
                7,
                255
            ]
        );
    }
}
