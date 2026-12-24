//! Keeps the settings in the last two flash pages.

use embassy_stm32::flash::{Blocking, Flash};
use embassy_stm32::peripherals::FLASH;
use embassy_stm32::Peri;
use gamepad_core::settings::{choose, Settings, RECORD_LEN};

const PAGE: u32 = 2048;
/// Must stay outside the FLASH region of memory.x.
const PAGES: [u32; 2] = [124 * 1024, 126 * 1024];

pub struct Store {
    flash: Flash<'static, Blocking>,
    next_page: usize,
    sequence: u32,
}

impl Store {
    pub fn open(flash: Peri<'static, FLASH>) -> (Self, Settings) {
        let mut flash = Flash::new_blocking(flash);
        let mut pages = [[0xFF; RECORD_LEN]; 2];
        for (at, page) in PAGES.iter().zip(&mut pages) {
            // A page that can't be read stays blank, and `choose` skips it.
            let _ = flash.blocking_read(*at, page);
        }
        let (settings, sequence, next_page) = choose([&pages[0], &pages[1]]);
        (
            Self {
                flash,
                next_page,
                sequence,
            },
            settings,
        )
    }

    /// The processor stands still while a page is erased, about 20 to 40 ms.
    pub fn save(&mut self, settings: &Settings) {
        let at = PAGES[self.next_page];
        let record = settings.to_record(self.sequence);
        if self.flash.blocking_erase(at, at + PAGE).is_ok()
            && self.flash.blocking_write(at, &record).is_ok()
        {
            self.next_page ^= 1;
            self.sequence = self.sequence.wrapping_add(1);
        }
    }
}
