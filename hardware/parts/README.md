# Custom parts: battery tray + front light bar

Original parts for the SMARS Inventor chassis (chassis by Kevin McAleer; SMARS by
Kevin Thomas). Only the mounting positions were measured from the chassis so these
parts fit it. They **replace** Kevin's Battery Holder and Speaker Holder.

![assembly preview](preview.png)

| File | What it is | Print |
|---|---|---|
| `stl/battery_tray.stl` | Flat battery deck with the four Inventor posts and encoder slots | PLA or PETG, flat as exported, no supports |
| `stl/light_bar.stl` | Front light bar for an 8-LED NeoPixel strip, hooks over the front wall | **White or natural PETG** (the thin front wall is the diffuser), on its side as exported, no supports; a brim helps (tall, narrow print) |
| `stl/camera_mount.stl` | Fixed forward-facing holder for the XIAO ESP32S3 Sense (top deck) | PLA or PETG, base down as exported, no supports |

`make_parts.py` generates both. Edit the parameters at the top and run
`python make_parts.py` (needs `pip install manifold3d trimesh numpy`).

## Battery tray

- A flat deck on the chassis ribs with **all four** Inventor posts. No battery walls or risers:
  stick the battery down with a double-sided adhesive pad, so almost any flat 1S LiPo fits
  (up to about 60 x 40 mm between the posts, and about 15 mm tall under the Inventor).
- Encoder slots at the front and rear ends, as in Kevin's tray, lengthened for long N20 encoder
  motors (use with the chassis whose motor ledges are moved for those motors). The battery lead
  can drop through the rear slot to the LiPo Amigo Pro under the tray.
- One support riser under the middle of the Inventor (Kevin's short riser, moved to the middle
  of one long side so it stays out of the battery's way). Kevin's long riser is gone.
  A 61.7 x 36 mm cell fits pushed against the side away from the riser.
- Wire notches mid-way along both long edges.
- Hardware: 2x M2 screws into the chassis (counterbored so the pad sits flat),
  4x M2.5 screws to hold the Inventor on the posts.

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

## Camera mount (top deck)

![camera mount](camera_mount.png)

- Holds the XIAO ESP32S3 Sense stack (24.1 x 23.1 x 18 mm) on edge, lens facing forward through
  the front window. No pan: the robot turns to look around.
- Push the stack in from the top, lens first against the front wall. A floor ridge stops it sliding
  back, and small lips at the top of the side walls hold it down.
- USB-C slots on both sides, so the stack can go in either way round. Vent slots in the sides and
  an open top and back for cooling; there's a 3 mm gap behind the board for wires or a thin heatsink.
- Two M2.5 screws through the flanges into the top deck. The deck will sit on M2.5 standoffs that
  replace the Inventor's corner screws (deck not designed yet; the picture shows a placeholder with
  15 mm standoffs, which puts the lens about 61 mm above the floor).
- If your lens isn't centred on the stack, widen or move the window with `CAM_WIN` in `make_parts.py`.
