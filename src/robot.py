"""
smars_explorer - main robot program (version: see VERSION below; printed at start-up). Two ways to drive, both live at the same time:

  * the web page on the camera board (XIAO ESP32S3 Sense): live video + controls over Wi-Fi,
    passed to the Inventor over a serial link
  * the micro:bit Joystick:bit V2 over Bluetooth (controller/joystick_ble.js), straight to the Inventor

Whichever one is being moved drives the robot. If both are moved at once, the joystick wins (you're
holding it, so it can always take over). Either can change the mode or sound the horn. The robot works
with just one of them: no camera fitted, or the micro:bit switched off, is fine.

Serial link to the camera board (3.3 V, 115200 baud) on the Inventor's GPIO header:
  Inventor GP0 (UART0 TX)  ->  XIAO D7 (RX)
  Inventor GP1 (UART0 RX)  <-  XIAO D6 (TX)
  Inventor GND             --  XIAO GND        (the boards have separate batteries, so join the grounds)

Messages, one per line:
  XIAO -> robot
    D <x> <y>    drive: x = turn (-100 left .. 100 right), y = speed (-100 back .. 100 forward).
                 Sent continuously (about 20 a second) while the page is open.
    M <1|2|3>    slow / normal / fast mode
    H <0|1>      horn off / on (tone on the Inventor's AUDIO output)
  robot -> XIAO, about 5 a second
    S <nearest_cm> <blocked 0|1> <mode>    for the web page: distance ahead, obstacle stop, mode

Joystick:bit buttons: C / D / E = slow / normal / fast (the micro:bit shows 1 / 2 / 3), F = horn.

Safety (the same for both):
  * obstacle stop with the VL53L5CX: forward stops when something is closer than the stopping distance
    (longer at higher speed); turning and reversing still work. The joystick buzzes when it happens.
  * motors stop if a source's messages stop for 300 ms (page closed, Wi-Fi drop, joystick off)
  * speed changes are smoothed; MAX_SPEED caps the top speed in every mode

Light bar: start-up sweep; blue = waiting for a controller, mode colour when something is connected,
outer white = forward, blue sweep = turning, red flash = reversing / just stopped,
fast red flash = obstacle stop, solid red = commands stopped.
"""
import asyncio
import math
import time

VERSION = "1.3 (2026-12-27)"   # bump this whenever robot.py changes

from machine import UART, Pin
import pimoroni_i2c
from inventor import Inventor, MOTOR_A, MOTOR_B
from lightbar import LightBar

# ---- settings -------------------------------------------------------------------------
LEFT, RIGHT = MOTOR_A, MOTOR_B        # from motor_test.py
LEFT_DIR, RIGHT_DIR = 1, -1
MODES = {1: 0.5, 2: 0.75, 3: 1.0}     # top speed in slow / normal / fast mode
MAX_SPEED = 1.0                       # overall cap (0..1), applied on top of the mode
START_MODE = 2
TURN_GAIN = 0.6                       # how hard full left/right turns, relative to forward speed
MIN_POWER = 0.22                      # power where the tracks just start to move
RAMP_PER_S = 3.0                      # max change in power per second
DEADZONE = 5                          # web page: ignore commands smaller than this (of 100)
HORN_HZ, HORN_VOLUME = 880, 1.0
TIMEOUT_MS = 300                      # a source counts as gone if its messages stop for this long
OBSTACLE_STOP = True
STOP_MM_BASE, STOP_MM_PER_POWER = 100, 150
SENSOR_ROWS = range(0, 3)             # top 3 rows only: lower rows see the (shiny) floor, row 3 when the robot rocks
SENSOR_COLS = range(1, 7)
BRAKE_MS = 1000
# camera board (web page)
USE_CAMERA_BOARD = True
UART_ID, UART_TX, UART_RX, BAUD = 0, 0, 1, 115200
STATUS_EVERY_MS = 200
# micro:bit joystick (Bluetooth)
USE_JOYSTICK = True
JOY_NAME = "micro:bit"
JOY_INVERT_X, JOY_INVERT_Y = False, False
JOY_CENTRE, JOY_DEADZONE = 512, 50    # stick centre and dead zone (0..1023 scale)
JOY_SCAN_MS = 3000                    # look for the joystick this long...
JOY_RESCAN_MS = 3000                  # ...then wait this long before looking again
JOY_RECONNECT_MS = 2000               # no data for this long: drop the link and look again
# ---------------------------------------------------------------------------------------

