# Decision log

Choices made while building this robot, with the reasons, so anyone building their own can decide
differently where their situation differs.

## 2026-12-25: Drive from a web page on the camera board instead of the micro:bit controller

**Decision:** control the robot from a single web page served by the XIAO ESP32S3 Sense camera board
over Wi-Fi, showing the live camera view and the driving controls together. The micro:bit
Joystick:bit V2 Bluetooth controller is retired. Its code stays in the repo (`src/ble_drive.py`,
`controller/`) but is no longer installed on the robot.

**Why:**
- Wi-Fi covers the whole house; the Bluetooth link from the micro:bit is roughly 10-15 m indoors.
- One page gives full control and vision on a phone, tablet or PC.
- Taking Bluetooth off the Inventor frees memory and processing time for the distance sensor and
  later autonomous features.
- The robot isn't for racing, and a top-speed cap is planned, so the small extra delay of Wi-Fi is
  acceptable.

**How:** the XIAO passes the page's controls to the Inventor over a two-wire serial link
(`src/robot.py`). The Inventor keeps all the safety features: obstacle stop, stopping when commands
stop, smoothed speed changes.

**Trade-offs (why you might choose differently):**
- Driving needs Wi-Fi and a charged camera battery. If either is missing, the robot can't be driven.
  The Bluetooth controller works with the Inventor alone, anywhere.
- Slightly more delay (phone, Wi-Fi, XIAO, serial link, Inventor) than Bluetooth straight to the
  Inventor. Fine for steady driving; less good for quick, precise moves.
- A physical joystick is nicer to drive with than on-screen controls.
- Away from home Wi-Fi, the XIAO could run its own access point (possible later addition).

## 2026-12-25: Distance sensor is a VL53L5CX (8x8), behind a flat front panel

The VL53L5CX gives an 8x8 grid of distances over about 45 degrees, so it can tell left, right and
low obstacles apart. It sits upside down behind the front panel; its lens also inverts the image, so
no rotation is needed in software. Needs ST's firmware file (`vl53l5cx_firmware.bin`) on the board.

## 2026-12-25: Inventor 2040 W mounted turned round

USB, battery and audio plugs face the rear (easy to reach); the Qw/ST sockets and I2C pads face the
front, next to the sensor. The motor cables were swapped between ports to keep "forward" forward.

## 2026-12-24: Camera powered by a swappable NP-BX1 battery

Hard case, built-in protection, 1240 mAh (about 4 hours of streaming), charged in its own charger.
Wired to the XIAO's BAT pads through a slide switch; the 5V pin isn't used because USB would
back-feed the battery and the battery voltage is too low for that input.
