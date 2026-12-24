//! What the controller remembers without power, and how it is stored.

use crate::buttons::Button;
use crate::calibration::{AxisCal, TriggerCal};
use crate::shaping::{StickShape, TriggerShape};

/// The settings that a user changes. It fits one configuration message.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Profile {
    pub sticks: [StickShape; 2],
    pub triggers: [TriggerShape; 2],
    pub l4: Option<Button>,
    pub r4: Option<Button>,
}

pub const PROFILE_LEN: usize = 18;

/// Buttons that a rear button may copy, in the order of their saved numbers.
const ASSIGNABLE: [Button; 16] = [
    Button::A,
    Button::B,
    Button::X,
    Button::Y,
    Button::L1,
    Button::R1,
    Button::L3,
    Button::R3,
    Button::View,
    Button::Menu,
    Button::Home,
    Button::Share,
    Button::Up,
    Button::Down,
    Button::Left,
    Button::Right,
];
const UNASSIGNED: u8 = 0xFF;

impl Profile {
    pub const DEFAULT: Self = Self {
        sticks: [StickShape::DEFAULT; 2],
        triggers: [TriggerShape::DEFAULT; 2],
        l4: Some(Button::L3),
        r4: Some(Button::R3),
    };

    pub fn to_bytes(&self) -> [u8; PROFILE_LEN] {
        let mut b = [0; PROFILE_LEN];
        for (i, s) in self.sticks.iter().enumerate() {
            b[5 * i..5 * i + 2].copy_from_slice(&s.deadzone.to_le_bytes());
            b[5 * i + 2..5 * i + 4].copy_from_slice(&s.outer.to_le_bytes());
            b[5 * i + 4] = s.curve;
        }
        for (i, t) in self.triggers.iter().enumerate() {
            b[10 + 3 * i..12 + 3 * i].copy_from_slice(&t.deadzone.to_le_bytes());
            b[12 + 3 * i] = t.hair as u8;
        }
        b[16] = self.l4.map_or(UNASSIGNED, |x| x as u8);
        b[17] = self.r4.map_or(UNASSIGNED, |x| x as u8);
        b
    }

