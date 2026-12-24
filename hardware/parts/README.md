# Custom parts and build notes

Original parts for the SMARS Inventor chassis (chassis by Kevin McAleer; SMARS by
Kevin Thomas). Only the mounting positions were measured from the chassis so these
parts fit it. They **replace** Kevin's Battery Holder and Speaker Holder.

![assembly preview](preview.png)

| File | What it is | Print |
|---|---|---|
| `stl/battery_tray.stl` | Flat battery deck with the four Inventor posts and encoder slots | PLA or PETG, flat as exported, no supports |
| `stl/light_bar.stl` | Front light bar for an 8-LED NeoPixel strip, hooks over the front wall | **White or natural PETG** (the thin front wall is the diffuser), on its side as exported, no supports; a brim helps (tall, narrow print) |
| `stl/camera_mount.stl` | Fixed forward-facing holder for the XIAO ESP32S3 Sense (top deck) | PLA or PETG, base down as exported, no supports |
| `stl/np_bx1_holder.stl` | Holder for the NP-BX1 camera battery (top deck) | PLA or PETG, base down as exported, no supports |
| `stl/top_deck.stl` | Top deck on the standoffs, with the NP-BX1 holder built in | PLA or PETG, flat side down as exported, no supports |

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
- Hardware: 4x M2.5 x 6-8 mm screws with low heads (button or pan head) into M2.5 heat-set inserts in the chassis ribs (counterbored so the battery pad sits flat),
  4x M2.5 male-female standoffs through the Inventor's corner holes into the posts. The post holes
  are 3.0 mm for standoffs with a 3.5 mm gripping end (posts are 5.8 mm square). Print the tray with
  4 wall loops so the posts are solid around the holes.
- Sized for the chassis with the tray ribs raised 1 mm (`chassis_long_n20_v2`, see Build notes):
  the Inventor sits 1 mm higher than on Kevin's chassis.
- The support riser stops 1 mm below the posts, to clear the solder joints of the Inventor's LEDs.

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

## Build notes: long N20 motors in Kevin's chassis

These apply when using longer N20 encoder motors (28.5 mm from the gearbox face to the back of the
motor) in Kevin's chassis, with the motor ledges moved to fit them.

- **Chassis v2 (private, `hardware/vitamins/chassis_long_n20/chassis_long_n20_v2.stl`):** the fixes below
  are built in, so no drilling or adhesive pads: drive-shaft holes 5.0 mm, a 1 mm pad under each
  motor (with the end ledges 1 mm taller), and the four tray ribs 1 mm taller so the tray clears the
  raised motors. Four 3.0 mm blind holes (one per rib) take M2.5 heat-set inserts for the tray,
  and the Amigo Pro's power button is pressed through a flexible tab in the floor (glue
  `button_cap.stl` under the tab's free end). Made by `raise_motors_and_ribs.py` from
  `chassis_long_n20.stl`.
- **Wheels binding on the chassis side holes:** the motor shafts sat low and off-centre in the
  holes in the chassis sides, so the drive wheels rubbed. Fixed by:
  - drilling the shaft holes out to **3/16" (4.8 mm)**, and
  - sticking a **1 mm adhesive pad under each motor** to raise it, so the shaft sits centred in
    the hole.
  Check that each wheel turns freely by hand before fitting the tracks.
- **Stiff new gearbox:** one motor was hard to start and ran slower at first. Running both motors
  at about half speed for 10-15 minutes, changing direction now and then, brought them within
  about 1% of each other at full speed (`src/motor_test.py` shows the speed of each side).
- **Track tension:** if the tracks are tight on the wheels, first flex each joint to make sure none
  are stiff. If they are still tight, reprint the links scaled along the track length only
  (100.5-101 %), leaving the other two axes at 100 %. Each 0.5 % adds about 1 mm to the loop.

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

## NP-BX1 camera battery holder (top deck)

![NP-BX1 holder](np_bx1_holder.png)

- Holds a Sony NP-BX1-type battery (29.2 x 43.2 x 8.5 mm, 3.6 V 1240 mAh) flat, label up, contacts
  against the front wall. Rounded inside corners follow the battery's rounded edges.
- **Fitting:** slide the contact end under the 10 mm lip at the front, then press the back end down
  past the back ledge. **Removing:** back the contact screws off a turn, then lift the back end
  (the side walls are low there and the ledge has a gap in the middle for a fingernail).
- **Contacts:** two M2.5 x 8 mm socket-head screws through the front wall, into M2.5 nuts dropped into
  the slots from the top. With the battery in, tighten them until they press on contact 1 (+) and
  contact 3 (-). That also pushes the battery back against the ledge, which holds it firmly. The
  top of the front wall is marked + and -. Put the wire under each screw head (ring terminal, or a
  loop of bare wire under a washer).
- **Contact positions:** measured with calipers; if a different brand of battery differs,
  adjust in `make_parts.py`: `NP_CONTACTS` (centre of contacts 1 and 3 from the battery edge
  next to contact 1: 5.4 and 15.2 mm) and `NP_CONTACT_Z` (height of the contact centres above the
  battery's bottom face: 2.4 mm). Both now confirmed with calipers.
- Two M2.5 countersunk screws through the floor hold it to the deck. Planned position: across the
  deck behind the camera mount (51 x 33 mm, so both fit within the Inventor's footprint).
- Wiring: + through a small slide switch to the XIAO's BAT+ pad, - to BAT-. Charge the packs in
  their own charger.

## Top deck

![top deck](top_deck.png)

- A 70.5 x 56 mm plate on four M2.5 standoffs that replace the Inventor's corner screws (screw holes
  at the Inventor's hole positions). The NP-BX1 holder is built into it, lying across the deck behind
  the camera, contacts on one side and the finger gap on the other. (`np_bx1_holder.stl` is the same
  holder on its own, if you'd rather screw it to something else.)
- The camera mount screws on at the front with two M2.5 screws and nuts under the deck.
- Slots on both sides give access to the Inventor's USER and RESET buttons. BOOTSEL is under the
  camera: use `machine.bootloader()` (or take the deck off) to update firmware.
- The front edge overhangs the Inventor by 4.5 mm; the VL53L1X bracket will hang under it,
  offset to one side so it clears the Inventor's USB and battery plugs (to be added).
