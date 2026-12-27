# Troubleshooting

What the robot's lights and messages tell you, and how to track down a problem.

## The light bar

The light bar along the bottom of the front shows what `robot.py` is doing.

| Light bar | Meaning |
|---|---|
| Red sweep left-right-left, then a rainbow | `robot.py` is starting (every time the robot is switched on or reset) |
| Dark for 1-2 seconds after the rainbow | Normal: the distance sensor is loading its firmware |
| **Solid blue** | Running, waiting for a controller (web page or joystick) |
| Dim green / white / purple | Connected, standing still, in slow / normal / fast mode |
| Outer two LEDs bright white | Driving forward |
| Blue sweep from the middle to one side | Turning that way |
| Red flash | Reversing, or just stopped (braking) |
| **Fast red flash** | Obstacle stop: something is too close ahead. Turning and reversing still work |
| **Solid red** | Commands stopped: the web page was closed or lost Wi-Fi, or the joystick went quiet. Motors are off |
| **Dark, and stays dark** | `robot.py` stopped with an error. Check Thonny (below) to see why |
| **Start-up sweep keeps repeating** | The Inventor keeps restarting: usually a low battery (most likely when the motors start), or a loose power connection. Charge the LiPo |

The Inventor's own small LEDs (on the board) follow the same idea: blue while waiting, the mode colour
(green / white / purple) when connected, red when commands stopped.

## The web page status line

| Status | Meaning |
|---|---|
| Green dot, **robot: connected** | The camera board and the Inventor are talking. "ahead" shows the distance sensor's nearest reading |
| Red dot, **robot: no reply** | The camera board hasn't heard from the Inventor for over a second. Look at the light bar: dark or repeating start-up means the Inventor stopped or restarted; still animating means a serial wire (D6 / D7 / GND) may be loose |
| **camera board: no reply** | The page can't reach the camera board: it's off, its battery is flat, or it's lost Wi-Fi |
| **OBSTACLE** | Obstacle stop is active |
| **Wi-Fi: -45 dBm** | Camera board signal strength. Better than -65 is good; -80 or worse and the video struggles (check the antenna) |

## The camera board's LEDs

| LED | Meaning |
|---|---|
| Orange, steady | Running, and the Inventor is replying |
| Orange, slow blink | Running, but the Inventor isn't replying |
| Orange, fast blink | A Wi-Fi (OTA) upload is coming in |
| Orange off | Not running yet (it takes about 5-10 s to start and join Wi-Fi), or no power |
| Red | **Charging** light, only when USB is plugged in. No red on battery power is normal |

## Messages from the Inventor (Thonny)

`robot.py` prints what it's doing. To see it:

1. Put the robot on a box so the tracks are off the table.
2. Plug a USB cable into the **Inventor** (the Pico W's micro-USB socket), not the camera board.
3. Open Thonny. Bottom right, pick the board (**MicroPython (Raspberry Pi Pico)**). Press **Stop**.
4. **File > Open > Raspberry Pi Pico**, open `robot.py`, and press **Run**. Messages appear in the
   shell at the bottom. You can drive from the web page or joystick while it runs.

What the messages mean:

| Message | Meaning |
|---|---|
| `smars_explorer robot.py version 1.2 (...)` | Which version is running (check it matches the repo after an update) |
| `Distance sensor ready - obstacle stop is ON` | Sensor working |
| `Distance sensor not available (...) - obstacle stop is OFF` | Sensor not found: check its wires on the I2C pads, and that `vl53l5cx_firmware.bin` is on the board |
| `Ready: drive from the web page or the joystick` | Waiting for a controller |
| `Looking for the joystick ...` / `Joystick connected` | Bluetooth search / micro:bit connected |
| `Driving from the web page` / `Driving from the joystick` | Which controller has control |
| `BLOCKED - obstacle at 14 cm` | Obstacle stop, with the distance |
| `Commands stopped - motors off` | The controller went quiet |
| `distance sensor read failed: ...` | One bad reading, skipped. Often a loose sensor wire |
| A red `Traceback` ending in an error | The program stopped. Copy the last few lines: they say which line and why |

Things to know:

- **Running from Thonny is temporary.** It stops when you press Stop or unplug. To change what the
  robot runs on its own, save the file to the board: **File > Save as > Raspberry Pi Pico**, same name.
- **Check which version is on the board** by looking at the version line, or open `robot.py` from the
  Pico and search (Ctrl+F) for a recent change.
- **"USB device not recognized"** usually means the cable went into the camera board instead of the
  Inventor, or the board was restarting over and over.

## Messages from the camera board (Arduino Serial Monitor)

The camera board only prints over USB, not over Wi-Fi.

1. Plug USB into the **XIAO** (through the USB-C slot in the side of the camera mount).
2. In the Arduino IDE, **Tools > Port**: pick the **COM** port (not the "smars at ..." network port).
3. Open **Tools > Serial Monitor**, 115200 baud.

| Message | Meaning |
|---|---|
| `Connected. Open http://smars.local or http://192.168.x.x` | Joined Wi-Fi; that's the page address |
| `Could not join "..."` and a list of networks | Wrong Wi-Fi name/password in `secrets.h`, or no antenna ("none - is the antenna plugged in?"). It then makes its own **SMARS** network |
| `No PSRAM ...` | In the IDE set **Tools > PSRAM: OPI PSRAM** and upload again |
| `Camera failed to start ...` | Check the camera ribbon cable |
| `Page connected` / `D x y` / `Page gone - sent stop` | The web page is driving / stopped |
| `Robot connected` / `Robot not replying` | Serial link to the Inventor up / down |
| `cam_hal: FB-OVF` | Harmless: a camera frame was dropped because Wi-Fi was busy |
| "No monitor available for the port protocol network" | The network port is selected; the Serial Monitor needs the COM port |

## Common problems

| Problem | Likely cause and fix |
|---|---|
| Web page stays white with a spinning icon | Very weak Wi-Fi: the antenna isn't connected or is badly placed. Check the Wi-Fi number with `http://<address>/cmd` |
| Obstacle stops with nothing ahead | The sensor sees the floor. Use fewer rows: `SENSOR_ROWS` near the top of `robot.py` (fewer rows = fewer false stops, but low objects may be missed) |
| Slow mode barely moves | Raise `MIN_POWER` near the top of `robot.py` a little (0.22 now) |
| Robot stops and the page says "no reply" as soon as it drives | Check the light bar. Repeating start-up: charge the battery. Dark: see the Thonny error. Versions before 1.1 crashed on serial noise, so update `robot.py` |
| Picture sideways or upside down | `VIDEO_ROTATION` (0 / 90 / 180 / 270) at the top of the camera sketch |
| Wi-Fi upload asks for a password and refuses it | The password is the `OTA_PASSWORD` in `secrets.h` at the last **USB** upload. Restart the Arduino IDE to make it ask again, or upload once over USB |
| Joystick won't connect | Switch the micro:bit on any time: the robot keeps looking. Check `Looking for the joystick` / `Joystick connected` in Thonny |

More setup details: [SETUP.md](SETUP.md) (Inventor), [firmware/README.md](../firmware/README.md)
(camera board), [controller/README.md](../controller/README.md) (joystick).
