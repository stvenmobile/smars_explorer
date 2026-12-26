"""
smars_explorer - main robot program: driving commands come from the camera board (XIAO ESP32S3 Sense)
over a serial link. The XIAO serves the web page (live video + driving controls) on your Wi-Fi and
passes the controls on to the Inventor.

Serial link (3.3 V, 115200 baud) on the Inventor's GPIO header:
  Inventor GP0 (UART0 TX)  ->  XIAO D7 (RX)
  Inventor GP1 (UART0 RX)  <-  XIAO D6 (TX)
  Inventor GND             --  XIAO GND        (the boards have separate batteries, so join the grounds)

Messages, one per line:
  XIAO -> robot
    D <x> <y>    drive: x = turn (-100 left .. 100 right), y = speed (-100 back .. 100 forward).
                 Sent continuously (about 20 a second) while the page is driving; if they stop for
                 300 ms the robot stops.
    M <1|2|3>    slow / normal / fast mode
    H <0|1>      horn off / on (tone on the Inventor's AUDIO output)
  robot -> XIAO, about 5 a second
    S <nearest_cm> <blocked 0|1> <mode>    for the web page: distance ahead, obstacle stop, mode

Safety (same as the Bluetooth version):
  * obstacle stop with the VL53L5CX: forward stops when something is closer than the stopping distance
    (longer at higher speed); turning and reversing still work
  * motors stop if driving messages stop for 300 ms (page closed, Wi-Fi drop, cable off)
  * speed changes are smoothed; MAX_SPEED caps the top speed in every mode

Light bar: start-up sweep; blue = waiting for the camera board, mode colour when connected,
outer white = forward, blue sweep = turning, red flash = reversing / just stopped,
fast red flash = obstacle stop, solid red = commands stopped.

The micro:bit Bluetooth version is still in the repo as ble_drive.py (not used on the robot).
"""
import math
import time

from machine import UART, Pin
import pimoroni_i2c
from inventor import Inventor, MOTOR_A, MOTOR_B
from lightbar import LightBar

# ---- settings -------------------------------------------------------------------------
LEFT, RIGHT = MOTOR_A, MOTOR_B        # from motor_test.py
LEFT_DIR, RIGHT_DIR = 1, -1
MODES = {1: 0.4, 2: 0.7, 3: 1.0}      # top speed in slow / normal / fast mode
MAX_SPEED = 1.0                       # overall cap (0..1), applied on top of the mode
START_MODE = 2
TURN_GAIN = 0.6                       # how hard full left/right turns, relative to forward speed
MIN_POWER = 0.22                      # power where the tracks just start to move
RAMP_PER_S = 3.0                      # max change in power per second
DEADZONE = 5                          # ignore commands smaller than this (of 100)
HORN_HZ, HORN_VOLUME = 880, 1.0
TIMEOUT_MS = 300                      # stop if driving messages stop for this long
UART_ID, UART_TX, UART_RX, BAUD = 0, 0, 1, 115200
STATUS_EVERY_MS = 200
OBSTACLE_STOP = True
STOP_MM_BASE, STOP_MM_PER_POWER = 100, 150
SENSOR_ROWS = range(0, 6)             # rows 6-7 see the floor
SENSOR_COLS = range(1, 7)
BRAKE_MS = 1000
# ---------------------------------------------------------------------------------------

MODE_COLOURS = {1: (0, 30, 0), 2: (25, 25, 25), 3: (25, 0, 30)}
BAR_COLOURS = {1: (0, 160, 0), 2: (120, 120, 120), 3: (150, 0, 180)}

board = Inventor(init_servos=False, init_i2c=False)   # servo header 1 drives the light bar
bar = LightBar()
uart = UART(UART_ID, baudrate=BAUD, tx=Pin(UART_TX), rx=Pin(UART_RX), timeout=0)


def leds(rgb):
    for i in range(12):
        board.leds.set_rgb(i, *rgb)


