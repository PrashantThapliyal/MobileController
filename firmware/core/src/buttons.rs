//! Button names, debouncing, remapping and the directional pad.

/// Every switch on the controller. The number is its bit in a button mask.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[repr(u8)]
pub enum Button {
    A = 0,
    B = 1,
    X = 2,
    Y = 3,
    L1 = 4,
    R1 = 5,
    L3 = 6,
    R3 = 7,
    View = 8,
    Menu = 9,
    Home = 10,
    Share = 11,
    Up = 12,
    Down = 13,
    Left = 14,
    Right = 15,
    /// Rear buttons. They have no function of their own and copy another button.
    L4 = 16,
    R4 = 17,
}

pub const BUTTON_COUNT: usize = 18;

impl Button {
    pub const fn mask(self) -> u32 {
        1 << self as u8
    }
}

/// Reports a press at once, then ignores that switch while its contacts bounce.
///
/// A conventional debouncer waits for a stable level first, which adds its whole
/// waiting time to the input lag. This one adds none.
pub struct Debouncer {
    state: u32,
    lockout: [u8; BUTTON_COUNT],
    ticks: u8,
}

impl Debouncer {
    /// `ticks` is how long a switch is ignored after each change.
    pub const fn new(ticks: u8) -> Self {
        Self {
            state: 0,
            lockout: [0; BUTTON_COUNT],
            ticks,
        }
    }

    /// Call once per tick with the raw switch levels (1 = pressed).
    pub fn update(&mut self, raw: u32) -> u32 {
        for i in 0..BUTTON_COUNT {
            if self.lockout[i] > 0 {
                self.lockout[i] -= 1;
            } else if (raw ^ self.state) & (1 << i) != 0 {
                self.state ^= 1 << i;
                self.lockout[i] = self.ticks;
            }
        }
        self.state
    }
}

/// Makes the rear buttons press the buttons they are assigned to.
/// `None` leaves a rear button without a function.
pub fn apply_rear_map(buttons: u32, l4: Option<Button>, r4: Option<Button>) -> u32 {
    let mut out = buttons & !(Button::L4.mask() | Button::R4.mask());
    for (rear, target) in [(Button::L4, l4), (Button::R4, r4)] {
        if buttons & rear.mask() != 0 {
            if let Some(t) = target {
                out |= t.mask();
            }
        }
    }
    out
}

/// Hat value for the USB report: 0 is up, then clockwise in 45 degree steps, 8 is released.
/// Opposite directions cancel out, since a worn pad can close both contacts.
pub fn hat(buttons: u32) -> u8 {
    let on = |b: Button| (buttons & b.mask() != 0) as i8;
    let x = on(Button::Right) - on(Button::Left);
    let y = on(Button::Down) - on(Button::Up);
    match (x, y) {
        (0, -1) => 0,
        (1, -1) => 1,
        (1, 0) => 2,
        (1, 1) => 3,
        (0, 1) => 4,
        (-1, 1) => 5,
        (-1, 0) => 6,
        (-1, -1) => 7,
        _ => 8,
    }
}

/// Detects a set of buttons held together for a time, and fires once per hold.
pub struct Chord {
    mask: u32,
    hold: u16,
    count: u16,
}

impl Chord {
    pub const fn new(mask: u32, hold_ticks: u16) -> Self {
        Self {
            mask,
            hold: hold_ticks,
            count: 0,
        }
    }

    pub fn update(&mut self, buttons: u32) -> bool {
        if buttons & self.mask != self.mask {
            self.count = 0;
            return false;
        }
        self.count = self.count.saturating_add(1);
        self.count == self.hold
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn press_is_reported_on_the_same_tick() {
        let mut d = Debouncer::new(5);
        assert_eq!(d.update(Button::A.mask()), Button::A.mask());
    }

    #[test]
    fn bouncing_contacts_give_one_press() {
        let mut d = Debouncer::new(5);
        let a = Button::A.mask();
        let raw = [a, 0, a, 0, a, a, a, a, a, a];
        let edges = raw
            .iter()
            .scan(0, |last, &r| {
                let now = d.update(r);
                let changed = now != *last;
                *last = now;
                Some(changed as u32)
            })
            .sum::<u32>();
        assert_eq!(edges, 1);
    }

    #[test]
    fn short_tap_is_released_after_the_lockout() {
        let mut d = Debouncer::new(3);
        d.update(1);
        for _ in 0..3 {
            assert_eq!(d.update(0), 1);
        }
        assert_eq!(d.update(0), 0);
    }

    #[test]
    fn switches_are_debounced_independently() {
        let mut d = Debouncer::new(5);
        d.update(Button::A.mask());
        assert_eq!(d.update(Button::A.mask() | Button::B.mask()), 0b11);
    }

    #[test]
    fn hat_covers_all_directions() {
        use Button::*;
        let cases: [(&[Button], u8); 9] = [
            (&[Up], 0),
            (&[Up, Right], 1),
            (&[Right], 2),
            (&[Down, Right], 3),
            (&[Down], 4),
            (&[Down, Left], 5),
            (&[Left], 6),
            (&[Up, Left], 7),
            (&[], 8),
        ];
        for (pressed, want) in cases {
            let m = pressed.iter().fold(0, |m, b| m | b.mask());
            assert_eq!(hat(m), want, "{pressed:?}");
        }
    }

    #[test]
    fn opposite_directions_cancel() {
        use Button::*;
        assert_eq!(hat(Left.mask() | Right.mask()), 8);
        assert_eq!(hat(Left.mask() | Right.mask() | Up.mask()), 0);
        assert_eq!(hat(Up.mask() | Down.mask() | Left.mask() | Right.mask()), 8);
    }

    #[test]
    fn rear_buttons_copy_their_target() {
        let out = apply_rear_map(Button::L4.mask() | Button::X.mask(), Some(Button::A), None);
        assert_eq!(out, Button::A.mask() | Button::X.mask());
        assert_eq!(apply_rear_map(Button::R4.mask(), None, None), 0);
    }

    #[test]
    fn chord_fires_once_per_hold() {
        let m = Button::Home.mask() | Button::View.mask();
        let mut c = Chord::new(m, 3);
        let fired: Vec<bool> = (0..6).map(|_| c.update(m)).collect();
        assert_eq!(fired, [false, false, true, false, false, false]);
        c.update(0);
        assert!(!c.update(m));
    }
}
