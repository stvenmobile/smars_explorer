# smars_explorer

Software experiments for a SMARS Inventor robot: a small tracked robot
driven by a Pimoroni Inventor 2040 W, programmed in MicroPython.

This repo focuses on the software. The robot hardware design is the work of
others; see Credits below.

## Hardware

- Chassis and build: Kevin McAleer's SMARS Inventor (print the parts from his repo)
- Controller: Pimoroni Inventor 2040 W
- Motors: 2x N20 micro gear motors with magnetic encoders (6V, ~70 RPM)
- Power: LiPo Amigo Pro + 1S LiPo (substitute for the Galleon 400mAh, which isn't available in the US)
- Sensor: VL53L1X time-of-flight distance sensor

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
