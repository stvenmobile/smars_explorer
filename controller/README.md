# Controller: micro:bit Joystick:bit V2 over Bluetooth

The ELECFREAKS Joystick:bit V2 (micro:bit inside) talks to the robot's Pico W over
Bluetooth LE using the micro:bit's Bluetooth UART service. No PC is involved.

| Joystick:bit | micro:bit pin |
|---|---|
| Stick X / Y | P1 / P2 (analog) |
| Buttons C, D, E, F | P12, P13, P14, P15 |
| Buzzer | P0 |
| Vibration motor | P16 |

## 1. Program the micro:bit

1. Open <https://makecode.microbit.org>, then **New Project**.
2. **Extensions**, search **bluetooth**, and add it. Accept when it says the radio
   extension will be removed (they can't be used together).
3. Gear icon, then **Project Settings**: turn on
   **No Pairing Required: Anyone can connect via Bluetooth**, then **Save**.
4. Switch to the **JavaScript** tab, replace everything with `joystick_ble.js`.
5. **Download** and copy the `.hex` to the MICROBIT drive (or use WebUSB).

The micro:bit shows a diamond while it waits, a tick when the robot connects, and
vibrates once on connect.

## 2. Run the test on the robot

1. Copy `src/ble_joystick_test.py` to the Inventor (Thonny: right-click, **Upload to /**).
2. Open it in Thonny and press **Run**.
3. Turn on the controller. The Inventor should find it, connect, and print the stick
   values a few times a second, plus the update rate every 5 s.

What to check:
- Stick moves the Inventor's LEDs: direction = colour, how far = brightness.
- **C** vibrates the controller and **E** shows "OK" on the micro:bit.
- Switch the controller off: within 300 ms the LEDs go red and it prints **LOST**.
  That's the failsafe the motor code will use.
- Rate should be around 15-20 updates/s.

## 3. Drive the robot

1. Put the robot on a box so the tracks are off the table.
2. Copy `src/ble_drive.py` to the Inventor, open it in Thonny and press **Run**.
3. Turn on the controller. When it connects, the micro:bit shows **2** (normal mode) and the
   Inventor's LEDs turn white.
4. Push the stick forward: both tracks should run forward. If not, change `INVERT_Y` (and
   `INVERT_X` if left and right are swapped) at the top of the file.
5. To drive without the USB cable: Thonny **File > Save as > Raspberry Pi Pico**, name it
   `main.py`. It starts by itself when the robot is switched on.

| Control | Does |
|---|---|
| Stick forward / back | Drive forward / back |
| Stick left / right | Turn (spin in place with no forward) |
| C / D / E | Slow / normal / fast mode (micro:bit shows 1 / 2 / 3) |
| F | Horn: a tone from the robot's speaker while held (once a speaker is fitted to the Inventor's AUDIO connector) |

The motors stop if no data arrives for 300 ms or the controller disconnects (LEDs go red).

## Message format

micro:bit to robot, one line per update: `x,y,buttons`
- `x`, `y`: 0-1023, centre about 512
- `buttons`: bits 0-3 = C, D, E, F; bit 4 = A; bit 5 = B

Robot to micro:bit: `V` (vibrate), `S<text>` (show text). The controller doesn't beep: the micro:bit's
music functions crashed it when used together with Bluetooth.

## Troubleshooting

- **"No micro:bit found"**: check the micro:bit shows the diamond; move it closer;
  make sure the program with the bluetooth extension is the one flashed.
- **Connects, then errors reading the UART service**: "No Pairing Required" probably
  isn't set. Change it in Project Settings and download again.
- **Stick reads backwards**: we'll flip axes in the robot code; no change needed here.
