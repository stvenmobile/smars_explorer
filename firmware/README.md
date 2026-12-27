# Camera board firmware (XIAO ESP32S3 Sense)

`camera_web/` is an Arduino sketch for the Seeed XIAO ESP32S3 Sense on the top deck. It serves a
web page on your Wi-Fi with the live camera picture and driving controls, and passes the controls to
the Inventor 2040 W over a serial link. The Inventor (`src/robot.py`) does the driving and the safety
checks (obstacle stop, 300 ms timeout); the camera board only relays.

## Arduino IDE setup (once)

1. **File > Preferences > Additional boards manager URLs**: add
   `https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json`
2. **Tools > Board > Boards Manager**: search for `esp32` and install **esp32 by Espressif Systems**.
3. **Tools > Board > esp32 > XIAO_ESP32S3**, then in the Tools menu:
   - **PSRAM: OPI PSRAM** (needed for the full-size picture)
   - **USB CDC On Boot: Enabled** (so the Serial Monitor works)
4. In the `camera_web` folder, copy `secrets_example.h` to `secrets.h` and fill in your Wi-Fi name
   and password. `secrets.h` is in `.gitignore`, so it stays out of the public repo. The board needs
   a 2.4 GHz network.

No extra libraries are needed. Everything comes with the esp32 board package.

## Test 1: the camera board on its own (USB, nothing else connected)

1. Open `camera_web/camera_web.ino`, plug the XIAO into USB, pick its port and press **Upload**.
2. Open the **Serial Monitor** at 115200. After a few seconds it prints
   `Connected. Open http://smars.local or http://192.168.x.x`.
3. Open that address on your phone or computer. You should see the camera picture. If
   `smars.local` doesn't work on your device, use the number address.
4. Drag the green knob. The Serial Monitor shows `Page connected` and `D x y` lines as you move
   it. Try the mode buttons (`M 1/2/3`) and the horn (`H 1` / `H 0`).
5. Close the page. Within half a second the monitor shows `Page gone - sent stop`.

The page's status line says **robot: no reply** for now, and the orange LED blinks slowly.
That's expected until the Inventor is connected.

If the home Wi-Fi isn't found within 20 seconds, the board makes its own network called **SMARS**
(password in `secrets.h`). Join it and open `http://192.168.4.1`.

## Test 2: with the Inventor

Wiring (3.3 V on both sides, no level shifter needed):

| XIAO | Inventor GPIO header |
|---|---|
| D6 (TX) | GP1 (RX) |
| D7 (RX) | GP0 (TX) |
| GND | GND |

1. Put the robot on a box so the tracks are off the table.
2. Turn the Inventor on (running `robot.py` via `main.py`). Its light bar is blue while it waits.
3. Power the XIAO (USB for now, or the NP-BX1 through its switch) and open the page.
4. The status line turns green (**robot: connected**), shows the distance ahead, and the orange LED
   goes steady. Gently move the knob and check that the tracks turn the right way.
5. Close the page. The robot's light bar should go solid red (commands stopped).

## Uploading over Wi-Fi (OTA)

After the first upload over USB, you can upload new versions over Wi-Fi with the board on the robot:

1. Add a line `#define OTA_PASSWORD "your-choice"` to `secrets.h` (it's in `secrets_example.h`) before
   that first USB upload.
2. Close the robot's web page (the video stream slows the upload down).
3. In the IDE, **Tools > Port**: pick the network port **smars at 192.168.x.x**. It can take a
   minute to appear after the board starts.
4. Press **Upload** and type the OTA password when asked. The robot is sent a stop first, the orange
   LED blinks fast during the upload, and the board restarts with the new code.

If the network port doesn't appear, Windows Firewall may be blocking the IDE: allow it when Windows
asks. If a Wi-Fi upload ever leaves the board stuck, USB still works: the USB-C slot in the camera
mount's side wall lets you plug in without taking anything apart.

## Settings

At the top of `camera_web.ino`:

- `FRAME_SIZE`: `FRAMESIZE_VGA` (640x480). Try `FRAMESIZE_QVGA` for a smoother, lower-delay picture.
- `JPEG_QUALITY`: 10 is better, 30 is smaller and faster.
- `FLIP_VERTICAL`, `MIRROR`: set these if the picture is upside down or back to front.
- `VIDEO_ROTATION`: 0, 90, 180 or 270. Turns the picture on the web page. The default is 270 because the
  camera sits on its side in the camera mount.
- `HOSTNAME`: the `.local` name.

Only one video viewer at a time. A second page will show the controls but no picture.
