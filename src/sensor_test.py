"""
sensor_test.py - check the VL53L5CX 8x8 distance sensor behind the front panel.

Wiring: sensor 3V-6V / SDA / SCL / GND -> Inventor I2C/BG pads 3V3 / SDA / SCL / GND (GP4 / GP5).

Needs ST's sensor firmware on the board: copy vl53l5cx_firmware.bin to the ROOT of the Inventor's
filesystem (Thonny: right-click > Upload to /). Pimoroni leave it out of their MicroPython build
because of its size. A copy is kept in hardware/vitamins (not in the public repo: it's ST's file).

What it does:
  1. scans the I2C bus and reports whether the sensor (address 0x29) answers
  2. loads the sensor's firmware (takes a few seconds; the sensor needs this at every power-up)
  3. prints an 8x8 grid of distances in centimetres, about twice a second, as the robot sees it:
     top row = up, left column = robot's left. '--' = nothing detected in that zone.

Tests:
  * hold a hand about 10 cm in front of the robot: the middle of the grid should drop to ~10
  * move it to the robot's LEFT: the low numbers should move to the left columns
    (if they move right, set MIRROR = True; if up/down is reversed, change UPSIDE_DOWN)
  * the bottom rows usually show the floor a little way ahead

Run from Thonny; Ctrl+C (or Stop) to end.
"""
import time
import pimoroni_i2c
import breakout_vl53l5cx

SDA, SCL = 4, 5
UPSIDE_DOWN = False     # the sensor IS upside down, but its lens also inverts the image, so the two cancel
                        # (box test 2026-12-25: with True, both left/right and up/down came out reversed)
MIRROR = False          # flip left/right if the test shows it reversed
PRINT_EVERY_MS = 500

i2c = pimoroni_i2c.PimoroniI2C(sda=SDA, scl=SCL, baudrate=1_000_000)

print("Display orientation: UPSIDE_DOWN=%s, MIRROR=%s" % (UPSIDE_DOWN, MIRROR))
print("Scanning I2C...")
try:
    found = i2c.scan()
    print("  devices:", [hex(a) for a in found])
    if 0x29 not in found:
        print("  VL53L5CX (0x29) NOT found - check the 4 wires (3V3, SDA, SCL, GND) and solder joints.")
except Exception as e:
    print("  scan not available:", e)

import os
try:
    os.stat("vl53l5cx_firmware.bin")
except OSError:
    raise SystemExit("vl53l5cx_firmware.bin is missing from the board's root folder - upload it with Thonny first.")

print("Loading sensor firmware (a few seconds)...")
t0 = time.ticks_ms()
sensor = breakout_vl53l5cx.VL53L5CX(i2c)
print("  ready in %d ms" % time.ticks_diff(time.ticks_ms(), t0))

sensor.set_resolution(breakout_vl53l5cx.RESOLUTION_8X8)
sensor.set_ranging_frequency_hz(10)
sensor.start_ranging()


def show(distances):
    rows = [list(distances[r * 8:(r + 1) * 8]) for r in range(8)]
    if UPSIDE_DOWN:                       # rotate 180 degrees
        rows = [row[::-1] for row in rows[::-1]]
    if MIRROR:
        rows = [row[::-1] for row in rows]
    print("\n   robot's left  ...  robot's right")
    for row in rows:
        print("  " + " ".join(" --" if d <= 0 or d > 4000 else "%3d" % (d // 10) for d in row))
    valid = [d for d in distances if 0 < d <= 4000]
    if valid:
        print("  nearest %d cm, average %d cm" % (min(valid) // 10, sum(valid) // len(valid) // 10))


last = time.ticks_ms()
try:
    while True:
        if sensor.data_ready():
            data = sensor.get_data()
            now = time.ticks_ms()
            if time.ticks_diff(now, last) >= PRINT_EVERY_MS:
                last = now
                show(data.distance)
        time.sleep_ms(10)
finally:
    try:
        sensor.stop_ranging()
    except Exception:
        pass
