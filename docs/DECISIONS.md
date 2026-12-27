# Decision log

Choices made while building this robot, with the reasons, so anyone building their own can decide
differently where their situation differs.

## 2026-12-26: Drive from the web page AND the micro:bit joystick

**Decision:** `src/robot.py` accepts both at once: the camera board's web page (serial link) and the
micro:bit Joystick:bit over Bluetooth, straight to the Inventor. This partly reverses the decision
below to retire the joystick.

**Why:**
- The web page, seeing what the camera sees, is the most interesting way to drive, but driving with
  the physical joystick on its own is still fun from time to time.
- The robot is now usable without the camera board fitted, or with its battery flat, or away from
  Wi-Fi: the joystick needs only the Inventor.

**How:** whichever controller is being moved drives. If both are moved at once the joystick wins,
so the person holding it can always take over. Either can change the mode or sound the horn, and the
micro:bit's display follows mode changes made on the page. All the safety features apply to both.
The robot keeps looking for the joystick in the background, so it can be switched on at any time.

**Trade-offs:** Bluetooth is back on the Inventor, which costs memory and some processing time.
The earlier Bluetooth-only program ran fine alongside the distance sensor and light bar, so this is
acceptable for now. `USE_JOYSTICK = False` at the top of `robot.py` turns it off again if the
memory is needed later.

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