def horn(on):
    if on:
        board.volume(HORN_VOLUME)
        board.play_tone(HORN_HZ)
    else:
        board.stop_playing()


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


class Drive:
    """Turns driving commands into smoothed left/right motor powers."""

    def __init__(self):
        self.target = [0.0, 0.0]
        self.power = [0.0, 0.0]
        self.last = time.ticks_ms()
        self.mode = START_MODE
        self.blocked = False

    def command(self, x, y):
        """x = turn, y = speed, both -100..100."""
        fx, fy = x / 100, y / 100
        dz = DEADZONE / 100
        fx = 0.0 if abs(fx) < dz else (fx - math.copysign(dz, fx)) / (1 - dz)
        fy = 0.0 if abs(fy) < dz else (fy - math.copysign(dz, fy)) / (1 - dz)
        fx, fy = max(-1.0, min(1.0, fx)), max(-1.0, min(1.0, fy))
        turn = fx * TURN_GAIN
        left, right = fy + turn, fy - turn
        biggest = max(1.0, abs(left), abs(right))
        top = MODES[self.mode] * MAX_SPEED
        self.target = [self._shape(left / biggest) * top, self._shape(right / biggest) * top]

    @staticmethod
    def _shape(v):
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


_last_moving = [0]


def drive_state(drive, now):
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


def main():
    drive = Drive()
    bar.startup()
    obstacles = Obstacles()
    for m in board.motors:
        m.enable()
    drive.stop_now()

    buf = b""
    last_cmd = None                  # time of the last driving message (None = none yet)
    last_status = time.ticks_ms()
    block_mm = STOP_MM_BASE
    connected = False
    print("Waiting for driving commands from the camera board...")
    leds((0, 0, 30))
    while True:
        now = time.ticks_ms()
        # --- read messages from the XIAO
        n = uart.any()
        if n:
            buf += uart.read(n)
            if len(buf) > 256:
                buf = buf[-64:]
            while b"\n" in buf:
                line, buf = buf.split(b"\n", 1)
                parts = line.decode("ascii", "ignore").strip().split()
                if not parts:
                    continue
                try:
                    if parts[0] == "D" and len(parts) == 3:
                        drive.command(int(parts[1]), int(parts[2]))
                        last_cmd = now
                    elif parts[0] == "M" and parts[1] in ("1", "2", "3"):
                        drive.mode = int(parts[1])
                        print("mode", drive.mode)
                    elif parts[0] == "H":
                        horn(parts[1] == "1")
                except (ValueError, IndexError):
                    pass

        # --- link state
        alive = last_cmd is not None and time.ticks_diff(now, last_cmd) < TIMEOUT_MS
        if alive and not connected:
            connected = True
            print("Camera board driving")
            leds(MODE_COLOURS[drive.mode])
        elif not alive and connected:
            connected = False
            print("Driving messages stopped - motors off")
            horn(False)
            leds((40, 0, 0))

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
        else:
            drive.blocked = False

        # --- motors and lights
        if alive:
            drive.update()
            bar.show(drive_state(drive, now), now, BAR_COLOURS[drive.mode])
        else:
            if drive.power != [0.0, 0.0]:
                drive.stop_now()
            if last_cmd is None:
                bar.fill((0, 0, 120))                  # waiting for the camera board
            else:
                bar.fill((200, 0, 0))                  # commands stopped

        # --- status back to the XIAO for the web page
        if time.ticks_diff(now, last_status) >= STATUS_EVERY_MS:
            last_status = now
            near_cm = obstacles.nearest_mm // 10 if obstacles.fresh() else -1
            uart.write("S %d %d %d\n" % (near_cm, 1 if drive.blocked else 0, drive.mode))

        time.sleep_ms(10)


try:
    main()
finally:
    horn(False)
    for m in board.motors:
        m.disable()
    leds((0, 0, 0))
    bar.off()
