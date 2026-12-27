# smars_explorer

![The finished robot](docs/images/phi.jpg)

Software experiments for a SMARS Inventor robot: a small tracked robot
driven by a Pimoroni Inventor 2040 W, programmed in MicroPython, with a
camera board on top so you can drive it from a web page and see what it sees.

This repo focuses on the software and a few custom printed parts. The robot
hardware design is the work of others; see Credits below.

## What it does

- **Drive from a web page** on your phone or computer: live camera picture, a drag joystick (or arrow
  keys / WASD), slow / normal / fast modes and a horn. The page also shows the distance ahead, an
  obstacle warning and the Wi-Fi signal.
- **Drive with the micro:bit Joystick:bit** over Bluetooth, straight to the Inventor. Both controllers
  work at the same time: whichever is being moved drives, and the joystick wins if both are. The
  robot also works with just the joystick and no camera board.
- **Obstacle stop:** the VL53L5CX 8x8 distance sensor stops forward driving when something is too
  close (the stopping distance grows with speed). Turning and reversing still work.
- **Fail-safe:** the motors stop if commands stop for 300 ms (page closed, Wi-Fi drop, joystick off).
- **Light bar animations** for forward, turning, reversing, braking and obstacle stops, plus a
  start-up sweep.
- **Camera board updates over Wi-Fi** (OTA), so it can stay on the robot.

## Hardware

- Chassis and build: Kevin McAleer's SMARS Inventor (print the parts from his repo), with full
  caterpillar tracks. Built with long N20 motors on a modified chassis (see
  [hardware/parts](hardware/parts/README.md) for the changes)
- Controller: Pimoroni Inventor 2040 W, mounted turned round (USB and battery plugs at the rear)
- Motors: 2x N20 encoder gear motors with JST-SH connectors
- Power: LiPo Amigo Pro + 1S LiPo (about 1100-1200 mAh) on a flat battery tray
- Front lights: Adafruit NeoPixel Stick (8 x 5050) in a custom light bar, on servo header 1
- Distance sensor: Pimoroni VL53L5CX 8x8 time-of-flight breakout, behind the front panel, on the
  I2C pads
- Horn: small speaker on the Inventor's audio output
- Camera (top deck): Seeed XIAO ESP32S3 Sense with its stick-on antenna, powered by a swappable
  Sony NP-BX1-type battery through a slide switch. Serial link to the Inventor: XIAO D6/D7/GND to
  Inventor GP1/GP0/GND
- Controller (optional): ELECFREAKS Joystick:bit V2 with a micro:bit

Custom printed parts are in [hardware/parts](hardware/parts/README.md): battery tray, light bar,
front panel with inlaid eyes, top deck with the NP-BX1 holder and wire slots, camera mount with the
power switch, and a snap-on camera lid with an inlaid Greek letter Phi. Build photos and wiring:
[docs/BUILD.md](docs/BUILD.md). When something isn't working: [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md). Why things are the way they are: [docs/DECISIONS.md](docs/DECISIONS.md).

## Software

| File | What it does |
|---|---|
| `src/robot.py` | Main robot program: drive from the web page (camera board, serial link) or the micro:bit joystick (Bluetooth), obstacle stop, light bar, horn |
| `src/main.py` | Runs at power-up; starts `robot.py` |
| `src/lightbar.py` | Front light bar (run on its own to test it) |
| `src/sensor_test.py` | VL53L5CX distance sensor test: prints the 8x8 grid |
| `src/motor_test.py` | Step-by-step motor and encoder test, robot on a box |
| `src/ble_joystick_test.py` | micro:bit Bluetooth link test |
| `src/ble_drive.py` | Earlier joystick-only driving program (kept for reference; `robot.py` now does this too) |
| `firmware/camera_web/` | Camera board sketch (Arduino): web page with live video and driving controls, relays to the Inventor, OTA updates. See [firmware](firmware/README.md) |
| `controller/joystick_ble.js` | micro:bit program for the Joystick:bit (MakeCode). See [controller](controller/README.md) |
| `hardware/parts/make_parts.py` | Generates the custom printed parts (STL files in `hardware/parts/stl/`) |

## Getting started

1. **Inventor 2040 W:** flash Pimoroni's MicroPython and copy the robot program onto it:
   [docs/SETUP.md](docs/SETUP.md). The distance sensor also needs ST's `vl53l5cx_firmware.bin` on
   the board (see [docs/BUILD.md](docs/BUILD.md)).
2. **Camera board:** set up the Arduino IDE, add your Wi-Fi details and upload the sketch:
   [firmware/README.md](firmware/README.md).
3. **Joystick (optional):** program the micro:bit: [controller/README.md](controller/README.md).

## Known issues

- **The distance sensor sometimes sees the floor.** The VL53L5CX sits only about 3 cm above the floor
  and its view is split into 8 rows; the lower rows look down at the floor a short way ahead. On a
  shiny wooden floor, and when the robot rocks forward while braking or crossing floorboard gaps, the
  floor can look like an obstacle and trigger a false obstacle stop. `SENSOR_ROWS` near the top of
  `src/robot.py` sets which rows count: `range(0, 6)` stopped far too often, `range(0, 5)` still
  stops occasionally, and `range(0, 4)` still sometimes; `range(0, 3)` works well and is the setting now. Fewer
  rows means fewer false stops, but objects lower than the sensor (about 3 cm) may not be seen.
  A better fix, planned: make each row ignore readings at the distance where the floor should be.

## Credits

- **Co-author: Claude** (Anthropic's AI assistant) wrote all of the code in this repo (the robot
  program, the camera board sketch, the micro:bit controller program and the test programs) and
  most of the custom CAD designs (`hardware/parts/make_parts.py`), working with the repo owner, who
  set the goals and design direction, made the decisions, took the measurements, and did the
  printing, building, wiring and testing.
- **SMARS robot** - originally designed by Kevin Thomas
  ([Thingiverse](https://www.thingiverse.com/thing:2662828)).
- **SMARS Inventor chassis and build** - designed by Kevin McAleer
  ([kevsrobots.com](https://www.kevsrobots.com/blog/smars_inventor.html),
  [GitHub](https://github.com/kevinmcaleer/smars_inventor)).
  His STL files and code are not redistributed here; get them from his repo.

## License

The software in this repository is original work released under the
[MIT License](LICENSE). It does not cover the SMARS or SMARS Inventor
hardware designs, which belong to their respective authors.
