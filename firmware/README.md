# Firmware

Rust firmware for the RP2040 on the right-hand board and the small PY32F003 on the left-hand board.

- `core/` holds all the behaviour with no hardware in it: debouncing, stick shaping, triggers, calibration,
  profiles, the USB report, the settings protocol and the messages from the left grip. It runs and is tested on any computer.
- `app/` connects `core` to the main chip: pins, analog inputs, USB, flash and the bootloader.
- `left/` runs on the left grip's chip. It reads the controls and sends them on, and decides nothing.

```
cargo test                       # the logic, on your computer
rustup target add thumbv6m-none-eabi
cd app && cargo build --release  # the image for the main chip
cd ../left && cargo build --release  # the image for the left chip
```

Both images have been built but never run on a real chip. First things to check on a development board:
the wire between the two chips, USB detection by Android, Windows and iPhone, the jump to the built-in bootloader, and saving settings while USB stays connected.

**Before selling anything**, replace the USB vendor and product ID in `app/src/main.rs`. The one there,
0x1209:0x0001, is only for private testing.

The controller always presents the same USB description and never tries to guess which system it is
plugged into. That is deliberate, so keep it that way.

Hold View, Menu and Home for three seconds to start calibration. Circle both sticks, pull both triggers,
then hold the same buttons again to save.
