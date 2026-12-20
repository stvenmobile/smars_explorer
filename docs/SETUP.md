# Setup: MicroPython on the Inventor 2040 W

The Inventor 2040 W has a Raspberry Pi Pico W built in. It needs Pimoroni's
Inventor MicroPython firmware (not the stock micropython.org build), because
that includes the `inventor`, `motor`, `encoder` and `pimoroni` modules this
project uses.

## 1. Download the firmware

1. Go to <https://github.com/pimoroni/inventor/releases/latest>
2. Under **Assets**, download the build for the **Pico W** (Inventor 2040 W),
   not the **Pico 2 W** build (that's for the newer Inventor 2350 W).
3. There are two flavours:
   - the plain MicroPython build: firmware only, leaves your files alone
   - the `-with-filesystem` build: firmware plus Pimoroni's example
     programs. **This one erases any files already on the board**, so back
     them up first.

   For a first install, the `-with-filesystem` build is handy because the
   examples are good for testing motors and encoders.

## 2. Put the board into bootloader mode

The Inventor board itself only has **RESET** and **USER** buttons. The
**BOOTSEL** button is the small white button on the Pico W module, the
little board soldered onto the Inventor, next to its micro-USB socket.

### Option A: buttons

1. Connect the board's **micro-USB** port to your PC with a USB **data**
   cable. Many micro-USB cables are charge-only and will never show a drive.
2. Hold **BOOTSEL** on the Pico W.
3. While holding it, tap **RESET** on the Inventor.
4. Let go of BOOTSEL. A USB drive named **RPI-RP2** appears.

If RESET is awkward to reach, unplug USB instead, hold BOOTSEL, plug USB
back in, then let go.

### Option B: software (if MicroPython is already on the board)

Pimoroni boards usually ship with MicroPython installed. If the board shows
up as a serial (COM) port in Thonny, MicroPico or mpremote, open the REPL
and run:

```python
import machine
machine.bootloader()
```

or from a terminal: `mpremote bootloader`

The RPI-RP2 drive appears without touching any buttons.

### Flash

Drag the `.uf2` file onto the RPI-RP2 drive. The board copies it, reboots,
and the drive disappears. That's normal.

## 3. Install a tool to talk to the board

Pick one:

- **VS Code + MicroPico extension**: edit in VS Code, then run or upload
  files to the board from there.
- **Thonny** (<https://thonny.org>): simple all-in-one editor. Set the
  interpreter to *MicroPython (Raspberry Pi Pico)* via
  *Tools > Options > Interpreter*.
- **mpremote** (command line): `pip install mpremote`

## 4. Check it works

Open the REPL (the board's Python prompt) and run:

```python
from inventor import Inventor2040W
board = Inventor2040W()
board.leds.set_rgb(0, 0, 40, 0)   # first LED glows green
```

If the import fails, you've probably flashed the stock MicroPython build.
Flash the Pimoroni Inventor build again.

Quick motor check (wheels off the ground):

```python
from time import sleep
m = board.motors[0]
m.enable(); m.speed(0.5); sleep(1); m.stop()
```

## 5. Wi-Fi credentials

This project uses Pimoroni's `ezwifi` module (included in the Inventor
firmware), which reads your Wi-Fi details from `secrets.py`.

Copy `src/secrets_example.py` to `src/secrets.py` and fill in
`WIFI_SSID` and `WIFI_PASSWORD`. `secrets.py` is in `.gitignore`, so it
never gets committed. Use a **2.4 GHz** network; the Pico W has no 5 GHz radio.

Test it from the REPL:

```python
import ezwifi
ezwifi.connect(verbose=True)
```

## 6. Copy the project to the board

Everything in `src/` goes onto the board's root folder.

With mpremote, from the repo folder:

```
cd src
mpremote cp -r . :
mpremote reset
```

In VS Code/MicroPico or Thonny, upload the contents of `src/` to the board.
A file named `main.py` on the board runs automatically at power-up.
