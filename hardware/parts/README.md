# Custom parts: battery tray + front light bar

Original parts for the SMARS Inventor chassis (chassis by Kevin McAleer; SMARS by
Kevin Thomas). Only the mounting positions were measured from the chassis so these
parts fit it. They **replace** Kevin's Battery Holder and Speaker Holder.

![assembly preview](preview.png)

| File | What it is | Print |
|---|---|---|
| `stl/battery_tray.stl` | Tray for the robot LiPo + the four Inventor posts | PLA or PETG, flat as exported, no supports |
| `stl/light_bar.stl` | Front light bar for an 8-LED NeoPixel strip, hooks over the front wall | **White or natural PETG** (the thin front wall is the diffuser), on its side as exported, no supports; a brim helps (tall, narrow print) |

`make_parts.py` generates both. Edit the parameters at the top and run
`python make_parts.py` (needs `pip install manifold3d trimesh numpy`).

## Battery tray

- Pocket for the 1S 1200 mAh LiPo (61.7 x 36 x 5.1 mm), lead facing the **rear**: it drops
  through the rear-centre slot to the LiPo Amigo Pro under the tray, which feeds the Inventor.
- About 12 mm clearance to the Inventor above the cell.
- Hardware: 2x M2 screws into the chassis (counterbored so the cell lies flat),
  4x M2.5 screws to hold the Inventor on the posts.
- Notches along both long edges let the motor/encoder cables pass.
- Double-sided foam tape under the cell.

## Light bar

- Holds an **Adafruit NeoPixel Stick, 8 x 5050** (51.1 x 10.2 x 3.2 mm), LEDs facing forward
  behind a 0.8 mm diffuser wall, with a divider between each LED so they read as 8 clean "pixels".
- The strip goes in from the back (open side against the chassis wall). It's a snug fit;
  fix it with a dab of hot glue or foam tape.
- Hooks over the centre of the front wall. Sticks out about 8 mm; the top stays well below
  the Inventor's micro-USB port.
- Wiring: solder three wires (5V, GND, DIN) at the DIN end, run them along the back of the
  strip to the centre, and up through the channel in the hook into the chassis. DIN goes to
  a free Inventor GPIO; 5V to the battery supply (the LEDs run fine at 3.7-4.2 V).
- Width is +/-26.8 mm: check it clears the tracks at the front sprockets.
