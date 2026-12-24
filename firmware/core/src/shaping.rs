//! Dead zones and response curves.

use crate::calibration::FULL;

/// Integer square root, rounded down.
pub fn isqrt(n: u32) -> u32 {
    if n < 2 {
        return n;
    }
    let mut x = 1u32 << (n.ilog2() / 2 + 1);
    loop {
        let y = (x + n / x) / 2;
        if y >= x {
            return x;
        }
        x = y;
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct StickShape {
    /// Share of the travel around the centre that reads 0, in thousandths.
    pub deadzone: u16,
    /// Share of the travel at the rim that reads full, in thousandths.
    pub outer: u16,
    /// 0 is a straight line. 100 blends fully to a cubic, for finer aim near the centre.
    pub curve: u8,
}

impl StickShape {
    /// Hall and TMR sensors hold their centre well, so the default dead zone is small.
    pub const DEFAULT: Self = Self {
        deadzone: 30,
        outer: 20,
        curve: 0,
    };

    pub fn is_valid(&self) -> bool {
        self.deadzone <= 400 && self.outer <= 300 && self.curve <= 100
    }

    /// Works on the distance from the centre rather than on each axis, so that diagonals
    /// don't stick to the axes and the direction is kept.
    pub fn apply(&self, x: i32, y: i32) -> (i16, i16) {
        let r = isqrt((x * x) as u32 + (y * y) as u32) as i32;
        let start = FULL * self.deadzone as i32 / 1000;
        let end = FULL - FULL * self.outer as i32 / 1000;
        if r <= start || r == 0 {
            return (0, 0);
        }
        // t is the shaped distance, from 0 to 32768.
        let t = ((r - start) as i64 * 32768 / (end - start).max(1) as i64).min(32768);
        let cubic = t * t / 32768 * t / 32768;
        let out = (t * (100 - self.curve as i64) + cubic * self.curve as i64) / 100;
        let scale = |v: i32| {
            (v as i64 * out * FULL as i64 / 32768 / r as i64).clamp(-FULL as i64, FULL as i64)
                as i16
        };
        (scale(x), scale(y))
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct TriggerShape {
    /// Share of the travel that reads 0, in thousandths.
    pub deadzone: u16,
    /// Reads fully pressed as soon as it leaves the dead zone, for shooters.
    pub hair: bool,
}

impl TriggerShape {
    pub const DEFAULT: Self = Self {
        deadzone: 30,
        hair: false,
    };

    pub fn is_valid(&self) -> bool {
        self.deadzone <= 500
    }

    /// `travel` is 0..=1000. Returns the analog value.
    pub fn apply(&self, travel: u16) -> u8 {
        if travel <= self.deadzone {
            0
        } else if self.hair {
            255
        } else {
            // Rounds up, so that the first movement past the dead zone is not lost.
            ((travel - self.deadzone) as u32 * 255)
                .div_ceil((1000 - self.deadzone) as u32)
                .min(255) as u8
        }
    }
}

/// The on/off version of a trigger, with a gap between on and off so that it can't flicker.
#[derive(Default)]
pub struct TriggerSwitch {
    on: bool,
}

impl TriggerSwitch {
    pub fn update(&mut self, value: u8) -> bool {
        self.on = if self.on { value > 20 } else { value > 40 };
        self.on
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn isqrt_is_exact() {
        for n in (0..70_000).chain([u32::MAX, u32::MAX - 1, 2_147_352_578]) {
            let r = isqrt(n) as u64;
            assert!(r * r <= n as u64 && (r + 1) * (r + 1) > n as u64, "{n}");
        }
    }

    #[test]
    fn centre_noise_is_silent_and_rim_is_full() {
        let s = StickShape::DEFAULT;
        assert_eq!(s.apply(600, -600), (0, 0));
        assert_eq!(s.apply(FULL, 0).0, i16::MAX);
        assert_eq!(s.apply(0, -FULL).1, -i16::MAX);
        assert_eq!(s.apply(FULL * 985 / 1000, 0).0, i16::MAX);
    }

    #[test]
    fn output_starts_from_zero_at_the_dead_zone() {
        let s = StickShape {
            deadzone: 100,
            outer: 0,
            curve: 0,
        };
        let (x, _) = s.apply(FULL / 10 + 30, 0);
        assert!((0..60).contains(&x), "{x}");
    }

    #[test]
    fn direction_is_kept() {
        let s = StickShape {
            deadzone: 80,
            outer: 50,
            curve: 60,
        };
        for (x, y) in [
            (20000, 10000),
            (-5000, 25000),
            (-12000, -12000),
            (3000, -4000),
        ] {
            let (ox, oy) = s.apply(x, y);
            let cross = ox as i64 * y as i64 - oy as i64 * x as i64;
            // Sine of the angle between input and output, in thousandths.
            let len = isqrt((x * x + y * y) as u32) as i64
                * isqrt((ox as i32 * ox as i32 + oy as i32 * oy as i32) as u32).max(1) as i64;
            assert!((cross * 1000 / len).abs() <= 2, "({x},{y}) -> ({ox},{oy})");
        }
    }

    #[test]
    fn never_overflows_or_decreases_for_any_setting() {
        for deadzone in [0, 30, 400] {
            for outer in [0, 20, 300] {
                for curve in [0, 50, 100] {
                    let s = StickShape {
                        deadzone,
                        outer,
                        curve,
                    };
                    let mut last = 0;
                    for x in (0..=FULL).step_by(37) {
                        let o = s.apply(x, 0).0;
                        assert!(o >= last, "{s:?} at {x}");
                        last = o;
                    }
                    s.apply(FULL, FULL);
                    s.apply(-FULL, FULL);
                }
            }
        }
    }

    #[test]
    fn trigger_range_and_hair_mode() {
        let t = TriggerShape::DEFAULT;
        assert_eq!((t.apply(0), t.apply(30), t.apply(1000)), (0, 0, 255));
        assert!(t.apply(31) > 0);
        assert_eq!(
            TriggerShape {
                deadzone: 30,
                hair: true
            }
            .apply(31),
            255
        );
    }

    #[test]
    fn trigger_switch_does_not_flicker() {
        let mut s = TriggerSwitch::default();
        assert!(!s.update(40));
        assert!(s.update(41));
        assert!(s.update(30));
        assert!(!s.update(20));
        assert!(!s.update(30));
    }
}