    /// Returns nothing if any value is out of range, so a bad message can't make the
    /// controller unusable.
    pub fn from_bytes(b: &[u8]) -> Option<Self> {
        let b: &[u8; PROFILE_LEN] = b.get(..PROFILE_LEN)?.try_into().ok()?;
        let u16_at = |i: usize| u16::from_le_bytes([b[i], b[i + 1]]);
        let stick = |i: usize| StickShape {
            deadzone: u16_at(5 * i),
            outer: u16_at(5 * i + 2),
            curve: b[5 * i + 4],
        };
        let trigger = |i: usize| TriggerShape {
            deadzone: u16_at(10 + 3 * i),
            hair: b[12 + 3 * i] != 0,
        };
        let rear = |v: u8| match v {
            UNASSIGNED => Some(None),
            v => ASSIGNABLE.get(v as usize).map(|&b| Some(b)),
        };
        let p = Self {
            sticks: [stick(0), stick(1)],
            triggers: [trigger(0), trigger(1)],
            l4: rear(b[16])?,
            r4: rear(b[17])?,
        };
        (p.sticks.iter().all(StickShape::is_valid) && p.triggers.iter().all(TriggerShape::is_valid))
            .then_some(p)
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Settings {
    pub axes: [AxisCal; 4],
    pub trigger_cal: [TriggerCal; 2],
    pub profile: Profile,
}

/// Size of one saved record: a multiple of 8, the flash's write unit.
pub const RECORD_LEN: usize = 64;
const MAGIC: u16 = 0x4743;
const VERSION: u8 = 1;
const BODY: usize = 8;
const CRC_AT: usize = RECORD_LEN - 2;

impl Settings {
    pub const DEFAULT: Self = Self {
        axes: [AxisCal::DEFAULT; 4],
        trigger_cal: [TriggerCal::DEFAULT; 2],
        profile: Profile::DEFAULT,
    };

    pub fn to_record(&self, sequence: u32) -> [u8; RECORD_LEN] {
        let mut r = [0; RECORD_LEN];
        r[0..2].copy_from_slice(&MAGIC.to_le_bytes());
        r[2] = VERSION;
        r[4..8].copy_from_slice(&sequence.to_le_bytes());
        let cal = self.axes.iter().flat_map(|a| [a.min, a.center, a.max]);
        let cal = cal.chain(
            self.trigger_cal
                .iter()
                .flat_map(|t| [t.released, t.pressed]),
        );
        let mut at = BODY;
        for v in cal {
            r[at..at + 2].copy_from_slice(&v.to_le_bytes());
            at += 2;
        }
        r[at..at + PROFILE_LEN].copy_from_slice(&self.profile.to_bytes());
        let crc = crc16(&r[..CRC_AT]);
        r[CRC_AT..].copy_from_slice(&crc.to_le_bytes());
        r
    }

    pub fn from_record(r: &[u8; RECORD_LEN]) -> Option<(Self, u32)> {
        let u16_at = |i: usize| u16::from_le_bytes([r[i], r[i + 1]]);
        if u16_at(0) != MAGIC || r[2] != VERSION || u16_at(CRC_AT) != crc16(&r[..CRC_AT]) {
            return None;
        }
        let axis = |i: usize| AxisCal {
            min: u16_at(BODY + 6 * i),
            center: u16_at(BODY + 6 * i + 2),
            max: u16_at(BODY + 6 * i + 4),
        };
        let trigger = |i: usize| TriggerCal {
            released: u16_at(BODY + 24 + 4 * i),
            pressed: u16_at(BODY + 26 + 4 * i),
        };
        let s = Self {
            axes: [axis(0), axis(1), axis(2), axis(3)],
            trigger_cal: [trigger(0), trigger(1)],
            profile: Profile::from_bytes(&r[BODY + 32..])?,
        };
        let ok =
            s.axes.iter().all(AxisCal::is_valid) && s.trigger_cal.iter().all(TriggerCal::is_valid);
        ok.then_some((s, u32::from_le_bytes([r[4], r[5], r[6], r[7]])))
    }
}

/// Picks what to load from the two flash pages, and where the next save goes.
///
/// Saves alternate between the pages, so if the phone is unplugged during a save, the
/// previous settings are still there.
pub fn choose(pages: [&[u8; RECORD_LEN]; 2]) -> (Settings, u32, usize) {
    match pages.map(Settings::from_record) {
        [Some((a, sa)), Some((_, sb))] if sa.wrapping_sub(sb) < u32::MAX / 2 => {
            (a, sa.wrapping_add(1), 1)
        }
        [_, Some((b, sb))] => (b, sb.wrapping_add(1), 0),
        [Some((a, sa)), None] => (a, sa.wrapping_add(1), 1),
        [None, None] => (Settings::DEFAULT, 1, 0),
    }
}

/// CRC-16/CCITT-FALSE.
pub fn crc16(data: &[u8]) -> u16 {
    data.iter().fold(0xFFFF, |mut crc, &b| {
        crc ^= (b as u16) << 8;
        for _ in 0..8 {
            crc = if crc & 0x8000 != 0 {
                crc << 1 ^ 0x1021
            } else {
                crc << 1
            };
        }
        crc
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    fn sample() -> Settings {
        let mut s = Settings::DEFAULT;
        s.axes[2] = AxisCal {
            min: 501,
            center: 1999,
            max: 3702,
        };
        s.trigger_cal[1] = TriggerCal {
            released: 3100,
            pressed: 990,
        };
        s.profile.sticks[1] = StickShape {
            deadzone: 55,
            outer: 44,
            curve: 70,
        };
        s.profile.triggers[0].hair = true;
        s.profile.l4 = Some(Button::Right);
        s.profile.r4 = None;
        s
    }

    #[test]
    fn crc_matches_the_published_check_value() {
        assert_eq!(crc16(b"123456789"), 0x29B1);
    }

    #[test]
    fn settings_survive_a_round_trip() {
        assert_eq!(
            Settings::from_record(&sample().to_record(9)),
            Some((sample(), 9))
        );
    }

    #[test]
    fn any_single_bit_error_is_noticed() {
        let good = sample().to_record(3);
        for bit in 0..RECORD_LEN * 8 {
            let mut r = good;
            r[bit / 8] ^= 1 << (bit % 8);
            assert_eq!(Settings::from_record(&r), None, "bit {bit}");
        }
    }

    #[test]
    fn newest_valid_page_wins_and_the_other_is_written_next() {
        let blank = [0xFF; RECORD_LEN];
        let old = Settings::DEFAULT.to_record(4);
        let new = sample().to_record(5);
        assert_eq!(choose([&blank, &blank]), (Settings::DEFAULT, 1, 0));
        assert_eq!(choose([&old, &new]), (sample(), 6, 0));
        assert_eq!(choose([&new, &old]), (sample(), 6, 1));
        assert_eq!(choose([&new, &blank]), (sample(), 6, 1));
        assert_eq!(choose([&blank, &new]), (sample(), 6, 0));
    }

    #[test]
    fn interrupted_save_keeps_the_previous_settings() {
        let old = sample().to_record(7);
        let mut torn = Settings::DEFAULT.to_record(8);
        torn[40..].fill(0xFF);
        assert_eq!(choose([&old, &torn]).0, sample());
    }

    #[test]
    fn sequence_numbers_may_wrap() {
        let old = Settings::DEFAULT.to_record(u32::MAX);
        let new = sample().to_record(0);
        assert_eq!(choose([&old, &new]).0, sample());
        assert_eq!(choose([&new, &old]).0, sample());
    }

    #[test]
    fn out_of_range_profile_is_refused() {
        let mut b = Profile::DEFAULT.to_bytes();
        b[4] = 101;
        assert_eq!(Profile::from_bytes(&b), None);
        let mut b = Profile::DEFAULT.to_bytes();
        b[16] = 16;
        assert_eq!(Profile::from_bytes(&b), None);
        assert_eq!(Profile::from_bytes(&[0; 5]), None);
    }
}