MODE_COLOURS = {1: (0, 30, 0), 2: (25, 25, 25), 3: (25, 0, 30)}
BAR_COLOURS = {1: (0, 160, 0), 2: (120, 120, 120), 3: (150, 0, 180)}
BTN_C, BTN_D, BTN_E, BTN_F = 1, 2, 4, 8

board = Inventor(init_servos=False, init_i2c=False)   # servo header 1 drives the light bar
bar = LightBar()
uart = UART(UART_ID, baudrate=BAUD, tx=Pin(UART_TX), rx=Pin(UART_RX), timeout=0) if USE_CAMERA_BOARD else None


def leds(rgb):
    for i in range(12):
        board.leds.set_rgb(i, *rgb)


_horn_on = [False]


def horn(on):
    if on == _horn_on[0]:
        return
    _horn_on[0] = on
    if on:
        board.volume(HORN_VOLUME)
        board.play_tone(HORN_HZ)
    else:
        board.stop_playing()


class Source:
    """Latest command from one controller."""

    def __init__(self, name):
        self.name = name
        self.x = self.y = 0
        self.t = None              # time of the last message (None = never)
        self.horn = False

    def fresh(self, now):
        return self.t is not None and time.ticks_diff(now, self.t) < TIMEOUT_MS

    def moving(self, now, deadzone):
        return self.fresh(now) and (abs(self.x) > deadzone or abs(self.y) > deadzone)


web = Source("web page")
joy = Source("joystick")
joy_link = {"sender": None}        # set while the joystick is connected


def choose(now):
    """Which source drives now: (source or None, x, y, deadzone). The joystick wins if both move."""
    if joy.moving(now, 0):
        return joy, joy.x, joy.y, 0          # joystick values already have its dead zone removed
    if web.moving(now, DEADZONE):
        return web, web.x, web.y, DEADZONE
    return None, 0, 0, 0


class Obstacles:
    """VL53L5CX distance grid: nearest thing ahead, ignoring the floor rows. Keeps going without it."""

    def __init__(self):
        self.sensor = None
        self.nearest_mm = 9999
        self.updated = 0
        if not OBSTACLE_STOP:
            return
        try:
            import breakout_vl53l5cx
            i2c = pimoroni_i2c.PimoroniI2C(sda=4, scl=5, baudrate=1_000_000)
            print("Starting the distance sensor...")
            self.sensor = breakout_vl53l5cx.VL53L5CX(i2c)
            self.sensor.set_resolution(breakout_vl53l5cx.RESOLUTION_8X8)
            self.sensor.set_ranging_frequency_hz(15)
            self.sensor.start_ranging()
            print("Distance sensor ready - obstacle stop is ON")
        except Exception as e:
            self.sensor = None
            print("Distance sensor not available (%s) - obstacle stop is OFF" % e)

    def poll(self):
        if self.sensor is None:
            return
        try:
            if not self.sensor.data_ready():
                return
            d = self.sensor.get_data().distance
        except Exception as e:                # e.g. a loose wire: skip this reading (obstacle stop pauses)
            print("distance sensor read failed:", e)
            return
        near = 9999
        for r in SENSOR_ROWS:
            for c in SENSOR_COLS:
                v = d[r * 8 + c]
                if 0 < v < near:
                    near = v
        self.nearest_mm = near
        self.updated = time.ticks_ms()

    def fresh(self):
        return self.sensor is not None and time.ticks_diff(time.ticks_ms(), self.updated) < 500


