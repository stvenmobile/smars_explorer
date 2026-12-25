"""
lightbar.py - the 8-LED NeoPixel stick in the front light bar.

Wiring: stick DIN / 5V / GND -> Inventor servo header 1 (signal / + / -). The servo header's + pin is the
main supply (battery or USB), and its signal pin is GP10. Start the Inventor with init_servos=False so the
pin is free:  board = Inventor(init_servos=False)

Uses PIO 0, state machine 3 (the Inventor library uses state machines 0-2 for its encoders and onboard LEDs;
PIO 1 belongs to the Pico W's wireless chip).

Run this file on its own to test the light bar: it plays the start-up sweep, then cycles some colours.
"""
import time
from plasma import WS2812

NUM = 8
PIN = 10            # servo header 1
BRIGHTNESS = 0.35   # 0..1; keeps current (and glare) down: full white on all 8 LEDs is about 0.5 A


class LightBar:
    def __init__(self, pin=PIN, num=NUM, brightness=BRIGHTNESS):
        self.num = num
        self.brightness = brightness
        self.strip = WS2812(num, 0, 3, pin)
        self.strip.start()
        self.off()

    def _rgb(self, r, g, b):
        k = self.brightness
        return int(r * k), int(g * k), int(b * k)

    def set(self, i, rgb):
        self.strip.set_rgb(i, *self._rgb(*rgb))

    def fill(self, rgb):
        r, g, b = self._rgb(*rgb)
        for i in range(self.num):
            self.strip.set_rgb(i, r, g, b)

    def off(self):
        for i in range(self.num):
            self.strip.set_rgb(i, 0, 0, 0)

    def startup(self):
        """Red sweep left-right-left, a rainbow, then off: shows every LED and the colour order working."""
        for i in list(range(self.num)) + list(range(self.num - 2, -1, -1)):
            self.off()
            self.set(i, (255, 0, 0))
            time.sleep_ms(45)
        for i in range(self.num):
            self.strip.set_hsv(i, i / self.num, 1.0, self.brightness)
        time.sleep_ms(600)
        self.off()


if __name__ == "__main__":
    bar = LightBar()
    print("Start-up sweep (red), then rainbow...")
    bar.startup()
    for name, rgb in (("red", (255, 0, 0)), ("green", (0, 255, 0)), ("blue", (0, 0, 255)), ("white", (255, 255, 255))):
        print(name)
        bar.fill(rgb)
        time.sleep(1)
    bar.off()
    print("Done. If the colours were wrong (e.g. red showed green), the stick uses a different colour order.")
