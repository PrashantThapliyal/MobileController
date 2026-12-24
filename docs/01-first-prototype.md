# First prototype: build it and learn the riskiest things

The aim is to answer four questions for under about $300 in parts, before paying for moulds or custom boards:

1. Does an Android phone, a Windows PC and an iPhone each recognise the controller?
2. Do the sticks and triggers feel right and read cleanly?
3. Does the shell hold a phone firmly and fit your hands?
4. Can the charging chip charge the phone while the controller works?

## Buy

| Part | Quantity |
| --- | --- |
| ST Nucleo-C071RB development board | 1 |
| Hall or TMR stick module, the exact model you may use in production, with breakout boards | 2 |
| DRV5055A2 sensors and 4 x 2 mm magnets | 4 each |
| Tactile push buttons | 18 |
| USB-C plug breakout, 5.1 kΩ and 1 kΩ resistors, 10 nF capacitors | 1 set |
| LDR6023C and its reference board, from the maker or a distributor | 1 |
| 3D printed set from `hardware/enclosure/stl` | 1 |
| Phones: two Android models of different length, and one iPhone 15 or later | borrow |

## Wire

Follow `hardware/electronics/pinout.csv` by **port name**, not package pin number, because the Nucleo's chip
has a different package. Each button goes from its port to ground. The chip's own pull-ups are used. Each
stick and trigger output goes through 1 kΩ to its port, with 10 nF from the port to ground. Power sticks and
sensors from 3.3 V. Check the Nucleo manual for ports that its own button, LED or USB connector already uses.

## Try, in this order

| Step | Pass when |
| --- | --- |
| Flash the firmware and plug into Windows or Linux | It appears as one gamepad with 2 sticks, 2 triggers, a hat and 14 more buttons |
| Plug into each Android phone | Every control acts correctly in a gamepad tester app and in two games |
| Plug into an iPhone | Write down exactly what happens. This decides the iPhone plan |
| Unplug and replug 50 times | It is recognised every time |
| Calibrate, save, unplug, replug | The calibration is still there |
| Send the update command | The chip shows up in ST's programming tool |
| Add the charging board | The phone charges and the controller still works |
| Film the button and the screen at 240 frames per second | You have a measured delay, not a guess |
| Give the printed shell to ten players for 30 minutes | Fewer than two report pain or a slipping phone |

Do not order custom boards or moulds until the first three rows pass.
