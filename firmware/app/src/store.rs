//! Keeps the settings in the last two sectors of the flash chip.

use embassy_rp::flash::{Blocking, Flash};
use embassy_rp::peripherals::FLASH;
use embassy_rp::Peri;
use gamepad_core::settings::{choose, Settings, RECORD_LEN};

const FLASH_SIZE: usize = 1024 * 1024;
const SECTOR: u32 = 4096;
/// The flash is written in whole pages of this size.
const WRITE: usize = 256;
/// Must stay outside the FLASH region of memory.x.
const SECTORS: [u32; 2] = [1016 * 1024, 1020 * 1024];

pub struct Store {
    flash: Flash<'static, FLASH, Blocking, FLASH_SIZE>,
    next_sector: usize,
    sequence: u32,
}

impl Store {
    pub fn open(flash: Peri<'static, FLASH>) -> (Self, Settings) {
        let mut flash = Flash::new_blocking(flash);
        let mut pages = [[0xFF; RECORD_LEN]; 2];
        for (at, page) in SECTORS.iter().zip(&mut pages) {
            // A sector that can't be read stays blank, and `choose` skips it.
            let _ = flash.blocking_read(*at, page);
        }
        let (settings, sequence, next_sector) = choose([&pages[0], &pages[1]]);
        (
            Self {
                flash,
                next_sector,
                sequence,
            },
            settings,
        )
    }

    /// The processor stands still while a sector is erased, typically 50 ms and at most a few hundred.
    pub fn save(&mut self, settings: &Settings) {
        let at = SECTORS[self.next_sector];
        let mut page = [0xFF; WRITE];
        page[..RECORD_LEN].copy_from_slice(&settings.to_record(self.sequence));
        if self.flash.blocking_erase(at, at + SECTOR).is_ok()
            && self.flash.blocking_write(at, &page).is_ok()
        {
            self.next_sector ^= 1;
            self.sequence = self.sequence.wrapping_add(1);
        }
    }
}
