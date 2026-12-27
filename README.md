# smars_explorer

Software experiments for a SMARS Inventor robot: a small tracked robot
driven by a Pimoroni Inventor 2040 W, programmed in MicroPython.

This repo focuses on the software. The robot hardware design is the work of
others; see Credits below.

## Hardware

- Chassis and build: Kevin McAleer's SMARS Inventor (print the parts from his repo), with
  full caterpillar tracks
- Controller: Pimoroni Inventor 2040 W, mounted turned round (USB and battery plugs at the rear)
- Motors: 2x N20 encoder gear motors with JST-SH connectors
- Power: LiPo Amigo Pro + 1S LiPo (about 1100-1200 mAh) on a flat battery tray
- Front lights: Adafruit NeoPixel Stick (8 x 5050) in a custom light bar, on servo header 1
- Distance sensor: Pimoroni VL53L5CX 8x8 time-of-flight breakout, behind the front panel
- Horn: small speaker on the Inventor's audio output
- Camera (top deck): Seeed XIAO ESP32S3 Sense, powered by a swappable Sony NP-BX1-type battery

Control: a web page on the camera board (live video + driving controls) over Wi-Fi, and/or the
micro:bit Joystick:bit over Bluetooth ([controller](controller/README.md)). Both work at the same
time; the robot also works with just the joystick and no camera. Why: [docs/DECISIONS.md](docs/DECISIONS.md).
Custom printed parts (battery tray, light bar, top deck with battery holder, camera mount, front
panel with eyes) are in [hardware/parts](hardware/parts/README.md). Build photos and wiring:
[docs/BUILD.md](docs/BUILD.md).

## Software

| File | What it does |
|---|---|
| `src/robot.py` | Main robot program: drive from the web page (camera board, serial link) or the micro:bit joystick (Bluetooth) |
| `src/main.py` | Runs at power-up; starts `robot.py` |
| `src/lightbar.py` | Front light bar (run on its own to test it) |
| `src/sensor_test.py` | VL53L5CX distance sensor test: prints the 8x8 grid |
| `src/motor_test.py` | Step-by-step motor and encoder test, robot on a box |
| `firmware/camera_web/` | Camera board sketch (Arduino): web page with live video and driving controls, relays to the Inventor. See [firmware](firmware/README.md) |
| `src/ble_joystick_test.py` | micro:bit Bluetooth link test |
| `src/ble_drive.py` | Earlier joystick-only driving program (kept for reference; `robot.py` now does this too) |

## Getting started

See [docs/SETUP.md](docs/SETUP.md) to flash MicroPython onto the Inventor 2040 W
and copy this project onto it.

## Credits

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
