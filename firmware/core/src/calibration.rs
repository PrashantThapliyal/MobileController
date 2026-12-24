//! Turns raw sensor readings into centred, full-range values.

/// Range of a 12-bit reading.
pub const RAW_MAX: u16 = 4095;
/// Smallest travel to each side that a calibration must have seen to be believed.
pub const MIN_TRAVEL: u16 = 500;
/// Full scale of a calibrated axis.
pub const FULL: i32 = 32767;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct AxisCal {
    pub min: u16,
    pub center: u16,
    pub max: u16,
}

impl AxisCal {
    /// Safe guess for a module that was never calibrated.
    pub const DEFAULT: Self = Self {
        min: 600,
        center: 2048,
        max: 3495,
    };

    pub fn is_valid(&self) -> bool {
        self.max <= RAW_MAX
            && self.center >= self.min.saturating_add(MIN_TRAVEL)
            && self.max >= self.center.saturating_add(MIN_TRAVEL)
    }

    /// Maps a reading to -FULL..=FULL. Each half has its own scale, because a stick
    /// rarely rests exactly in the middle of its travel.
    pub fn apply(&self, raw: u16) -> i32 {
        let d = raw as i32 - self.center as i32;
        let span = if d < 0 {
            self.center - self.min
        } else {
            self.max - self.center
        } as i32;
        (d * FULL / span.max(1)).clamp(-FULL, FULL)
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct TriggerCal {
    /// Reading with the trigger released. It may be above or below `pressed`.
    pub released: u16,
    pub pressed: u16,
}

impl TriggerCal {
    pub const DEFAULT: Self = Self {
        released: 900,
        pressed: 3200,
    };

    pub fn is_valid(&self) -> bool {
        self.released <= RAW_MAX
            && self.pressed <= RAW_MAX
            && self.released.abs_diff(self.pressed) >= MIN_TRAVEL
    }

    /// Maps a reading to 0..=1000.
    pub fn apply(&self, raw: u16) -> u16 {
        let span = self.pressed as i32 - self.released as i32;
        if span == 0 {
            return 0;
        }
        ((raw as i32 - self.released as i32) * 1000 / span).clamp(0, 1000) as u16
    }
}

/// Collects readings while the user circles the sticks and pulls the triggers.
///
/// The controls must be at rest when it starts: the first readings become the centre.
pub struct Calibrator {
    samples: u32,
    rest: [u32; 6],
    min: [u16; 6],
    max: [u16; 6],
}

/// How many readings are averaged for the rest position.
const REST_SAMPLES: u32 = 64;
/// The recorded travel is trimmed by this share, so that full deflection is always reached.
const TRIM_PERMILLE: u32 = 20;

impl Default for Calibrator {
    fn default() -> Self {
        Self::new()
    }
}

impl Calibrator {
    pub const fn new() -> Self {
        Self {
            samples: 0,
            rest: [0; 6],
            min: [u16::MAX; 6],
            max: [0; 6],
        }
    }

    pub fn update(&mut self, raw: &[u16; 6]) {
        for (i, &r) in raw.iter().enumerate() {
            if self.samples < REST_SAMPLES {
                self.rest[i] += r as u32;
            }
            self.min[i] = self.min[i].min(r);
            self.max[i] = self.max[i].max(r);
        }
        self.samples = self.samples.saturating_add(1);
    }

    /// Order of the readings: left x, left y, right x, right y, left trigger, right trigger.
    /// Returns nothing if any control was not moved far enough.
    pub fn finish(&self) -> Option<([AxisCal; 4], [TriggerCal; 2])> {
        if self.samples <= REST_SAMPLES {
            return None;
        }
        let rest = |i: usize| (self.rest[i] / REST_SAMPLES) as u16;
        let trim = |from: u16, to: u16| {
            let d = from.abs_diff(to) as u32 * TRIM_PERMILLE / 1000;
            if to > from {
                to - d as u16
            } else {
                to + d as u16
            }
        };
        let axis = |i: usize| AxisCal {
            min: trim(rest(i), self.min[i]),
            center: rest(i),
            max: trim(rest(i), self.max[i]),
        };
        let trigger = |i: usize| {
            let r = rest(i);
            let end = if self.max[i].saturating_sub(r) >= r.saturating_sub(self.min[i]) {
                self.max[i]
            } else {
                self.min[i]
            };
            // Start a little into the travel, so that a released trigger reads exactly 0.
            TriggerCal {
                released: trim(end, r),
                pressed: trim(r, end),
            }
        };
        let axes = [axis(0), axis(1), axis(2), axis(3)];
        let triggers = [trigger(4), trigger(5)];
        (axes.iter().all(AxisCal::is_valid) && triggers.iter().all(TriggerCal::is_valid))
            .then_some((axes, triggers))
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn off_centre_stick_still_reaches_both_ends() {
        let c = AxisCal {
            min: 500,
            center: 1800,
            max: 3600,
        };
        assert_eq!(c.apply(500), -FULL);
        assert_eq!(c.apply(1800), 0);
        assert_eq!(c.apply(3600), FULL);
        assert_eq!(c.apply(0), -FULL);
        assert_eq!(c.apply(4095), FULL);
    }

    #[test]
    fn axis_never_goes_backwards() {
        let c = AxisCal {
            min: 611,
            center: 2100,
            max: 3333,
        };
        let v: Vec<i32> = (0..=RAW_MAX).map(|r| c.apply(r)).collect();
        assert!(v.windows(2).all(|w| w[1] >= w[0]));
    }

    #[test]
    fn trigger_works_in_either_magnet_direction() {
        let up = TriggerCal {
            released: 1000,
            pressed: 3000,
        };
        let down = TriggerCal {
            released: 3000,
            pressed: 1000,
        };
        assert_eq!(
            (up.apply(1000), up.apply(2000), up.apply(3000)),
            (0, 500, 1000)
        );
        assert_eq!(
            (down.apply(3000), down.apply(2000), down.apply(1000)),
            (0, 500, 1000)
        );
    }

    fn moved(c: &mut Calibrator) {
        for _ in 0..REST_SAMPLES {
            c.update(&[2000, 2050, 2100, 1990, 900, 3100]);
        }
        c.update(&[600, 700, 650, 610, 900, 3100]);
        c.update(&[3500, 3400, 3450, 3480, 3000, 1000]);
    }

    #[test]
    fn calibration_finds_centre_and_ends() {
        let mut c = Calibrator::new();
        moved(&mut c);
        let (axes, triggers) = c.finish().expect("valid");
        assert_eq!(axes[0].center, 2000);
        assert_eq!(axes[0].apply(600), -FULL);
        assert_eq!(axes[0].apply(3500), FULL);
        assert_eq!((triggers[0].apply(900), triggers[0].apply(3000)), (0, 1000));
        assert_eq!(
            (triggers[1].apply(3100), triggers[1].apply(1000)),
            (0, 1000)
        );
    }

    #[test]
    fn calibration_is_refused_if_a_control_was_not_moved() {
        let mut c = Calibrator::new();
        for _ in 0..200 {
            c.update(&[2000; 6]);
        }
        assert!(c.finish().is_none());
        assert!(Calibrator::new().finish().is_none());
    }
}
