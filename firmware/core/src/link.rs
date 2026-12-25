//! What the left grip's chip sends to the main chip over one wire.
//!
//! A frame is nine bytes: a start byte, seven data bytes and a check byte. Only the start byte has
//! its top bit set, so the receiver finds the next frame at once after an error. Frames go out
//! about every half millisecond, so a damaged one is dropped and not repeated.

use crate::buttons::Button;

pub const BAUD: u32 = 1_000_000;
pub const FRAME_LEN: usize = 9;
/// Without a good frame for this long, the left grip counts as missing.
pub const TIMEOUT_US: u64 = 10_000;

const START: u8 = 0xA5;
const DATA_LEN: usize = FRAME_LEN - 2;

/// The switches of the left grip, in the order of their bits in a frame.
pub const LEFT_BUTTONS: [Button; 9] = [
    Button::L1,
    Button::L3,
    Button::L4,
    Button::View,
    Button::Share,
    Button::Up,
    Button::Down,
    Button::Left,
    Button::Right,
];

/// Mask of every switch in the left grip.
pub const LEFT_MASK: u32 = {
    let (mut mask, mut i) = (0, 0);
    while i < LEFT_BUTTONS.len() {
        mask |= LEFT_BUTTONS[i].mask();
        i += 1;
    }
    mask
};

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct LeftInputs {
    /// Mask of [`Button`]s, 1 = pressed.
    pub buttons: u32,
    /// Stick x, stick y and trigger, 12 bits each.
    pub analog: [u16; 3],
}

impl LeftInputs {
    pub fn encode(&self) -> [u8; FRAME_LEN] {
        let mut bits = 0u64;
        for (i, button) in LEFT_BUTTONS.iter().enumerate() {
            bits |= u64::from(self.buttons & button.mask() != 0) << i;
        }
        for (i, &reading) in self.analog.iter().enumerate() {
            bits |= u64::from(reading.min(0xFFF)) << (9 + 12 * i);
        }
        let mut frame = [START; FRAME_LEN];
        for i in 0..DATA_LEN {
            frame[1 + i] = (bits >> (7 * i)) as u8 & 0x7F;
        }
        frame[FRAME_LEN - 1] = check(&frame[1..=DATA_LEN]);
        frame
    }

    fn decode(data: &[u8; DATA_LEN]) -> Self {
        let bits = data
            .iter()
            .enumerate()
            .fold(0u64, |bits, (i, &b)| bits | u64::from(b) << (7 * i));
        let mut inputs = Self::default();
        for (i, button) in LEFT_BUTTONS.iter().enumerate() {
            if bits >> i & 1 != 0 {
                inputs.buttons |= button.mask();
            }
        }
        for (i, reading) in inputs.analog.iter_mut().enumerate() {
            *reading = (bits >> (9 + 12 * i)) as u16 & 0xFFF;
        }
        inputs
    }
}

/// CRC-7 with the polynomial x^7 + x^3 + 1. It catches every single and double bit error here.
fn check(data: &[u8]) -> u8 {
    let mut crc = 0u8;
    for &byte in data {
        crc ^= byte << 1;
        for _ in 0..8 {
            crc = if crc & 0x80 != 0 {
                (crc << 1) ^ (0x09 << 1)
            } else {
                crc << 1
            };
        }
    }
    crc >> 1
}

/// Finds frames in a stream of bytes.
#[derive(Default)]
pub struct Receiver {
    body: [u8; FRAME_LEN - 1],
    /// Bytes held since the start byte. `None` until a start byte arrives.
    filled: Option<usize>,
}

impl Receiver {
    /// Takes the next byte. Returns the inputs when it completes a good frame.
    pub fn push(&mut self, byte: u8) -> Option<LeftInputs> {
        if byte & 0x80 != 0 {
            self.filled = (byte == START).then_some(0);
            return None;
        }
        let at = self.filled?;
        self.body[at] = byte;
        if at + 1 < self.body.len() {
            self.filled = Some(at + 1);
            return None;
        }
        self.filled = None;
        let (data, sum) = self.body.split_first_chunk::<DATA_LEN>()?;
        (check(data) == sum[0]).then(|| LeftInputs::decode(data))
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    const SAMPLE: LeftInputs = LeftInputs {
        buttons: Button::L1.mask() | Button::Share.mask() | Button::Right.mask(),
        analog: [0, 4095, 2730],
    };

    fn receive(r: &mut Receiver, bytes: &[u8]) -> Vec<LeftInputs> {
        bytes.iter().filter_map(|&b| r.push(b)).collect()
    }

    #[test]
    fn every_switch_and_reading_survives_the_trip() {
        let mut r = Receiver::default();
        for button in LEFT_BUTTONS {
            for analog in [[1, 2048, 4095], [4095, 0, 1365]] {
                let sent = LeftInputs {
                    buttons: button.mask(),
                    analog,
                };
                assert_eq!(receive(&mut r, &sent.encode()), [sent]);
            }
        }
        assert_eq!(receive(&mut r, &SAMPLE.encode()), [SAMPLE]);
    }

    #[test]
    fn one_or_two_flipped_bits_never_give_a_wrong_reading() {
        let good = SAMPLE.encode();
        for a in 0..FRAME_LEN * 8 {
            for b in a..FRAME_LEN * 8 {
                let mut bad = good;
                bad[a / 8] ^= 1 << (a % 8);
                if b != a {
                    bad[b / 8] ^= 1 << (b % 8);
                }
                let mut r = Receiver::default();
                assert_eq!(receive(&mut r, &bad), [], "bits {a} and {b}");
                // The next frame is read even so.
                assert_eq!(receive(&mut r, &good), [SAMPLE]);
            }
        }
    }

    #[test]
    fn a_receiver_that_starts_or_loses_bytes_mid_frame_recovers() {
        let frame = SAMPLE.encode();
        for cut in 1..FRAME_LEN {
            let mut r = Receiver::default();
            assert_eq!(receive(&mut r, &frame[cut..]), []);
            assert_eq!(receive(&mut r, &frame[..cut]), []);
            assert_eq!(receive(&mut r, &frame), [SAMPLE]);
        }
    }
}
