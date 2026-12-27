# Build notes and photos

Work in progress: the build as of December 2026.

## Front view

![Front view with panel, eyes and light bar](images/build_front.jpg)

- Black front panel with printed eyes (AMS multi-colour), the VL53L5CX looking out through the window
  below them, and the NeoPixel light bar underneath.
- Top deck with the camera mount at the front and the NP-BX1 holder behind it.

## Inventor 2040 W on the battery tray

![Inventor on the standoffs](images/build_inventor_top.jpg)

- The Inventor is mounted **turned round**: USB, battery (BAT) and audio plugs face the rear, and the
  two Qw/ST sockets and the I2C/BG pads are at the front, next to the distance sensor.
- 22 mm M2.5 standoffs at the corners carry the top deck.
- The light bar's servo cable plugs into **servo header 1** (signal / + / -).
- A small speaker on the **AUDIO** connector is the horn.

## Distance sensor wiring

![VL53L5CX wired to the Inventor's I2C/BG pads](images/build_sensor_wiring.jpg)

- Four wires from the VL53L5CX (mounted upside down on the back of the front panel) to the Inventor's
  **I2C/BG** pads at its front edge: 3V3, SDA, SCL and GND. INT isn't used.
- The sensor needs ST's firmware file, `vl53l5cx_firmware.bin`, in the **root** of the Inventor's
  filesystem (Thonny: right-click > Upload to /). Get it from Pimoroni's
  [VL53L5CX MicroPython guide](https://learn.pimoroni.com/article/micropython-and-vl53l5cx).
- Test it with `src/sensor_test.py`.

## Battery tray

![Battery tray with the Inventor lifted](images/build_battery_tray.jpg)

- The 1S LiPo sits on the flat tray, held by an adhesive pad, between the four Inventor posts; the
  support riser under the middle of one side props up the board.
- The motor encoder cables loop round to the Inventor's motor ports.
- The tray is held to the chassis ribs by M2.5 screws into heat-set inserts.

## Tracks

![Track links and pins](images/build_tracks.jpg)

- 16 links per side, joined with lengths of 1.75 mm filament as pins.
- **Pin ends melted wider with a soldering iron:** after pushing each pin through, touch the iron
  briefly to both ends so they mushroom out a little. That stops the pins working loose while the
  robot drives. Keep the heads small and don't press them against the link, or the joint gets stiff.
### Track tension: get this right

![Track tension, side view](images/build_track_tension.jpg)

**Correct track tension is essential for a smooth-running robot.** The photo shows mine: the track
sags visibly along the bottom run. That may be a little looser than it needs to be, but **too loose is
far better than too tight.**

What the motor tests showed (`src/motor_test.py`, robot on a box):
- A slightly tight track (about half a millimetre too short) cost **20-50 % of the motor's speed**,
  needed much more power to start at low speed, and made the speed pulse once per lap.
- The looser track cost only **2-8 %**, and both sides ran within 3 % of each other.

If a track is tight: flex every joint first (a stiff joint feels just like a tight track), check
nothing rubs on the chassis, then reprint the links slightly longer (see the build notes in
[hardware/parts](../hardware/parts/README.md)). Check a loose track doesn't jump teeth when turning on
carpet.

## Camera board wiring (XIAO ESP32S3 Sense)

![Battery leads with fork lugs, and the antenna](images/build_camera_battery_leads.jpg)

- Battery leads soldered to the **BAT+ / BAT- pads** on the underside of the XIAO, ending in fork lugs
  that go under the NP-BX1 holder's contact screws. The slide switch goes in the + lead.
- **Fit the antenna.** The XIAO ESP32S3 has no antenna on the board, only the U.FL socket. Without the
  stick-on antenna it still joins the Wi-Fi but the signal is about -86 dBm and the web page won't
  load; with it, -52 dBm. Press the plug straight down until it clicks.
- **Where the antenna went:** the flat antenna is stuck under the camera lid (the Phi cover), on the
  inside of the top. That's the highest point on the robot and it's plastic, away from the battery and
  metal, so the signal is good. Leave a little slack in the antenna cable so the lid can be lifted off.

![BAT pads on the underside, covered with hot glue](images/build_camera_bat_pads.jpg)

- The BAT pads are small and close together: after soldering, a blob of hot glue over the joints
  takes the strain off the pads and stops the two wires touching.

![Serial link wires to the Inventor](images/build_camera_serial_wires.jpg)

- Three wires to the Inventor's GPIO header, loosely twisted together: **D6 (TX) to GP1**,
  **D7 (RX) to GP0**, and **GND to GND**. One ground wire only, run with the two signal wires.

![Camera side of the XIAO](images/build_camera_front.jpg)

- The camera sits on the Sense expansion board on top. Firmware and setup:
  [firmware/README.md](../firmware/README.md).

## Driving from the web page

![The robot's first drive: live camera view on the web page](images/web_page_first_drive.jpg)

The first drive from the web page, with the camera board on the robot: it rolled up to a
Wall-E figure and the status line shows the link to the Inventor working (robot connected,
21 cm to the figure ahead). The camera sits on its side in the mount, so the picture is turned
270 degrees on the page (`VIDEO_ROTATION` in the sketch). Setup and settings:
[firmware/README.md](../firmware/README.md).

## Wiring summary

| From | To |
|---|---|
| LiPo | LiPo Amigo Pro BAT; Amigo DEVICE to the Inventor's BAT socket |
| Left / right motor (with encoder) | Inventor motor ports, swapped so "forward" drives forward (see `src/motor_test.py`) |
| NeoPixel stick DIN / 5V / GND | Servo header 1: signal / + / - (GP10) |
| VL53L5CX 3V-6V / SDA / SCL / GND | Inventor I2C/BG pads: 3V3 / SDA / SCL / GND (INT not used yet) |
| Speaker | Inventor AUDIO connector |
| NP-BX1 contacts (+ / -) via fork lugs | Slide switch, then the XIAO ESP32S3's BAT+ / BAT- pads |
| XIAO D6 (TX) / D7 (RX) / GND | Inventor GP1 (RX) / GP0 (TX) / GND, 115200 baud |

See [hardware/parts](../hardware/parts/README.md) for the printed parts and build notes (motor height,
shaft holes, track tension).

## To do

- **Battery level monitoring** for both batteries, shown on the web page with a low-battery warning
  (and the light bar flashing when the robot's LiPo is nearly empty). Hardware per battery: a
  divider of 2 x 100 kOhm resistors from battery + to GND, with a 100 nF capacitor across the lower
  one; the middle point goes to an ADC pin and the voltage is the reading x 2 (a full 4.2 V battery
  reads 2.1 V, safely under the 3.3 V limit).

  | Battery | Battery + from | ADC pin |
  |---|---|---|
  | Robot LiPo | Inventor BAT input (after the Amigo's switch) | Inventor A0 (GP26), GPIO/ADC header |
  | Camera NP-BX1 | Switched + lead to the XIAO's BAT+ pad | XIAO D0 / A0 |

  Rough charge levels: 4.2 V full, 3.8 V about 60%, 3.7 V about 40-50%, 3.5 V about 10% (charge),
  3.3 V empty. Average the readings, since the voltage dips 0.1-0.2 V while the motors run. (The
  Pico W's own supply-voltage pin is shared with the wireless chip, so the divider is the cleaner way.)
  Software to follow once the dividers are fitted: the Inventor adds its voltage to the status message,
  the camera board adds its own, and the page shows both.

## The finished robot

![The finished robot](images/phi.jpg)

The finished robot, with the Greek letter Phi inlaid in the camera lid. Under the lid: the
camera board and its flat antenna (stuck to the inside of the top). Below: the black front panel
with the eyes and the VL53L5CX distance sensor, and the light bar along the bottom.
