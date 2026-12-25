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
| SGM3157 analog switches on breakout boards | 2 |
| Tactile push buttons | 18 |
| USB-C plug breakout, 5.1 kΩ and 1 kΩ resistors, 10 nF capacitors | 1 set |
| LDR6023C and its reference board, from the maker or a distributor | 1 |
| ES8156 on a breakout board, a 3.5 mm jack with a switch contact, wired headphones | 1 set |
| 3D printed set from `hardware/enclosure/stl` | 1 |
| Phones: two Android models of different length, and one iPhone 15 or later | borrow |

## Wire

Follow `hardware/electronics/pinout.csv` by **port name**, not package pin number, because the Pico has its
own pin numbers. The Pico uses GPIO23, GPIO24, GPIO25 and GPIO29 itself, so L3, L1, the switch control and one
analog input clash with it. Test those four on a bare RP2040 board that brings out every pin, or leave them out at first. Each button goes from its port to ground. The chip's own pull-ups are used. Each
stick and trigger output goes through 1 kΩ, with 10 nF to ground after it. The left stick then goes straight to its
ports. The right stick and both triggers go through the two analog switches, as `design.py` shows. Power sticks and
sensors from 3.3 V. 

## Try, in this order

| Step | Pass when |
| --- | --- |
| Flash the firmware and plug into Windows or Linux | It appears as one gamepad with 2 sticks, 2 triggers, a hat and 14 more buttons |
| Plug into each Android phone | Every control acts correctly in a gamepad tester app and in two games |
| Plug into an iPhone | Write down exactly what happens. This decides the iPhone plan |
| Unplug and replug 50 times | It is recognised every time |
| Calibrate, save, unplug, replug | The calibration is still there |
| Send the update command | The chip shows up on a computer as a drive named RPI-RP2 |
| Add the charging board | The phone charges and the controller still works |
| Turn on the phone's own bypass or pause charging setting, with the maker's PPS charger | Write down for each phone whether the setting stays on and whether the battery level holds still |
| Plug in headphones | The controller reconnects within a second, sound moves to the headphones, and it goes back when you unplug |
| Play a game with headphones for 30 minutes | No clicks, gaps or lost button presses |
| Film the button and the screen at 240 frames per second | You have a measured delay, not a guess |
| Give the printed shell to ten players for 30 minutes | Fewer than two report pain or a slipping phone |

Do not order custom boards or moulds until the first three rows pass.
