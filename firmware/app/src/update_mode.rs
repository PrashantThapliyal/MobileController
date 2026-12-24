//! Starts the USB bootloader that ST puts in the chip's ROM, so that firmware can be
//! updated over the same cable. It can't be overwritten, so a failed update can be repeated.

use core::mem::MaybeUninit;
use core::ptr::{addr_of, addr_of_mut};

const REQUESTED: u32 = 0xB007_10AD;
/// Start of the system memory of the STM32C0 series.
const ROM: *const u32 = 0x1FFF_0000 as *const u32;

/// Survives a reset, because the startup code doesn't clear this section.
#[unsafe(link_section = ".uninit.UPDATE_FLAG")]
static mut FLAG: MaybeUninit<u32> = MaybeUninit::uninit();

pub fn request() -> ! {
    // SAFETY: there is one core, and nothing else uses the flag.
    unsafe { addr_of_mut!(FLAG).cast::<u32>().write_volatile(REQUESTED) };
    cortex_m::peripheral::SCB::sys_reset()
}

/// Call first in `main`, while the chip is still as it was after the reset.
pub fn enter_if_requested() {
    // SAFETY: as above. Any bit pattern is a valid u32, and the ROM starts with a vector table.
    unsafe {
        let flag = addr_of_mut!(FLAG).cast::<u32>();
        if addr_of!(FLAG).cast::<u32>().read_volatile() != REQUESTED {
            return;
        }
        flag.write_volatile(0);
        cortex_m::asm::bootload(ROM);
    }
}
