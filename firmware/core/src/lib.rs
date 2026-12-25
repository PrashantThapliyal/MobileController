//! Everything in the controller that does not touch hardware: calibration, input
//! shaping, debouncing, the USB report and the saved settings.
//!
//! It is `no_std` with integer math only, because the microcontroller has no FPU,
//! and it runs on a desktop so that it can be tested there.
#![cfg_attr(not(test), no_std)]

pub mod audio;
pub mod buttons;
pub mod calibration;
pub mod engine;
pub mod protocol;
pub mod report;
pub mod settings;
pub mod shaping;