class Drive:
    """Turns driving commands into smoothed left/right motor powers."""

    def __init__(self):
        self.target = [0.0, 0.0]
        self.power = [0.0, 0.0]
        self.last = time.ticks_ms()
        self.mode = START_MODE
        self.blocked = False

    def command(self, x, y, deadzone=DEADZONE):
        """x = turn, y = speed, both -100..100."""
        fx, fy = x / 100, y / 100
        dz = deadzone / 100
        if dz > 0:
            fx = 0.0 if abs(fx) < dz else (fx - math.copysign(dz, fx)) / (1 - dz)
            fy = 0.0 if abs(fy) < dz else (fy - math.copysign(dz, fy)) / (1 - dz)
        fx, fy = max(-1.0, min(1.0, fx)), max(-1.0, min(1.0, fy))
        turn = fx * TURN_GAIN
        left, right = fy + turn, fy - turn
        biggest = max(1.0, abs(left), abs(right))
        top = max(MODES[self.mode] * MAX_SPEED, MIN_POWER)
        self.target = [self._shape(left / biggest, top), self._shape(right / biggest, top)]

    @staticmethod
    def _shape(v, top):
        """Stick 0..1 -> power MIN_POWER..top, so even a gentle push in slow mode moves the tracks."""
        if v == 0:
            return 0.0
        return math.copysign(MIN_POWER + (top - MIN_POWER) * abs(v), v)

    def stop_now(self):
        self.target = [0.0, 0.0]
        self.power = [0.0, 0.0]
        self._apply()

    def forward_power(self):
        return max(0.0, (self.power[0] + self.power[1]) / 2)

    def update(self):
        now = time.ticks_ms()
        dt = time.ticks_diff(now, self.last) / 1000
        self.last = now
        step = RAMP_PER_S * dt
        target = list(self.target)
        if self.blocked:
            fwd, turn = (target[0] + target[1]) / 2, (target[0] - target[1]) / 2
            if fwd > 0:
                target = [turn, -turn]
                for i in (0, 1):                       # stop now, no ramp
                    if self.power[i] > target[i] and (self.power[0] + self.power[1]) > 0:
                        self.power[i] = target[i]
        for i in (0, 1):
            d = target[i] - self.power[i]
            self.power[i] = target[i] if abs(d) <= step else self.power[i] + math.copysign(step, d)
        self._apply()

    def _apply(self):
        board.motors[LEFT].speed(self.power[0] * LEFT_DIR)
        board.motors[RIGHT].speed(self.power[1] * RIGHT_DIR)


drive = Drive()


def set_mode(m, buzz=False):
    if m == drive.mode:
        return
    drive.mode = m
    print("mode", m)
    leds(MODE_COLOURS[m])
    s = joy_link["sender"]
    if s:
        s.send("S%d" % m)                    # keep the micro:bit's display in step
        if buzz:
            s.send("V")


_last_moving = [0]


def drive_state(now):
    l, r = drive.power
    fwd, turn = (l + r) / 2, (l - r) / 2
    moving = abs(l) > 0.05 or abs(r) > 0.05
    if drive.blocked:
        return "blocked"
    if fwd < -0.05:
        state = "reverse"
    elif abs(turn) > 0.12:
        state = "right" if turn > 0 else "left"
    elif fwd > 0.05:
        state = "forward"
    else:
        state = None
    if moving:
        _last_moving[0] = now
        return state or "idle"
    if _last_moving[0] and time.ticks_diff(now, _last_moving[0]) < BRAKE_MS:
        return "brake"
    return "idle"


# ------------------------------------------------------------------ camera board (serial)
_uart_buf = [b""]


def clean_text(raw):
    """Bytes -> text, keeping only printable ASCII (MicroPython's decode can't skip bad bytes)."""
    return bytes(b for b in raw if 32 <= b < 127).decode()


