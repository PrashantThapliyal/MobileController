# First prototype: build it and learn the riskiest things

The aim is to answer four questions with cheap parts, before paying for moulds or custom boards:

1. Does an Android phone, a Windows PC and an iPhone each recognise the controller?
2. Do the sticks and triggers feel right and read cleanly?
3. Does the shell hold a phone firmly and fit your hands?
4. Can the charging chip charge the phone while the controller works, and does each phone's bypass setting accept it?

## Buy

| Part | Quantity |
| --- | --- |
| Raspberry Pi Pico (RP2040) development board | 1 |
| Hall or TMR stick module, the exact model you may use in production, with breakout boards | 2 |
| HAL49E sensors and 4 x 2 mm magnets | 4 each |
| PY32F003 development board, for the left grip, and a programmer for it (SWD) | 1 |
| Tactile push buttons | 18 |
| USB-C plug breakout, 5.1 kΩ and 1 kΩ resistors, 10 nF capacitors | 1 set |
| LDR6023C and its reference board, from the maker or a distributor | 1 |
| 3D printed set from `hardware/enclosure/stl` | 1 |
| Phones: two Android models of different length, and one iPhone 15 or later | borrow |

## Wire

Follow `hardware/electronics/pinout.csv` for the Pico and `left-pinout.csv` for the left board, by **port name** and not by package
pin number. The Pico uses GPIO24 and GPIO25 itself. GPIO25 also drives its light and receives from the left board, so if that link has
errors, test it on a bare RP2040 board that brings out every pin. Each button goes from its port to ground. The chips' own pull-ups are used.
Each stick and trigger output goes through 1 kΩ, with 10 nF to ground after it, and then to its port. Join the two boards with
four wires as in the table in `hardware/electronics/README.md`. Power sticks and sensors from 3.3 V.

## Try, in this order

| Step | Pass when |
| --- | --- |
| Flash the firmware and plug into Windows or Linux | It appears as one gamepad with 2 sticks, 2 triggers, a hat and 14 more buttons |
| Pull out the wires between the two boards while holding a left button | The button lets go, the right side keeps working, and the left side is back when you reconnect it |
| Plug into each Android phone | Every control acts correctly in a gamepad tester app and in two games |
| Plug into an iPhone | Write down exactly what happens. This decides the iPhone plan |
| Unplug and replug 50 times | It is recognised every time |
| Calibrate, save, unplug, replug | The calibration is still there |
| Send the update command | The chip shows up on a computer as a drive named RPI-RP2 |
| Add the charging board | The phone charges and the controller still works |
| Turn on the phone's own bypass or pause charging setting, with the maker's PPS charger | Write down for each phone whether the setting stays on and whether the battery level holds still |
| Film the button and the screen at 240 frames per second | You have a measured delay, not a guess |
| Give the printed shell to ten players for 30 minutes | Fewer than two report pain or a slipping phone |

Do not order custom boards or moulds until the first three rows pass.
