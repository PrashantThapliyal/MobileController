//! Sound for the headphone jack: the buffer between USB and the converter chip, the speed
//! correction sent back to the phone, volume, and the plug detector.

/// Stereo frames a second.
pub const SAMPLE_RATE: u32 = 48_000;
/// Frames that the phone sends in each 1 ms USB packet, on average.
pub const FRAMES_PER_MS: usize = (SAMPLE_RATE / 1000) as usize;
/// Two channels of 16 bits.
pub const FRAME_LEN: usize = 4;
/// A packet may be larger than average while the phone catches up.
pub const MAX_PACKET_LEN: usize = (FRAMES_PER_MS + 2) * FRAME_LEN;

const CAPACITY: usize = 512;
/// The buffer aims to hold this much, about 4 ms. It starts playing at this level.
const TARGET: usize = 4 * FRAMES_PER_MS;

/// Frames on their way from USB to the converter. Each is already scaled and packed as left, right.
pub struct Queue {
    frames: [[i16; 2]; CAPACITY],
    head: usize,
    len: usize,
    playing: bool,
    gain: u32,
}

impl Default for Queue {
    fn default() -> Self {
        Self::new()
    }
}

impl Queue {
    pub const fn new() -> Self {
        Self {
            frames: [[0; 2]; CAPACITY],
            head: 0,
            len: 0,
            playing: false,
            gain: UNITY,
        }
    }

    pub fn set_gain(&mut self, gain: u32) {
        self.gain = gain;
    }

    /// Adds a USB packet of little-endian stereo samples. Frames that don't fit are dropped.
    pub fn push(&mut self, packet: &[u8]) {
        for frame in packet.chunks_exact(FRAME_LEN) {
            if self.len == CAPACITY {
                return;
            }
            let scale = |low, high| {
                let sample = i32::from(i16::from_le_bytes([low, high]));
                ((sample * self.gain as i32) >> 15) as i16
            };
            let frame = [scale(frame[0], frame[1]), scale(frame[2], frame[3])];
            self.frames[(self.head + self.len) % CAPACITY] = frame;
            self.len += 1;
        }
    }

    /// Fills a buffer for the converter: one 32-bit word per channel, left first, sample in the
    /// upper half. Plays silence until the buffer has filled up, and again after it has run dry.
    pub fn fill(&mut self, words: &mut [u32]) {
        if self.len >= TARGET {
            self.playing = true;
        }
        for pair in words.chunks_exact_mut(2) {
            let frame = if self.playing && self.len > 0 {
                let frame = self.frames[self.head];
                self.head = (self.head + 1) % CAPACITY;
                self.len -= 1;
                frame
            } else {
                self.playing = false;
                [0; 2]
            };
            pair[0] = u32::from(frame[0] as u16) << 16;
            pair[1] = u32::from(frame[1] as u16) << 16;
        }
    }

    /// Frames per millisecond that the phone should send, in USB's 10.14 format. The phone's
    /// clock and ours differ slightly, so this asks for a little more or less to hold the level.
    pub fn feedback(&self) -> [u8; 3] {
        let nominal = (FRAMES_PER_MS as i32) << 14;
        let limit = 1 << 14;
        let error = TARGET as i32 - self.len as i32;
        let value = nominal + (error * 64).clamp(-limit, limit);
        let bytes = value.to_le_bytes();
        [bytes[0], bytes[1], bytes[2]]
    }
}

/// Full volume, as a factor with 15 fraction bits.
pub const UNITY: u32 = 1 << 15;

/// Turns a volume in 1/256 dB, as USB sends it, into a factor. Zero and above is full volume.
pub fn gain(volume_8q8_db: i32) -> u32 {
    /// Factors for 0 to 6 dB of reduction, in 1 dB steps.
    const STEPS: [u32; 7] = [32768, 29205, 26029, 23198, 20675, 18427, 16423];
    let down = (-volume_8q8_db).max(0) as u32;
    let (sixes, rest) = (down / (6 * 256), down % (6 * 256));
    let (step, part) = ((rest / 256) as usize, rest % 256);
    let factor = STEPS[step] - (STEPS[step] - STEPS[step + 1]) * part / 256;
    // One more table entry per 6 dB keeps this exact enough: 6 dB is a factor of 16423/32768.
    (0..sixes.min(16)).fold(factor, |f, _| (f * STEPS[6]) >> 15)
}

/// Notices a headphone plug going in or out. Contacts bounce while a plug slides past them.
pub struct PlugWatch {
    settled: bool,
    different_for: u16,
}

impl PlugWatch {
    const SETTLE_MS: u16 = 300;

    pub fn new(plugged: bool) -> Self {
        Self {
            settled: plugged,
            different_for: 0,
        }
    }