def read_camera_board(now):
    n = uart.any()
    if not n:
        return
    buf = _uart_buf[0] + uart.read(n)
    if len(buf) > 256:
        buf = buf[-64:]
    while b"\n" in buf:
        line, buf = buf.split(b"\n", 1)
        parts = clean_text(line).split()      # electrical noise can put stray bytes on the line
        if not parts:
            continue
        try:
            if parts[0] == "D" and len(parts) == 3:
                web.x = max(-100, min(100, int(parts[1])))
                web.y = max(-100, min(100, int(parts[2])))
                web.t = now
            elif parts[0] == "M" and parts[1] in ("1", "2", "3"):
                set_mode(int(parts[1]))
            elif parts[0] == "H":
                web.horn = parts[1] == "1"
        except (ValueError, IndexError):
            pass
    _uart_buf[0] = buf


# ------------------------------------------------------------------ micro:bit joystick (Bluetooth)
def joy_axis(v, invert):
    f = (v - JOY_CENTRE) / 512
    if invert:
        f = -f
    dz = JOY_DEADZONE / 512
    if abs(f) < dz:
        return 0
    f = (f - math.copysign(dz, f)) / (1 - dz)
    return int(max(-1.0, min(1.0, f)) * 100)


class Sender:
    """Sends messages to the micro:bit in the background, so a slow write never holds up driving."""

    def __init__(self, outgoing):
        self.outgoing = outgoing
        self.queue = []
        self.task = asyncio.create_task(self._run())

    def send(self, text):
        if len(self.queue) < 8:
            self.queue.append(text)

    async def _run(self):
        while True:
            if self.queue:
                text = self.queue.pop(0)
                try:
                    await self.outgoing.write((text + "\n").encode(), timeout_ms=300)
                except Exception as e:
                    print("joystick send failed:", text, e)
            await asyncio.sleep_ms(20)

    def stop(self):
        self.task.cancel()


async def joystick_task():
    import aioble
    import bluetooth
    uart_service = bluetooth.UUID("6E400001-B5A3-F393-E0A9-E50E24DCCA9E")
    FLAG_WRITE_NR, FLAG_WRITE, FLAG_NOTIFY, FLAG_INDICATE = 0x04, 0x08, 0x10, 0x20

    async def find():
        async with aioble.scan(JOY_SCAN_MS, interval_us=30000, window_us=30000, active=True) as scanner:
            async for result in scanner:
                name = result.name()
                if name and JOY_NAME in name:
                    print("Found the joystick", name, "rssi", result.rssi)
                    return result.device
        return None

    async def session(device):
        connection = await device.connect(timeout_ms=10000)
        async with connection:
            service = await connection.service(uart_service)
            if service is None:
                raise RuntimeError("UART service not found - is the controller program running?")
            incoming = outgoing = None
            async for ch in service.characteristics():     # micro:bit swaps the usual roles: pick by property
                if ch.properties & (FLAG_NOTIFY | FLAG_INDICATE):
                    incoming = ch
                elif ch.properties & (FLAG_WRITE | FLAG_WRITE_NR):
                    outgoing = ch
            if incoming is None or outgoing is None:
                raise RuntimeError("UART characteristics not found")
            use_indicate = bool(incoming.properties & FLAG_INDICATE)
            await incoming.subscribe(notify=not use_indicate, indicate=use_indicate)
            sender = Sender(outgoing)
            joy_link["sender"] = sender
            sender.send("S%d" % drive.mode)
            print("Joystick connected")
            buf = b""
            last_rx = time.ticks_ms()
            last_buttons = 0
            try:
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
                                x, y, buttons = (int(v) for v in clean_text(line).split(","))
                            except ValueError:
                                continue
                            last_rx = now
                            joy.x = joy_axis(x, JOY_INVERT_X)
                            joy.y = joy_axis(y, JOY_INVERT_Y)
                            joy.t = now
                            pressed = buttons & ~last_buttons
                            released = last_buttons & ~buttons
                            last_buttons = buttons
                            for bit, mode in ((BTN_C, 1), (BTN_D, 2), (BTN_E, 3)):
                                if pressed & bit:
                                    set_mode(mode, buzz=True)
                            if pressed & BTN_F:
                                joy.horn = True
                            elif released & BTN_F:
                                joy.horn = False
                    if time.ticks_diff(now, last_rx) > JOY_RECONNECT_MS:
                        print("Joystick quiet - reconnecting")
                        break
            finally:
                joy_link["sender"] = None
                sender.stop()
                joy.horn = False
            try:
                await connection.disconnect()
            except Exception:
                pass
        print("Joystick disconnected")

    print("Looking for the joystick (switch on the micro:bit any time)")
    while True:
        try:
            device = await find()
            if device is None:
                await asyncio.sleep_ms(JOY_RESCAN_MS)
                continue
            await session(device)
        except Exception as e:
            print("Joystick error:", e)
        joy.t = None
        joy.horn = False
        await asyncio.sleep(1)


