"""
smars_explorer - drive the robot with the micro:bit Joystick:bit V2 over Bluetooth.

The controller runs controller/joystick_ble.js (see controller/README.md). The robot connects to it,
reads the stick about 20 times a second and drives the tracks:
  stick forward/back  = drive forward/back
  stick left/right    = turn (full left/right with no forward = spin in place)

Buttons:
  C = slow mode   D = normal mode   E = fast mode   (the micro:bit shows 1 / 2 / 3 and buzzes)
  F = horn: plays a tone on the Inventor's audio output while held (needs a speaker on the robot's
      AUDIO connector; does nothing harmful without one)

Safety:
  * obstacle stop: while driving forward, if the VL53L5CX sees something ahead closer than the stopping
    distance (longer at higher speed), the robot stops, the light bar flashes red and the controller
    buzzes. Turning on the spot and reversing still work, so you can back away.
  * motors stop if no data arrives for 300 ms, or the controller disconnects (LEDs turn red)
  * motors only run while the controller is connected
  * speed changes are smoothed, so a full stick flick doesn't jerk the robot

LEDs (onboard and the front light bar): blue = searching, amber = no controller found,
green/white/purple = connected in slow/normal/fast, red = link lost.
Light bar while driving: outer two white = forward, blue sweep toward the turn side = turning,
flashing red = reversing or just stopped, fast red flash = obstacle stop.
At power-up the light bar plays a red sweep and a rainbow (a quick check of its wiring).

FIRST RUN: robot on a box. Push the stick forward: both tracks should run forward. If the robot would
drive backward, set INVERT_Y = True; if left and right are swapped, set INVERT_X = True.

To drive on the floor without the USB cable: in Thonny, File > Save as > Raspberry Pi Pico, name it
main.py. It then starts by itself on battery power. Press Stop in Thonny (with USB connected) to halt it.
"""
import asyncio
import math
import time

import aioble
import bluetooth
from inventor import Inventor, MOTOR_A, MOTOR_B
from lightbar import LightBar
import pimoroni_i2c

# ---- settings -------------------------------------------------------------------------
LEFT, RIGHT = MOTOR_A, MOTOR_B        # from motor_test.py
LEFT_DIR, RIGHT_DIR = 1, -1
INVERT_X, INVERT_Y = False, False     # flip if the stick works backwards (see FIRST RUN above)
MODES = {1: 0.4, 2: 0.7, 3: 1.0}      # top speed in slow / normal / fast mode
START_MODE = 2
TURN_GAIN = 0.6                       # how hard full left/right turns, relative to forward speed
MIN_POWER = 0.22                      # power where the tracks just start to move; small stick
                                      # movements start here so the robot doesn't sit and hum
RAMP_PER_S = 3.0                      # max change in power per second (0 -> full in ~1/3 s)
CENTRE, DEADZONE = 512, 50            # stick centre and dead zone (0..1023 scale)
HORN_HZ, HORN_VOLUME = 880, 1.0       # horn pitch and volume (0..1); small speakers are louder at higher pitch
TIMEOUT_MS = 300                      # failsafe: motors stop after this long with no data
RECONNECT_MS = 2000                   # no data for this long: drop the link and reconnect
NAME_MATCH = "micro:bit"
OBSTACLE_STOP = True                  # stop for obstacles ahead (VL53L5CX)
STOP_MM_BASE, STOP_MM_PER_POWER = 100, 150   # stopping distance = base + this x forward power
                                      # (about 20 cm at normal-mode full speed, 25 cm in fast mode)
SENSOR_ROWS = range(0, 6)             # grid rows to check (0 = top); rows 6-7 see the floor
SENSOR_COLS = range(1, 7)             # columns to check: about the robot's width ahead
# ---------------------------------------------------------------------------------------