    /// Call once a millisecond. True once the plug has changed for good.
    pub fn changed(&mut self, plugged: bool) -> bool {
        self.different_for = if plugged == self.settled {
            0
        } else {
            self.different_for.saturating_add(1)
        };
        self.different_for >= Self::SETTLE_MS
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn packet(frames: usize, left: i16, right: i16) -> Vec<u8> {
        [left.to_le_bytes(), right.to_le_bytes()].concat().repeat(frames)
    }

    fn rate(queue: &Queue) -> i32 {
        let [a, b, c] = queue.feedback();
        i32::from_le_bytes([a, b, c, 0])
    }

    #[test]
    fn stays_silent_until_the_buffer_has_filled() {
        let mut queue = Queue::new();
        let mut words = [1; 2 * FRAMES_PER_MS];
        queue.push(&packet(FRAMES_PER_MS, 100, 100));
        queue.fill(&mut words);
        assert!(words.iter().all(|&w| w == 0));
        for _ in 0..3 {
            queue.push(&packet(FRAMES_PER_MS, 100, 100));
        }
        queue.fill(&mut words);
        assert!(words.iter().all(|&w| w == 100 << 16));
    }

    #[test]
    fn left_comes_first_and_signs_survive() {
        let mut queue = Queue::new();
        queue.push(&packet(TARGET, -2, 3));
        let mut words = [0; 4];
        queue.fill(&mut words);
        assert_eq!(words, [0xFFFE_0000, 0x0003_0000, 0xFFFE_0000, 0x0003_0000]);
    }

    #[test]
    fn fills_up_again_after_running_dry() {
        let mut queue = Queue::new();
        queue.push(&packet(TARGET, 5, 5));
        let mut words = vec![0; 2 * (TARGET + 1)];
        queue.fill(&mut words);
        assert_eq!(words[2 * TARGET], 0);
        queue.push(&packet(TARGET - 1, 5, 5));
        let mut next = [9; 2];
        queue.fill(&mut next);
        assert_eq!(next, [0, 0]);
    }

    #[test]
    fn a_flood_of_packets_is_dropped() {
        let mut queue = Queue::new();
        queue.push(&packet(CAPACITY + 50, 1, 1));
        assert_eq!(queue.len, CAPACITY);
    }

    #[test]
    fn a_half_frame_is_ignored() {
        let mut queue = Queue::new();
        queue.push(&[1, 2, 3]);
        assert_eq!(queue.len, 0);
    }

    #[test]
    fn asks_for_more_when_low_and_less_when_high() {
        let mut queue = Queue::new();
        assert!(rate(&queue) > 48 << 14);
        queue.push(&packet(TARGET, 0, 0));
        assert_eq!(rate(&queue), 48 << 14);
        queue.push(&packet(CAPACITY, 0, 0));
        assert!(rate(&queue) < 48 << 14 && rate(&queue) >= 47 << 14);
    }

    /// The phone follows the feedback while our clock runs 0.05% fast or slow, for a minute.
    #[test]
    fn holds_the_level_when_the_clocks_differ() {
        for ours in [47.976, 48.024] {
            let mut queue = Queue::new();
            let (mut phone, mut chip) = (0f64, 0f64);
            for ms in 0..60_000 {
                phone += f64::from(rate(&queue)) / f64::from(1 << 14);
                queue.push(&packet(phone as usize, 1, 1));
                phone -= phone.floor();
                chip += ours;
                let mut words = vec![0; 2 * chip as usize];
                chip -= chip.floor();
                queue.fill(&mut words);
                if ms > 1000 {
                    assert!(words.iter().all(|&w| w != 0), "gap at {ms} ms");
                    assert!(queue.len < CAPACITY - FRAMES_PER_MS);
                }
            }
        }
    }

    #[test]
    fn volume_in_decibels() {
        assert_eq!(gain(0), UNITY);
        assert_eq!(gain(256), UNITY);
        for db in 1..60 {
            let want = 32768.0 * 10f64.powf(-f64::from(db) / 20.0);
            assert!((f64::from(gain(-db * 256)) - want).abs() <= want * 0.01 + 2.0, "{db} dB");
        }
        assert_eq!(gain(-100 * 256), 0);
    }

    #[test]
    fn volume_scales_both_channels() {
        let mut queue = Queue::new();
        queue.set_gain(UNITY / 2);
        queue.push(&packet(1, i16::MIN, i16::MAX));
        assert_eq!(queue.frames[0], [i16::MIN / 2, i16::MAX / 2]);
    }

    #[test]
    fn a_plug_must_settle() {
        let mut watch = PlugWatch::new(false);
        for ms in 0..1000 {
            assert!(!watch.changed(ms % 200 < 150), "bounced at {ms}");
        }
        assert!((0..300).any(|_| watch.changed(true)));
    }
}
