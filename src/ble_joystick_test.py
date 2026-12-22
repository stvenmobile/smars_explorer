"""
smars_explorer - Bluetooth connectivity test: micro:bit Joystick:bit V2 -> Inventor 2040 W.

No motors are driven. The robot:
  * scans for a micro:bit and connects to its Bluetooth UART service
  * prints the joystick data and the update rate
  * shows the stick on the Inventor's LEDs (direction = colour, push = brightness)
  * button C -> vibrates the controller, D -> beep, E -> shows "OK" on the micro:bit
  * turns the LEDs red and prints LOST if no data arrives for 300 ms (the future motor failsafe)

Run it from Thonny (open the file, press Run). Ctrl+C to stop.
Uses aioble, which is built into Pimoroni's Inventor firmware.
"""
import asyncio
import math
import time

import aioble
import bluetooth
from inventor import Inventor2040W, NUM_LEDS

UART_SERVICE = bluetooth.UUID("6E400001-B5A3-F393-E0A9-E50E24DCCA9E")
FLAG_WRITE_NR, FLAG_WRITE, FLAG_NOTIFY, FLAG_INDICATE = 0x04, 0x08, 0x10, 0x20
NAME_MATCH = "micro:bit"        # micro:bits advertise as "BBC micro:bit [xxxxx]"
TIMEOUT_MS = 300                # failsafe: no data for this long = stop
CENTRE, DEADZONE = 512, 40

board = Inventor2040W()


def leds_all(r, g, b):
    for i in range(NUM_LEDS):
        board.leds.set_rgb(i, r, g, b)


def show_stick(x, y):
    dx, dy = x - CENTRE, y - CENTRE
    mag = math.sqrt(dx * dx + dy * dy)
    if mag < DEADZONE:
        leds_all(0, 0, 10)                               # centred: dim blue
        return
    hue = (math.atan2(dy, dx) / (2 * math.pi)) % 1.0
    val = min(1.0, mag / 512) * 0.6
    for i in range(NUM_LEDS):
        board.leds.set_hsv(i, hue, 1.0, val)


async def find_microbit():
    print("Scanning for a micro:bit (5 s)...")
    async with aioble.scan(5000, interval_us=30000, window_us=30000, active=True) as scanner:
        async for result in scanner:
            name = result.name()
            if name and NAME_MATCH in name:
                print("Found", name, "rssi", result.rssi)
                return result.device
    return None


async def uart_characteristics(connection):
    """micro:bit swaps the usual Nordic UART roles, so pick by property, not UUID."""
    service = await connection.service(UART_SERVICE)
    if service is None:
        raise RuntimeError("UART service not found - is the bluetooth UART service started?")
    incoming = outgoing = None
    async for ch in service.characteristics():
        if ch.properties & (FLAG_NOTIFY | FLAG_INDICATE):
            incoming = ch
        elif ch.properties & (FLAG_WRITE | FLAG_WRITE_NR):
            outgoing = ch
    if incoming is None or outgoing is None:
        raise RuntimeError("UART characteristics not found")
    return incoming, outgoing


async def send(outgoing, text):
    try:
        await outgoing.write((text + "\n").encode())
    except Exception as e:
        print("send failed:", e)


async def run_session(device):
    print("Connecting...")
    connection = await device.connect(timeout_ms=10000)
    async with connection:
        incoming, outgoing = await uart_characteristics(connection)
        use_indicate = bool(incoming.properties & FLAG_INDICATE)
        await incoming.subscribe(notify=not use_indicate, indicate=use_indicate)
        print("Connected. Move the stick, press C/D/E. Ctrl+C to stop.")
        await send(outgoing, "SHi")

        buf = b""
        last_rx = time.ticks_ms()
        last_buttons = 0
        count, rate_t0 = 0, time.ticks_ms()
        lost = False
        while connection.is_connected():
            try:
                if use_indicate:
                    data = await incoming.indicated(timeout_ms=100)
                else:
                    data = await incoming.notified(timeout_ms=100)
            except asyncio.TimeoutError:
                data = None
            now = time.ticks_ms()
            if data:
                buf += data
                while b"\n" in buf:
                    line, buf = buf.split(b"\n", 1)
                    try:
                        x, y, buttons = (int(v) for v in line.decode().strip().split(","))
                    except ValueError:
                        continue
                    last_rx = now
                    count += 1
                    if lost:
                        print("...data back")
                        lost = False
                    show_stick(x, y)
                    pressed = buttons & ~last_buttons
                    if pressed & 1:
                        await send(outgoing, "V")
                    if pressed & 2:
                        await send(outgoing, "T880")
                    if pressed & 4:
                        await send(outgoing, "SOK")
                    last_buttons = buttons
                    if count % 10 == 0:
                        print("x={:4d} y={:4d} buttons={:06b}".format(x, y, buttons))
            if time.ticks_diff(now, last_rx) > TIMEOUT_MS and not lost:
                print("LOST - no data for %d ms (motors would stop here)" % TIMEOUT_MS)
                leds_all(40, 0, 0)
                lost = True
            if time.ticks_diff(now, rate_t0) >= 5000:
                print("rate: %.1f updates/s" % (count * 1000 / time.ticks_diff(now, rate_t0)))
                count, rate_t0 = 0, now
    print("Disconnected.")


async def main():
    leds_all(0, 0, 0)
    while True:
        try:
            device = await find_microbit()
            if device is None:
                print("No micro:bit found. Is it powered and running the joystick program?")
                leds_all(20, 10, 0)
                await asyncio.sleep(2)
                continue
            await run_session(device)
        except Exception as e:
            print("Error:", e)
        leds_all(40, 0, 0)
        await asyncio.sleep(1)


try:
    asyncio.run(main())
finally:
    leds_all(0, 0, 0)
