# Test plan

EVT, DVT and PVT are the three trial builds: does it work, is the design right, can the factory repeat it.
Limits marked * are our own targets, chosen without test data. Revisit them after the first build.

## Design tests

| Test | Pass limit | Samples | Build |
| --- | --- | --- | --- |
| Phones recognised | At least 20 USB-C Android models, plus Windows and Linux | 3 | EVT |
| Delay from press to USB report | 5 ms or less* | 3 | EVT |
| Stick centre after release | Within 2% of centre* | 10 | EVT |
| Stick life | 2 million circles, then centre within 4%* | 6 | DVT |
| Trigger life | 1 million pulls* | 6 | DVT |
| Face buttons and D-pad life | 2 million presses* | 6 | DVT |
| Bridge slide life | 10,000 full strokes, still grips a phone* | 6 | DVT |
| Plug life | 5,000 insertions* | 6 | DVT |
| Drop, without phone | 1.0 m onto wood over concrete, 10 faces and corners, still works* | 10 | DVT |
| Grip on phone | A 240 g dummy stays in place when shaken and turned upside down* | 5 | EVT |
| Phone damage | No marks on glass or frame after 1,000 insertions | 5 | DVT |
| Charging heat | No outside surface above 43 °C at 25 °C room temperature* | 3 | EVT |
| Bypass charging | On phones that have the setting, the battery neither charges nor drains in 30 minutes of play | 5 | EVT |
| Charger types | PD, PPS and plain USB chargers from ten makers all charge the phone | 3 | EVT |
| Sound | No gaps in an hour of play, and no hum while charging | 3 | EVT |
| Jack life | 5,000 insertions, the maker's own rating | 6 | DVT |
| Charger fault | No voltage above the phone's request reaches the plug | 3 | EVT |
| Static discharge | 4 kV contact and 8 kV air, recovers by itself | 5 | DVT |
| Hot, cold and humid storage | Works after 48 h at 60 °C with 90% humidity, and 48 h at -20 °C* | 5 | DVT |
| Skin contact and restricted substances | Lab reports for shell, pads and ink | - | DVT |

## Every unit at the factory

About 60 seconds on a jig. The firmware's test messages (`firmware/core/src/protocol.rs`) already support it.

1. Load the firmware through the six test pads.
2. Read the firmware version over USB.
3. Press all 18 buttons and see each one turn on and off alone.
4. Sweep both sticks and both triggers, then save the calibration.
5. Check that the resting stick position is within limits.
6. Measure current drawn: under 60 mA* without charging or headphones.
7. Plug in a charger and check the voltage at the phone plug.
8. Plug a test load into the headphone jack. Check that the speaker appears and that both sides play a tone.
9. Look at the shell gaps, print and colour against the signed sample.
10. Print the serial number and store the results against it.

## Outgoing inspection

Use ISO 2859-1 general level II. Allow no safety faults, 0.65% major faults and 2.5% minor faults.
