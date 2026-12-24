"""
motor_test.py - drive both motors through a short sequence, one step per USER button press.

PUT THE ROBOT ON A BOX FIRST so both tracks are off the table.

  Press USER to start (LEDs blue = waiting), then each step runs until you press USER again:
    1. Slow forward      (LEDs green)
    2. Full-speed forward (LEDs white)
    3. Slow left turn    (LEDs yellow, spins in place: left track back, right track forward)
    4. Slow right turn   (LEDs cyan,   spins in place: left track forward, right track back)
  Motors stop and switch off at the end, or if anything goes wrong.

While each step runs, the shell shows sprocket RPM for each side every half second.

If step 1 doesn't drive both tracks forward:
  - wrong side moving backward -> flip that side's *_DIR below (+1 <-> -1)
  - left/right swapped (step 3 turns right) -> swap LEFT and RIGHT
"""
import time
import math
from inventor import Inventor, MOTOR_A, MOTOR_B

# ---- settings -------------------------------------------------------------------------
LEFT, RIGHT = MOTOR_A, MOTOR_B   # which Inventor motor port drives each side
LEFT_DIR, RIGHT_DIR = 1, -1      # +1 / -1: the motors are mirrored, so one usually runs reversed
SLOW = 0.35                      # "slow" power, 0..1
FULL = 1.0
GEAR_RATIO = 50                  # only affects the RPM numbers printed; set to your motors' ratio
SPROCKET_DIAMETER_MM = 30        # only affects the cm/s estimate
MMME_CPR = 12                    # encoder counts per motor-shaft turn (Pimoroni library constant)
# ---------------------------------------------------------------------------------------

board = Inventor(motor_gear_ratio=GEAR_RATIO)
counts_per_rev = MMME_CPR * GEAR_RATIO
mm_per_rev = math.pi * SPROCKET_DIAMETER_MM

STEPS = [
    ("1. Slow forward",       SLOW,  SLOW, (0, 40, 0)),
    ("2. Full-speed forward", FULL,  FULL, (40, 40, 40)),
    ("3. Slow left turn",    -SLOW,  SLOW, (40, 30, 0)),
    ("4. Slow right turn",    SLOW, -SLOW, (0, 30, 40)),
]


def leds(rgb):
    for i in range(12):
        board.leds.set_rgb(i, *rgb)


def pressed_and_released():
    """True once USER has been pressed and let go (non-blocking check + wait for release)."""
    if board.switch_pressed():
        while board.switch_pressed():
            time.sleep(0.02)
        return True
    return False


def drive(left, right):
    board.motors[LEFT].speed(left * LEFT_DIR)
    board.motors[RIGHT].speed(right * RIGHT_DIR)


def sprocket_rpm(c0, c1, dt, motor, direction):
    return (c1[motor] - c0[motor]) * direction / counts_per_rev / dt * 60


try:
    leds((0, 0, 40))
    print("Robot on a box? Press USER to start.")
    while not pressed_and_released():
        time.sleep(0.02)

    for m in board.motors:
        m.enable()

    for name, left, right, colour in STEPS:
        print("\n" + name + "  (press USER for the next step)")
        leds(colour)
        drive(left, right)
        c0 = [e.count() for e in board.encoders]
        t0 = time.ticks_ms()
        last_print = t0
        while not pressed_and_released():
            time.sleep(0.02)
            now = time.ticks_ms()
            if time.ticks_diff(now, last_print) >= 500:
                c1 = [e.count() for e in board.encoders]
                dt = time.ticks_diff(now, t0) / 1000
                lr = sprocket_rpm(c0, c1, dt, LEFT, LEFT_DIR)
                rr = sprocket_rpm(c0, c1, dt, RIGHT, RIGHT_DIR)
                v = (lr + rr) / 2 / 60 * mm_per_rev / 10
                print("  left {:6.0f} RPM   right {:6.0f} RPM   (~{:5.1f} cm/s forward)".format(lr, rr, v))
                c0, t0, last_print = c1, now, now
        drive(0, 0)
        time.sleep(0.3)

    print("\nDone.")

finally:
    for m in board.motors:
        m.disable()
    leds((0, 0, 0))