# ------------------------------------------------------------------ main loop
async def control_loop(obstacles):
    last_status = time.ticks_ms()
    block_mm = STOP_MM_BASE
    alive_before = False
    ever = False
    driver = None
    print("Ready: drive from the web page or the joystick")
    leds((0, 0, 30))
    while True:
        now = time.ticks_ms()
        if uart:
            read_camera_board(now)

        # --- which controller drives
        if not web.fresh(now):
            web.horn = False
        if not joy.fresh(now):
            joy.horn = False
        alive = web.fresh(now) or joy.fresh(now)
        src, x, y, dz = choose(now)
        if src is not driver and src is not None:
            print("Driving from the", src.name)
        driver = src
        if alive:
            drive.command(x, y, dz)
        horn(web.horn or joy.horn)

        if alive and not alive_before:
            ever = True
            leds(MODE_COLOURS[drive.mode])
        elif not alive and alive_before:
            print("Commands stopped - motors off")
            leds((40, 0, 0))
        alive_before = alive

        # --- obstacle stop
        obstacles.poll()
        if obstacles.fresh() and alive:
            was = drive.blocked
            wants_forward = (drive.target[0] + drive.target[1]) > 0
            if was:
                drive.blocked = wants_forward and obstacles.nearest_mm < block_mm + 50
            else:
                block_mm = STOP_MM_BASE + STOP_MM_PER_POWER * drive.forward_power()
                drive.blocked = wants_forward and obstacles.nearest_mm < block_mm
            if drive.blocked and not was:
                print("BLOCKED - obstacle at %d cm" % (obstacles.nearest_mm // 10))
                s = joy_link["sender"]
                if s:
                    s.send("V")
        else:
            drive.blocked = False

        # --- motors and lights
        if alive:
            drive.update()
            bar.show(drive_state(now), now, BAR_COLOURS[drive.mode])
        else:
            if drive.power != [0.0, 0.0]:
                drive.stop_now()
            bar.fill((200, 0, 0) if ever else (0, 0, 120))   # red = commands stopped, blue = waiting

        # --- status back to the camera board for the web page
        if uart and time.ticks_diff(now, last_status) >= STATUS_EVERY_MS:
            last_status = now
            near_cm = obstacles.nearest_mm // 10 if obstacles.fresh() else -1
            uart.write("S %d %d %d\n" % (near_cm, 1 if drive.blocked else 0, drive.mode))

        await asyncio.sleep_ms(10)


async def main():
    print("smars_explorer robot.py version", VERSION)
    bar.startup()
    obstacles = Obstacles()
    for m in board.motors:
        m.enable()
    drive.stop_now()
    if USE_JOYSTICK:
        asyncio.create_task(joystick_task())
    await control_loop(obstacles)


try:
    asyncio.run(main())
finally:
    horn(False)
    for m in board.motors:
        m.disable()
    leds((0, 0, 0))
    bar.off()
