//! Starts the USB bootloader that is built into the chip's ROM. It shows up as a drive on a
//! computer, and can't be overwritten, so a failed update can be repeated.

pub fn request() -> ! {
    embassy_rp::rom_data::reset_to_usb_boot(0, 0);
    // The ROM resets the chip within a few milliseconds.
    loop {
        cortex_m::asm::wfi();
    }
}