UART_SERVICE = bluetooth.UUID("6E400001-B5A3-F393-E0A9-E50E24DCCA9E")
FLAG_WRITE_NR, FLAG_WRITE, FLAG_NOTIFY, FLAG_INDICATE = 0x04, 0x08, 0x10, 0x20
BTN_C, BTN_D, BTN_E, BTN_F = 1, 2, 4, 8
MODE_COLOURS = {1: (0, 30, 0), 2: (25, 25, 25), 3: (25, 0, 30)}
BAR_COLOURS = {1: (0, 160, 0), 2: (120, 120, 120), 3: (150, 0, 180)}   # light bar idle colour per mode
BRAKE_MS = 1000                       # red flash for this long after the robot comes to a stop

board = Inventor(init_servos=False, init_i2c=False)   # servo header 1 drives the light bar;
bar = LightBar()                                     # I2C is set up below at a faster speed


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
        if self.sensor is None or not self.sensor.data_ready():
            return
        d = self.sensor.get_data().distance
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



def horn(on):
    if on:
        board.volume(HORN_VOLUME)
        board.play_tone(HORN_HZ)
    else:
        board.stop_playing()


def leds(rgb):
    """Status colour on the Inventor's LEDs and the front light bar."""
    for i in range(12):
        board.leds.set_rgb(i, *rgb)
    bar.fill(tuple(min(255, c * 6) for c in rgb))


class Drive:
    """Turns stick positions into smoothed left/right motor powers."""

    def __init__(self):
        self.target = [0.0, 0.0]
        self.power = [0.0, 0.0]
        self.last = time.ticks_ms()
        self.mode = START_MODE
        self.blocked = False

    def stick(self, x, y):
        fx = (x - CENTRE) / 512
        fy = (y - CENTRE) / 512
        if INVERT_X:
            fx = -fx
        if INVERT_Y:
            fy = -fy
        dz = DEADZONE / 512
        fx = 0.0 if abs(fx) < dz else (fx - math.copysign(dz, fx)) / (1 - dz)
        fy = 0.0 if abs(fy) < dz else (fy - math.copysign(dz, fy)) / (1 - dz)
        fx, fy = max(-1.0, min(1.0, fx)), max(-1.0, min(1.0, fy))
        turn = fx * TURN_GAIN
        left, right = fy + turn, fy - turn
        biggest = max(1.0, abs(left), abs(right))       # keep the mix inside -1..1
        top = MODES[self.mode]
        self.target = [self._shape(left / biggest) * top, self._shape(right / biggest) * top]

    @staticmethod
    def _shape(v):
        """Map 0..1 stick to MIN_POWER..1 so small movements still move the robot."""
        if v == 0:
            return 0.0
        return math.copysign(MIN_POWER + (1 - MIN_POWER) * abs(v), v)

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
            # remove any forward part of the command, keep turning and reversing
            fwd, turn = (target[0] + target[1]) / 2, (target[0] - target[1]) / 2
            if fwd > 0:
                target = [turn, -turn]
                for i in (0, 1):                       # stop now, no ramp
                    if self.power[i] > target[i] and (self.power[0] + self.power[1]) > 0:
                        self.power[i] = target[i]
        for i in (0, 1):
            d = target[i] - self.power[i]
            if abs(d) <= step:
                self.power[i] = target[i]
            else:
                self.power[i] += math.copysign(step, d)
        self._apply()

    def _apply(self):
        board.motors[LEFT].speed(self.power[0] * LEFT_DIR)
        board.motors[RIGHT].speed(self.power[1] * RIGHT_DIR)


_last_moving = [0]


def drive_state(drive, now):
    """Pick the light bar animation from what the motors are doing."""
    l, r = drive.power
    fwd, turn = (l + r) / 2, (l - r) / 2              # turn > 0: left track faster = turning right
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
    if time.ticks_diff(now, _last_moving[0]) < BRAKE_MS and _last_moving[0]:
        return "brake"
    return "idle"


async def find_microbit():
    print("Scanning for the controller (5 s)...")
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
        raise RuntimeError("UART service not found - is the controller program running?")
    incoming = outgoing = None
    async for ch in service.characteristics():
        if ch.properties & (FLAG_NOTIFY | FLAG_INDICATE):
            incoming = ch
        elif ch.properties & (FLAG_WRITE | FLAG_WRITE_NR):
            outgoing = ch
    if incoming is None or outgoing is None:
        raise RuntimeError("UART characteristics not found")
    return incoming, outgoing


