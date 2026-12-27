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
| `stl/front_panel.stl` | Flat front panel holding the VL53L5CX distance sensor, light bar to deck (black) | PLA or PETG, front face down as exported, no supports |
| `stl/front_panel_eyes.stl` | White parts of the eyes, printed into the front panel (AMS) | Load together with `front_panel.stl` as one object (see below) |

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
- **Track pins:** the links are joined with 1.75 mm filament. After fitting each pin, touch a
  soldering iron briefly to both ends to melt them slightly wider, so the pins can't work loose
  while the robot drives. Keep the heads small and clear of the link so the joint stays free.
- **Track tension is critical:** getting it right is essential for a smooth-running robot. Aim for
  a visible sag along the bottom run; too loose is far better than too tight. In testing, a track
  about half a millimetre too short cost 20-50 % of the motor's speed, while the looser one cost
  2-8 %. Photo and details in [docs/BUILD.md](../../docs/BUILD.md#track-tension-get-this-right).
- **Track tension:** if the tracks are tight on the wheels, first flex each joint to make sure none
  are stiff. If they are still tight, reprint the links scaled along the track length only
  (100.5-101 %), leaving the other two axes at 100 %. Each 0.5 % adds about 1 mm to the loop.

## Camera mount (top deck)

![camera mount](camera_mount.png)

- Holds the XIAO ESP32S3 Sense stack (24.1 x 23.1 x 18 mm) on edge, lens facing forward through
  the front window. No pan: the robot turns to look around.
- Push the stack in from the top, lens first against the front wall. A floor ridge stops it sliding
  back. There are no lips at the top (they stopped the stack going in), so if it lifts, hold it with
  a dab of hot glue or a thin foam strip along one side.
- USB-C slots on both sides, so the stack can go in either way round. Vent slots in the sides.
- **Shape:** the pod sticks out 5 mm past the front edge of the deck (over the front panel) for more
  room inside. The front corners have a 5 mm fillet that starts right at the deck edge; the side
  walls are 2.6 mm thick so the fillet still leaves 1.2 mm of wall. Rounded top edge, rounded flanges
  with a chamfered top edge, rounded window and slot corners. The back corners stay small (2 mm) so
  the switch plate sits on a flat wall.
- **Power switch on the back wall:** a mini slide switch (two M2 holes, 18.8 mm apart in the mount) lies on its
  side with the slide lever facing the rear of the robot. Its body goes through the window in the
  back wall, and 2x M2 screws go through 2.5 mm clearance holes into the switch's own threaded holes (no
  bosses or nuts). It sits above the battery, so the lever clears the battery holder. The bay behind
  the camera board is about 12.7 mm deep for the switch body and the wires; the wires come in through
  the opening low in the back wall.
- The deck screw holes haven't moved, so the existing top deck still fits.
- **Lid** (`camera_lid.stl`, picture `camera_lid.png`): a cap that sits on the walls, with a 2.5 mm skirt
  round the sides and front (0.2 mm clearance; open at the back so it clears the switch plate). A 3 mm
  wide snap arm on each side clicks under the top edge of the USB-C slot. To take it off, press both
  catches in through the slots and lift. Print it upside down (top on the bed, arms up), no supports.
  Route the antenna cable out through the open back or the low wire opening, not over the top of a
  wall, or the lid will pinch it.
- **Phi on the lid:** a Greek letter Phi goes through the whole 1.6 mm top as a separate part
  (`camera_lid_phi.stl`) for a second colour, so it shows inside and out and starts on the first
  layer. In Bambu Studio, select **both** `camera_lid.stl` and `camera_lid_phi.stl` and drag them in
  together; when asked, choose **load as a single object with multiple parts**. That keeps the Phi
  exactly in its pocket. (Adding it afterwards with Add Part can shift it, which leaves gaps and
  stops it printing from the first layer.) Then give the Phi its own filament.
- **Spacer** (`Spacer.stl`, not generated by `make_parts.py`): goes inside the camera mount just
  behind the camera board's heat sinks and pushes the camera / XIAO assembly flush against the front
  wall, so it can't shift.
- The mount's nose overhangs the front panel by 5 mm (2.4 mm clear above the panel's top).
- Two M2.5 screws through the flanges into the top deck. The deck will sit on M2.5 standoffs that
  replace the Inventor's corner screws (deck not designed yet; the picture shows a placeholder with
  15 mm standoffs, which puts the lens about 61 mm above the floor).
- If your lens isn't centred on the stack, widen or move the window with `CAM_WIN` in `make_parts.py`.

## NP-BX1 camera battery holder (top deck)

![NP-BX1 holder](np_bx1_holder.png)

- Holds a Sony NP-BX1-type battery (29.2 x 43.2 x 8.5 mm, 3.6 V 1240 mAh) flat, label up, contacts
  against the front wall. Rounded inside corners follow the battery's rounded edges.
- **Fitting:** slide the contact end under the 5 mm lip at the front, then press the back end down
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

- The Inventor is mounted **turned round**: USB, battery and audio plugs face the rear (the lower
  chassis wall), and its two Qw/ST sockets are at the front, next to the distance sensor.
- A 74 x 56 mm plate on four **22 mm** M2.5 male-female standoffs that replace the Inventor's corner
  screws (4x M2.5 x 6 mm screws into the standoffs). The NP-BX1 holder is built in, lying across
  the deck behind the camera.
- The camera mount screws on at the front: 2x M2.5 x 6-8 mm screws with nuts under the deck.
- **Wire slots:** a 4 x 10 mm slot each side, beside the camera mount's flanges and just below its
  USB-C side slots. The camera board's serial wires come out of the side slot and drop straight down
  to the Inventor's GPIO header. Both sides for symmetry; either will do. Big enough for a Dupont plug.
- No button access: USER and RESET are under the battery. Use `machine.bootloader()` for firmware
  updates and the power switch to reset.
- **Front panel:** a flat front for the robot, flush with the light bar's front face, from just
  above the light bar up to the deck (narrower between the chassis corner tabs, full light-bar
  width above them). It hangs from the deck on 2x M2.5 x 8 mm **countersunk** screws through the
  deck into its top flange; fit these before the camera mount, which covers them.
- The Pimoroni VL53L5CX breakout sits behind the panel **upside down** (mounting holes and sensor
  at the bottom), looking out through a window that widens toward the front so it doesn't cut
  into the sensor's view. 2x M2.5 x 6 mm countersunk screws from the front, nuts behind the board.
  The sensor is about 32 mm above the floor. Its Qw/ST socket is reachable from the side; a short
  Qw/ST cable runs to one of the Inventor's front sockets.

### Printing the front panel with eyes (AMS)

1. In Bambu Studio, select both `front_panel.stl` and `front_panel_eyes.stl` and drag them in
   together. When asked, choose **load as a single object with multiple parts**. (Adding the eyes
   afterwards with Add Part can shift them out of their pockets.)
   The files are already lined up.
2. Give the panel black filament and the eyes white. The eyes are the first four layers (0.8 mm),
   so the white only prints at the start of the job.
3. The pupils are the black panel showing through, flush with the white.

No AMS: print the panel alone in black and glue on separate 10 mm eyes instead.
