# Setup: MicroPython on the Inventor 2040 W

The Inventor 2040 W has a Raspberry Pi Pico W built in. It needs Pimoroni's
MicroPython build (not the stock micropython.org firmware), because Pimoroni's
build includes the `inventor`, `motor`, `encoder` and `pimoroni` modules this
project uses.

## 1. Download the firmware

1. Go to the releases page: <https://github.com/pimoroni/pimoroni-pico/releases>
2. Open the release marked **Latest**.
3. Under **Assets**, download the **Pico W** build. It is named like
   `picow-vX.Y.Z-pimoroni-micropython.uf2`.

   Get the `picow` file, not the plain `pico` one (that one has no Wi-Fi)
   and not a board-specific build for another product.

## 2. Flash it

1. Unplug the battery and USB.
2. Hold down the **BOOT** button (on the Pico W) and plug the board into
   your PC with a USB data cable.
3. Let go of the button. A USB drive named **RPI-RP2** appears.
4. Drag the `.uf2` file onto that drive. The board copies it, reboots and the
   drive disappears. That's normal.

Flashing new firmware does not erase the files you've saved on the board.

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

If the import fails, you've probably flashed the stock MicroPython or the
plain `pico` build. Flash the `picow` Pimoroni build again.

Quick motor check (wheels off the ground):

```python
from time import sleep
m = board.motors[0]
m.enable(); m.speed(0.5); sleep(1); m.stop()
```

## 5. Wi-Fi credentials

Copy `src/secret_example.py` to `src/secret.py` and put your Wi-Fi name
and password in it. `secret.py` is in `.gitignore`, so it never gets
committed.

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