class Sender:
    """Sends messages to the controller in the background, so a slow write never holds up driving."""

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
                    print("send failed:", text, e)
            await asyncio.sleep_ms(20)

    def stop(self):
        self.task.cancel()


async def run_session(device, drive, obstacles):
    print("Connecting...")
    connection = await device.connect(timeout_ms=10000)
    async with connection:
        incoming, outgoing = await uart_characteristics(connection)
        use_indicate = bool(incoming.properties & FLAG_INDICATE)
        await incoming.subscribe(notify=not use_indicate, indicate=use_indicate)
        for m in board.motors:
            m.enable()
        drive.stop_now()
        leds(MODE_COLOURS[drive.mode])
        sender = Sender(outgoing)
        sender.send("S%d" % drive.mode)
        print("Connected - ready to drive. Mode", drive.mode)

        buf = b""
        block_mm = STOP_MM_BASE
        last_rx = time.ticks_ms()
        last_buttons = 0
        lost = False
        while connection.is_connected():
            try:
                if use_indicate:
                    data = await incoming.indicated(timeout_ms=20)
                else:
                    data = await incoming.notified(timeout_ms=20)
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
                    if lost:
                        print("link back")
                        lost = False
                        leds(MODE_COLOURS[drive.mode])
                    pressed = buttons & ~last_buttons
                    last_buttons_prev = last_buttons
                    last_buttons = buttons
                    for bit, mode in ((BTN_C, 1), (BTN_D, 2), (BTN_E, 3)):
                        if pressed & bit and drive.mode != mode:
                            drive.mode = mode
                            leds(MODE_COLOURS[mode])
                            print("mode", mode)
                            sender.send("S%d" % mode)
                            sender.send("V")
                    released = last_buttons_prev & ~buttons
                    if pressed & BTN_F:
                        horn(True)
                    elif released & BTN_F:
                        horn(False)
                    drive.stick(x, y)
            # obstacle stop
            obstacles.poll()
            if obstacles.fresh():
                was = drive.blocked
                wants_forward = (drive.target[0] + drive.target[1]) > 0
                if was:
                    # stay stopped until the way ahead clears (with some margin) or the stick is released,
                    # so the robot doesn't creep toward the obstacle in little jerks
                    drive.blocked = wants_forward and obstacles.nearest_mm < block_mm + 50
                else:
                    block_mm = STOP_MM_BASE + STOP_MM_PER_POWER * drive.forward_power()
                    drive.blocked = wants_forward and obstacles.nearest_mm < block_mm
                if drive.blocked and not was:
                    print("BLOCKED - obstacle at %d cm" % (obstacles.nearest_mm // 10))
                    sender.send("V")
            else:
                drive.blocked = False
            quiet = time.ticks_diff(now, last_rx)
            if quiet > TIMEOUT_MS:
                if not lost:
                    horn(False)
                    print("LOST - stopping")
                    leds((40, 0, 0))
                    lost = True
                drive.stop_now()
                if quiet > RECONNECT_MS:
                    print("no data for %d ms - reconnecting" % quiet)
                    break
            else:
                drive.update()
                bar.show(drive_state(drive, now), now, BAR_COLOURS[drive.mode])
        sender.stop()
        try:
            await connection.disconnect()
        except Exception:
            pass
    drive.stop_now()
    horn(False)
    print("Controller disconnected - stopped.")


async def main():
    drive = Drive()
    bar.startup()
    obstacles = Obstacles()
    while True:
        leds((0, 0, 30))
        try:
            device = await find_microbit()
            if device is None:
                print("No controller found. Is it on and showing the diamond?")
                leds((30, 12, 0))
                await asyncio.sleep(2)
                continue
            await run_session(device, drive, obstacles)
        except Exception as e:
            print("Error:", e)
        drive.stop_now()
        for m in board.motors:
            m.disable()
        leds((40, 0, 0))
        await asyncio.sleep(1)


try:
    asyncio.run(main())
finally:
    horn(False)
    for m in board.motors:
        m.disable()
    leds((0, 0, 0))
    bar.off()
