"""
smars_explorer hardware: battery tray + front light bar
for the SMARS Inventor chassis (chassis design by Kevin McAleer, SMARS by Kevin Thomas).

These parts are original designs; only the mounting positions were measured to fit
the SMARS Inventor chassis. Requires: pip install manifold3d trimesh numpy

All dimensions in mm. Robot frame: x = forward is NEGATIVE x (front wall at x=-35),
y = left/right, z = up from the chassis floor.
Run:  python make_parts.py      -> writes STL files in ./stl/
"""
import math
import os
import numpy as np
import trimesh
from manifold3d import CrossSection, Manifold, Mesh

# ---------------------------------------------------------------- parameters
# Chassis interface (measured from the SMARS Inventor chassis)
TRAY_X, TRAY_Y = 66.0, 54.0          # tray plate footprint, centred on chassis
TRAY_Z0 = 13.0                       # plate sits on the chassis ribs (raised 1 mm in chassis_long_n20_v2)
PLATE_T = 2.4                        # plate thickness
CHASSIS_SCREWS = [(x, y) for x in (-17.0, 17.0) for y in (-13.75, 13.75)]  # M2.5 screws into heat-set inserts in the ribs
SCREW_D = 2.8                        # clearance hole for M2.5
CBORE_D, CBORE_H = 5.0, 1.6          # counterbore so low (button/pan) screw heads sit flush (cells lie on top)
POST = 5.8                           # Inventor support post (square); grows inward, outer faces stay put
POST_TOP = 32.5                      # Inventor underside height (31.5 on the original-height ribs)
POST_HOLES = [(sx*30.3, sy*23.3) for sx in (-1, 1) for sy in (-1, 1)]
POST_HOLE_D = 3.0                    # for M2.5 standoffs with a 3.5 mm gripping end (measured)
RISER_DROP = 1.0                     # support riser 1 mm below the posts: clears the LED solder joints

# Robot battery: 1S 1200 mAh, 61.7 x 36 x 5.1 (lead exits mid short side, facing the rear)
# Flat battery deck: no pocket walls, the battery is held with an adhesive pad (fits many battery types).
# Encoder slots at both ends, as in Kevin's tray, lengthened for long N20 encoder motors
# (chassis_long_n20 moves the motors' back ends 4.44 mm toward the middle). x range, y range:
ENC_SLOTS = [((-33.5, -20.5), (-4.5, 8.0)),      # front motor (gearbox at y = -27), cable rises here
             ((20.5, 33.5), (-8.0, 4.5))]        # rear motor (gearbox at y = +27)
EDGE_NOTCH = (10.0, 6.0)                         # wire notches mid-way along the long edges (width, depth)
# Support riser under the middle of the Inventor (Kevin's short riser, moved): x range, y range.
# Sits in the strip beside the battery, so a 61.7 x 36 mm cell still fits, pushed against the opposite side.
SUPPORT_RISER = ((-4.0, 4.0), (16.5, 20.5))

# Front wall of chassis
WALL_X_OUT, WALL_X_IN = -35.0, -33.0
WALL_TOP = 21.5                      # centre section (|y| < 21); the corners rise to z 32
WALL_CENTRE_HALF = 21.0

# Front light bar: Adafruit NeoPixel Stick 8 x 5050 (51.1 x 10.2 x 3.2 incl. LEDs), LEDs facing forward
STRIP = (51.1, 10.2, 3.2)            # length (y), height (z), thickness incl. LEDs (x)
STRIP_CLR = 0.3
LED_PITCH = STRIP[0] / 8
DIFFUSER_T = 0.8                     # thin front wall = diffuser (print in white/natural PETG)
AIR_GAP = 2.0                        # LED face to diffuser; dividers here give crisp "pixels"
WIRE_GAP = 1.6                       # behind the strip (wire runs along its back to the centre)
SIDE_T = 0.9
BAR_Z0 = 9.0                         # underside of the bar
FRAME_T = 1.6                        # wall above/below the strip
HOOK_T = 2.0                         # hook bar thickness over the chassis wall
LIP_H = 4.0                          # inner lip depth down the inside of the wall
LIP_T = 1.2
FIT = 0.3                            # hook clearance on wall thickness
HOOK_HALF = 17.0                     # hook spans |y| < 17 (wall centre section is |y| < 21)
WIRE_CH = 6.0                        # wire channel through the hook (centre)

# ---------------------------------------------------------------- helpers
def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])

def cyl(x, y, z0, z1, d, seg=48):
    return Manifold.cylinder(z1 - z0, d / 2, d / 2, seg).translate([x, y, z0])

def cyl_x(y, z, x0, x1, d, seg=48):
    """Cylinder along x."""
    c = Manifold.cylinder(x1 - x0, d / 2, d / 2, seg)
    return c.transform([[0, 0, 1, x0], [0, 1, 0, y], [-1, 0, 0, z]])

def hex_prism_x(y, z, x0, x1, r):
    """Hexagonal prism along x, corner radius r: corners up and down, flats facing +/-y (vertical)."""
    c = Manifold.cylinder(x1 - x0, r, r, 6)
    return c.transform([[0, 0, 1, x0], [0, 1, 0, y], [-1, 0, 0, z]])

def cone_x(y, z, x0, x1, d0, d1, seg=48):
    """Cone along x from diameter d0 at x0 to d1 at x1."""
    c = Manifold.cylinder(x1 - x0, d0 / 2, d1 / 2, seg)
    return c.transform([[0, 0, 1, x0], [0, 1, 0, y], [-1, 0, 0, z]])

def cone(x, y, z0, z1, d0, d1, seg=48):
    return Manifold.cylinder(z1 - z0, d0 / 2, d1 / 2, seg).translate([x, y, z0])


def to_trimesh(m):
    mesh = m.to_mesh()
    return trimesh.Trimesh(np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts), process=True)

# ---------------------------------------------------------------- battery tray
def battery_tray():
    """Flat deck on the chassis ribs with the four Inventor posts and one support riser under the middle
    of the board. No battery walls: stick the battery down with an adhesive pad.
    Encoder slots at the front and rear ends (lead routing too)."""
    z0, z1 = TRAY_Z0, TRAY_Z0 + PLATE_T
    hx, hy = TRAY_X / 2, TRAY_Y / 2
    plate = box(-hx, hx, -hy, hy, z0, z1)
    for (x0, x1), (y0, y1) in ENC_SLOTS:
        plate -= box(x0, x1, y0, y1, z0 - 1, z1 + 1)
    w, d = EDGE_NOTCH
    for sgn in (-1, 1):
        y0, y1 = (hy - d, hy + 1) if sgn > 0 else (-hy - 1, -hy + d)
        plate -= box(-w / 2, w / 2, y0, y1, z0 - 1, z1 + 1)
    # chassis screw holes, counterbored from the top so the battery pad sits flat
    for x, y in CHASSIS_SCREWS:
        plate -= cyl(x, y, z0 - 1, z1 + 1, SCREW_D)
        plate -= cyl(x, y, z1 - CBORE_H, z1 + 1, CBORE_D)
    # Inventor posts: all four corners
    tray = plate
    (rx0, rx1), (ry0, ry1) = SUPPORT_RISER
    tray = tray + box(rx0, rx1, ry0, ry1, z1 - 0.01, POST_TOP - RISER_DROP)
    for (hxp, hyp) in POST_HOLES:
        sx, sy = np.sign(hxp), np.sign(hyp)
        x0 = hx - POST if sx > 0 else -hx
        y0 = 26.0 - POST if sy > 0 else -26.0
        p = box(x0, x0 + POST, y0, y0 + POST, z1 - 0.01, POST_TOP)
        p -= cyl(hxp, hyp, z1, POST_TOP + 1, POST_HOLE_D)
        tray = tray + p
    return tray

# ---------------------------------------------------------------- light bar
def light_bar():
    L, H, D = STRIP
    hl = L / 2 + STRIP_CLR
    x_back = WALL_X_OUT                          # open back, sits against the chassis wall
    x_strip_back = x_back - WIRE_GAP
    x_strip_front = x_strip_back - (D + STRIP_CLR)
    x_diff_in = x_strip_front - AIR_GAP
    x_front = x_diff_in - DIFFUSER_T
    zs0 = BAR_Z0 + FRAME_T
    zs1 = zs0 + H + 2 * STRIP_CLR
    z_top = zs1 + FRAME_T
    hy = hl + SIDE_T
    body = box(x_front, x_back, -hy, hy, BAR_Z0, z_top)
    # strip pocket + wire space, open at the back
    body -= box(x_strip_front, x_back + 1, -hl, hl, zs0, zs1)
    # LED cells between the strip and the diffuser, with dividers between the LEDs
    cell = LED_PITCH - 0.8
    for i in range(8):
        yc = -L / 2 + LED_PITCH * (i + 0.5)
        body -= box(x_diff_in, x_strip_front + 0.01, yc - cell / 2, yc + cell / 2, zs0 + 1.0, zs1 - 1.0)
    # the strip is a snug fit; fix it with a dab of hot glue or a strip of foam tape behind it
    # hook over the wall top (centre section only)
    wall_t = WALL_X_IN - WALL_X_OUT + FIT
    hx1 = x_back + wall_t + LIP_T
    zb = WALL_TOP + FIT
    bar = box(x_back - 0.01, hx1, -HOOK_HALF, HOOK_HALF, zb, zb + HOOK_T)
    lip = box(x_back + wall_t, hx1, -HOOK_HALF, HOOK_HALF, WALL_TOP - LIP_H, zb + 0.01)
    riser = box(x_front, x_back + 0.01, -HOOK_HALF, HOOK_HALF, z_top - 0.01, zb + HOOK_T) if z_top < zb + HOOK_T else None
    body = body + bar + lip
    if riser is not None:
        body = body + riser
    # wire channel: through the lip and bar at the centre, down behind the strip
    c = WIRE_CH / 2
    body -= box(x_back - 0.5, hx1 + 1, -c, c, WALL_TOP - LIP_H - 1, zb + HOOK_T + 1)
    body -= box(x_strip_back, x_back + 1, -c, c, zs0, zb + HOOK_T + 1)
    info = dict(front=x_front, depth=x_back - x_front, z=(BAR_Z0, zb + HOOK_T), half_width=hy, strip_z=(zs0, zs1))
    return body, info

# ---------------------------------------------------------------- build + export
# ---------------------------------------------------------------- camera mount
# Fixed, forward-facing holder for the XIAO ESP32S3 Sense, screwed to the top deck (deck not designed yet).
# Stack measured: 24.1 mm base -> lens front (x, forward), 23.1 mm across incl. USB-C (y), 18 mm tall (z).
# The stack stands on edge with the lens pressed against the front wall; a floor ridge stops it sliding back
# and small lips on the side walls hold it down. USB-C slots on both sides, so it can go in either way round.
CAM_X, CAM_Y, CAM_Z = 24.1, 23.1, 18.0
CAM_CLR = 0.3
CAM_WALL = 1.6
CAM_FLOOR = 2.0
CAM_OVERHANG = 5.0                     # pod front sticks out this far past the deck's front edge
CAM_WIRE_GAP = 8.5 + CAM_OVERHANG + 0.4  # bay behind the board (switch, wires); back wall stays put, front moved forward
# Power switch: mini slide switch with two M2 holes 18.5 mm apart, on the BACK wall of the mount, lying on
# its side with the slide lever facing the rear of the robot. Its body goes in through a window in the
# back wall into the bay behind the camera board; its mounting plate sits on the outside of the wall and
# 2x M2 screws go through the wall into the switch's threaded holes.
SW_HOLE_PITCH = 18.8                    # measured 18.5; 18.8 lines up with the real switch
SW_HOLE_D = 2.5                        # M2 clearance: the switch's own threaded holes act as the nuts
SW_WINDOW = (12.5, 7.0)                # opening for the switch body: width (across the robot), height
SW_Z = 15.0                            # switch centre height above the mount's base (above the battery)
CAM_WIN = (16.0, 14.0)                 # lens window (y, z), centred on the stack; widen if your lens is off-centre
CAM_USB_SLOT = (9.0, 13.0)             # side slot (x length from the board's back face, z height)
CAM_SCREW_D = 2.7                      # M2.5 clearance, two screws through the flanges into the deck
CAM_SCREW_Y = 16.8                     # screw holes at y = +/- this
CAM_SCREW_DECK_X = -24.3               # screw holes' x on the deck (robot frame); fixed so the printed deck still fits
CAM_LIP = 0.0                          # snap lips at the top of the side walls: removed (the stack wouldn't go in)
CAM_EXTRA_Y = 0.2                      # extra width between the side walls (opening is 1.4 mm wider than with the lips)

CAM_SIDE_WALL = 2.5                    # side walls: thicker than CAM_WALL so the big front fillet keeps 1.2 mm of wall
CAM_R_FRONT = CAM_OVERHANG             # front corner fillet: the curve starts right at the deck's front edge
CAM_R_BACK = 2.0                       # smaller at the back so the switch plate has a flat wall to sit on
CAM_TOP_R = 1.2                        # rounded top edge all round
CAM_FL_R = 3.2                         # flange corner radius
CAM_FL_CH = 0.6                        # chamfer on the flange top edge

def _plan_rr(x0, x1, y0, y1, rf, rb, seg=64):
    """Rounded rectangle in x-y, front corners (x0) radius rf, back corners (x1) radius rb."""
    def c(x, y, r):
        if r <= 0.01:
            return CrossSection.square([0.02, 0.02]).translate([x - 0.01, y - 0.01])
        return CrossSection.circle(r, seg).translate([x, y])
    return CrossSection.batch_hull([c(x0 + rf, y0 + rf, rf), c(x0 + rf, y1 - rf, rf),
                                    c(x1 - rb, y0 + rb, rb), c(x1 - rb, y1 - rb, rb)])

def _rounded_block(x0, x1, y0, y1, z0, z1, rf, rb, top_r=0.0, top_chamfer=0.0, steps=8):
    """Block with rounded vertical corners and a rounded (top_r) or chamfered top edge."""
    if top_r <= 0 and top_chamfer <= 0:
        return Manifold.extrude(_plan_rr(x0, x1, y0, y1, rf, rb), z1 - z0).translate([0, 0, z0])
    e = top_r if top_r > 0 else top_chamfer
    parts = [Manifold.extrude(_plan_rr(x0, x1, y0, y1, rf, rb), z1 - z0 - e).translate([0, 0, z0])]
    angles = [math.pi / 2 * k / steps for k in range(1, steps + 1)] if top_r > 0 else [None]
    for t in angles:
        if t is None:
            inset, dz = top_chamfer, top_chamfer
        else:
            inset, dz = e * (1 - math.cos(t)), e * math.sin(t)
        sec = _plan_rr(x0 + inset, x1 - inset, y0 + inset, y1 - inset,
                       max(rf - inset, 0.0), max(rb - inset, 0.0))
        parts.append(Manifold.extrude(sec, 0.01).translate([0, 0, z1 - e + dz - 0.01]))
    return Manifold.batch_hull(parts)

def _slot_y(x0, x1, z0, z1, y0, y1, r):
    """Through-slot along y with a rounded-rectangle outline in x-z."""
    r = min(r, (x1 - x0) / 2 - 0.001, (z1 - z0) / 2 - 0.001)
    cs = CrossSection.batch_hull([CrossSection.circle(r, 32).translate([x, z])
                                  for x in (x0 + r, x1 - r) for z in (z0 + r, z1 - r)])
    m = Manifold.extrude(cs, y1 - y0)                       # along w; (u, v, w) -> (x=u, y=-w, z=v)
    return m.transform([[1, 0, 0, 0], [0, 0, -1, y1], [0, 1, 0, 0]])

def camera_mount():
    """Built with the base on z = 0 and the lens facing -x (robot front). Returns (mount, info)."""
    ix = CAM_X + 2 * CAM_CLR + CAM_WIRE_GAP
    iy = CAM_Y + 2 * CAM_CLR + CAM_EXTRA_Y
    iz = CAM_Z + CAM_CLR
    x0 = 0.0                                   # outer front face
    xi0, xi1 = x0 + CAM_WALL, x0 + CAM_WALL + ix
    x1 = xi1 + CAM_WALL
    hy = iy / 2 + CAM_SIDE_WALL
    z1 = CAM_FLOOR + iz + 1.2                 # walls rise 1.2 above the stack for the snap lips
    # rounded shell: big radius on the front corners, rounded top edge
    body = _rounded_block(x0, x1, -hy, hy, 0, z1, CAM_R_FRONT, CAM_R_BACK, top_r=CAM_TOP_R)
    pocket = _rounded_block(xi0, xi1, -iy / 2, iy / 2, CAM_FLOOR, z1 + 1, 1.0, max(CAM_R_BACK - CAM_WALL, 0.0))
    body -= pocket                                                     # open top
    # flanges for the deck screws: rounded corners, chamfered top edge
    xm = CAM_SCREW_DECK_X - CAM_DECK_X0      # screw holes stay where the deck has them
    fl = _rounded_block(xm - 12.2, xm + 12.2, -CAM_SCREW_Y - 3.2, CAM_SCREW_Y + 3.2, 0, CAM_FLOOR,
                        CAM_FL_R, CAM_FL_R, top_chamfer=CAM_FL_CH)
    for sgn in (-1, 1):
        fl -= cyl(xm, sgn * CAM_SCREW_Y, -1, CAM_FLOOR + 1, CAM_SCREW_D)
    body = body + (fl - pocket)
    # lens window in the front wall, rounded corners
    wy, wz = CAM_WIN
    zc = CAM_FLOOR + CAM_Z / 2
    body -= _rounded_rect_x(-wy / 2, wy / 2, zc - wz / 2, zc + wz / 2, 2.5, x0 - 1, xi0 + 1)
    # board back face position; floor ridge just behind it (leaves the wire gap clear above the ridge)
    xb = xi0 + CAM_CLR + CAM_X
    body = body + box(xb + CAM_CLR, xb + CAM_CLR + 1.2, -iy / 2 + 0.01, iy / 2 - 0.01, CAM_FLOOR - 0.01, CAM_FLOOR + 1.5)
    # USB-C slots in both side walls, around the back (XIAO) board; rounded vent slots toward the front
    sl, sz = CAM_USB_SLOT
    for sgn in (-1, 1):
        ya, yb = (iy / 2 - 1, hy + 1) if sgn > 0 else (-hy - 1, -iy / 2 + 1)
        body -= _slot_y(xb - sl + 1.0, xb + 1.0, zc - sz / 2, zc + sz / 2, ya, yb, 2.0)
        for k in range(3):
            xv = xi0 + 3 + k * 3.2
            body -= _slot_y(xv, xv + 1.6, CAM_FLOOR + 3, z1 - 3, ya, yb, 0.8)
    # back wall: opening low down for the wires, window and screw holes for the power switch
    # (no bosses: the switch body acts as the nut, and the bay needs the room)
    body -= _rounded_rect_x(-iy / 2 + 3.0, iy / 2 - 3.0, CAM_FLOOR + 1.5, CAM_FLOOR + 6.5, 1.5, xi1 - 1, x1 + 1)
    sy = SW_HOLE_PITCH / 2
    for sgn in (-1, 1):
        body = body - cyl_x(sgn * sy, SW_Z, xi1 - 1, x1 + 1, SW_HOLE_D)
    ww, wh = SW_WINDOW
    body -= _rounded_rect_x(-ww / 2, ww / 2, SW_Z - wh / 2, SW_Z + wh / 2, 1.0, xi1 - 1, x1 + 1)
    # snap lips along the top inside edges of the side walls (if CAM_LIP > 0)
    for sgn in ((-1, 1) if CAM_LIP > 0 else ()):
        ya, yb = (iy / 2 - CAM_LIP, iy / 2 + 0.01) if sgn > 0 else (-iy / 2 - 0.01, -iy / 2 + CAM_LIP)
        body = body + box(xi0 + 2, xi1 - 2, ya, yb, z1 - 1.2, z1)
    info = dict(length=x1 - x0, width=2 * (CAM_SCREW_Y + 3.2), height=z1, lens_z=zc,
                screw_x=xm, screw_y=CAM_SCREW_Y, board_back_x=xb, bay=(xb + CAM_CLR + 1.2, xi1))
    return body, info

# ---------------------------------------------------------------- camera mount lid
LID_T = 1.6                            # top thickness
LID_CLR = 0.2                          # gap between the skirt and the mount's outside
LID_SKIRT_T, LID_SKIRT_H = 1.2, 2.5    # skirt round the top of the walls (sides and front; open at the back)
LID_ARM_W, LID_ARM_T = 3.0, 1.2        # snap arm on each side: width (along the robot), thickness
LID_ARM_EXTRA = 0.2                    # arms 0.2 mm longer than first printed: snug, and the catch clears the slot edge
LID_ARM_X = (20.5, 23.5)               # arm position along the mount: on the straight part of the USB-C slot (x 20..25)
LID_CATCH = 0.6                        # how far the catch reaches into the slot
LID_SLIT = 0.6                         # slits either side of each arm so it can flex
# Greek letter Phi inlaid flush in the top, printed in a second colour (AMS)
PHI_DEPTH = LID_T                      # inlay goes through the whole top, so it starts on the first layer
PHI_BAR = (21.0, 2.4)                  # upright stroke: length (along the robot), width
PHI_RING = (15.0, 11.0, 2.2)           # the O: across the robot, along the robot, stroke

def camera_lid(cinfo):
    """Cap for the camera mount, built in the mount's frame (sits on the walls). Returns (lid, print_lid)."""
    x1 = cinfo['length']
    z1 = cinfo['height']
    hy = (CAM_Y + 2 * CAM_CLR + CAM_EXTRA_Y) / 2 + CAM_SIDE_WALL
    zt = z1 + LID_T
    # top: the mount's outline grown by the skirt, rounded top edge
    g = LID_CLR + LID_SKIRT_T
    top = _rounded_block(-g, x1 + g, -hy - g, hy + g, z1, zt, CAM_R_FRONT + g, CAM_R_BACK + g, top_r=1.0)
    # skirt: outer ring minus the mount's outline plus clearance; cut away along the back wall (switch plate)
    zs = z1 - LID_SKIRT_H
    outer = _rounded_block(-g, x1 + g, -hy - g, hy + g, zs, z1 + 0.01, CAM_R_FRONT + g, CAM_R_BACK + g)
    inner = _rounded_block(-LID_CLR, x1 + LID_CLR, -hy - LID_CLR, hy + LID_CLR, zs - 1, z1 + 0.02,
                           CAM_R_FRONT + LID_CLR, CAM_R_BACK + LID_CLR)
    skirt = (outer - inner) - box(x1 - CAM_R_BACK - 0.5, x1 + g + 1, -hy - g - 1, hy + g + 1, zs - 1, z1 + 0.02)
    lid = top + skirt
    # Phi in the middle of the top, upright stroke along the robot (it's symmetrical, so it reads from either end)
    bl, bw = PHI_BAR
    ra, rb, rs = PHI_RING
    xc = x1 / 2
    def ellipse(a, b):                                       # a across (y), b along (x)
        return CrossSection.circle(1.0, 96).scale([b / 2, a / 2])
    ring = ellipse(ra, rb) - ellipse(ra - 2 * rs, rb - 2 * rs)
    bar = CrossSection.square([bl, bw]).translate([-bl / 2, -bw / 2])
    phi2d = (ring + bar).translate([xc, 0])
    phi = Manifold.extrude(phi2d, PHI_DEPTH + 0.02).translate([0, 0, zt - PHI_DEPTH - 0.01])
    lid = lid - phi
    # snap arms: run down the outside of each side wall to the USB-C slot; the catch hooks under the slot's top edge
    sl, sz = CAM_USB_SLOT
    slot_top = cinfo['lens_z'] + sz / 2
    ax0, ax1 = LID_ARM_X
    ztop_catch = slot_top - 0.2 - LID_ARM_EXTRA
    zc0 = ztop_catch - 1.6                                   # catch height 1.6 (0.4 flat + 1.2 lead-in)
    yi = hy + LID_CLR                                         # inner face of the arm
    for sgn in (-1, 1):
        # slits in the skirt either side of the arm, so the arm flexes from the top
        for xa, xb in ((ax0 - LID_SLIT, ax0), (ax1, ax1 + LID_SLIT)):
            y0, y1 = sorted((sgn * (yi - 0.5), sgn * (hy + g + 1)))
            lid -= box(xa, xb, y0, y1, zs - 1, z1 - 0.01)
        y0, y1 = sorted((sgn * yi, sgn * (yi + LID_ARM_T)))
        arm = box(ax0, ax1, y0, y1, zc0, z1 + 0.01)
        # catch: wedge, full depth at the top (hooks under the slot edge), sloping out to nothing at the bottom
        cs = CrossSection([[0.0, ztop_catch], [-LID_CATCH, ztop_catch], [-LID_CATCH, ztop_catch - 0.4], [0.0, zc0]])
        wedge = Manifold.extrude(cs, ax1 - ax0)               # (u, v, w): u = inward depth, v = z, w = x
        # map (u, v, w) -> (x = ax0 + w, y = sgn * (yi + u) , z = v); keep det = +1
        if sgn > 0:
            wedge = wedge.transform([[0, 0, 1, ax0], [1, 0, 0, yi], [0, 1, 0, 0]])
        else:
            wedge = wedge.transform([[0, 0, 1, ax0], [-1, 0, 0, -yi], [0, -1, 0, 0]])
            wedge = wedge.mirror([0, 0, 1])                   # undo the z flip from keeping det = +1
        lid = lid + arm + wedge
    # print upside down: top on the bed, arms pointing up
    flip = lambda m: m.mirror([0, 0, 1]).translate([0, 0, zt])
    phi = phi ^ Manifold.extrude(phi2d, PHI_DEPTH).translate([0, 0, zt - PHI_DEPTH])   # exactly fills the pocket
    return lid, flip(lid), phi, flip(phi)


# ---------------------------------------------------------------- NP-BX1 battery holder
# Camera battery (Sony NP-BX1 type, 3.6 V 1240 mAh) on the top deck. The battery lies flat, label up,
# contact end against the front wall. Two M2.5 socket-head screws go through the front wall (captive nuts
# dropped into slots from the top) and press on the battery's + and - contacts; tighten them after the
# battery is in. Fit: slide the contact end under the front lip, then press the back end down past the
# back ledge. Lift it out by the back end (the walls are low there, and there's a gap in the ledge).
NP_W, NP_H = 29.2, 8.5        # battery width and thickness (measured)
NP_LEN = 43.2                 # front wall inner face -> back ledge (measured)
NP_EDGE_R = 2.5               # inner corner radius; keep at or below the battery's own edge radius
NP_CLR = 0.3                  # side and top clearance
NP_FLOOR = 2.4
NP_WALL = 1.6                 # side walls
NP_FRONT = 6.0                # front wall (holds the nuts)
NP_LIP = (5.0, 1.2)           # partial top over the front of the battery: (length, thickness); 10 held too tight
NP_LEDGE = (2.0, 1.8, 10.0)   # back ledge: (length, height above floor, centre gap for a fingernail)
# Contact centres measured from the battery edge nearest contact 1 (confirmed with calipers),
# with the battery label up and contacts facing the front wall, contact 1 is on the LEFT seen from the front.
NP_CONTACTS = {'+': 5.4, '-': 15.2}
NP_CONTACT_Z = 2.4            # contact centre height above the battery's bottom face (measured)
NP_SCREW_D = 2.7              # M2.5 clearance
NP_NUT = (5.0, 2.2)           # M2.5 nut: across flats, thickness (pocket gets clearance)
NP_MOUNT_D = 2.7              # two M2.5 countersunk screws through the floor into the deck
NP_CSK_D = 5.2

def _rounded_rect_x(y0, y1, z0, z1, r, x0, x1, round_bottom=True, round_top=True):
    """Prism along x with a rounded-rectangle cross-section in y-z."""
    from manifold3d import CrossSection, Manifold
    pts = []
    def corner(yc, zc, rounded):
        if rounded:
            return CrossSection.circle(r, 48).translate([yc, zc])
        return CrossSection.square([0.01, 0.01]).translate([yc - 0.005, zc - 0.005])
    cs = CrossSection.batch_hull([
        corner(y0 + r, z0 + r, round_bottom) if round_bottom else corner(y0, z0, False),
        corner(y1 - r, z0 + r, round_bottom) if round_bottom else corner(y1, z0, False),
        corner(y0 + r, z1 - r, round_top) if round_top else corner(y0, z1, False),
        corner(y1 - r, z1 - r, round_top) if round_top else corner(y1, z1, False)])
    # extrude along z, then turn so the extrusion runs along x: (u, v, w) -> (x=w, y=u, z=v)
    m = Manifold.extrude(cs, x1 - x0)
    m = m.transform([[0, 0, 1, x0], [1, 0, 0, 0], [0, 1, 0, 0]])
    return m

def np_holder(mount_holes=True):
    """Built base-down, front wall at x = 0, battery toward +x. Returns (holder, battery_proxy, info)."""
    iw = NP_W + 2 * NP_CLR
    ih = NP_H + NP_CLR
    hy = iw / 2 + NP_WALL
    xi0 = NP_FRONT                         # inner face of front wall
    xl = xi0 + NP_LEN                      # front face of back ledge
    lx, lh, lgap = NP_LEDGE
    x1 = xl + lx
    zf = NP_FLOOR
    lip_l, lip_t = NP_LIP
    z_top = zf + ih + lip_t
    z_low = zf + ih - NP_EDGE_R            # side walls behind the lip stop below the battery's top edge
    body = box(0, x1, -hy, hy, 0, zf)                                    # floor
    body = body + box(0, xi0, -hy, hy, 0, z_top)                         # front wall
    body = body + box(xi0 - 0.01, xi0 + lip_l, -hy, hy, 0, z_top)        # lip block (hollowed below)
    for sgn in (-1, 1):                                                  # side walls
        y0, y1 = (iw / 2 - 0.01, hy) if sgn > 0 else (-hy, -iw / 2 + 0.01)
        body = body + box(xi0, x1, y0, y1, 0, z_low)
    # battery space: rounded corners along the floor everywhere, and under the lip at the top
    body -= _rounded_rect_x(-iw / 2, iw / 2, zf, zf + ih, NP_EDGE_R, xi0, xl, True, True)
    body -= _rounded_rect_x(-iw / 2, iw / 2, zf, zf + ih + 20, NP_EDGE_R, xi0 + lip_l, xl, True, False)
    # floor fillets: the rounded cut above leaves them; make sure the floor is solid under the corners
    # back ledge, with a centre gap and a chamfer on its inner top edge
    for sgn in (-1, 1):
        ya, yb = (lgap / 2, iw / 2) if sgn > 0 else (-iw / 2, -lgap / 2)
        led = box(xl, x1, ya, yb, zf - 0.01, zf + lh)
        led -= box(xl - 1, xl + 0.8, ya - 1, yb + 1, zf + lh - 0.8, zf + lh + 1)   # simple step chamfer
        body = body + led
    # contact screws + captive nut slots (dropped in from the top)
    zc = zf + NP_CONTACT_Z
    bat_edge_y = NP_W / 2                       # battery centred; contact 1 side is +y (left seen from front)
    xn = xi0 / 2
    af, nt = NP_NUT
    import math
    nut_r = (af + 0.3) / math.sqrt(3)           # corner radius of the hex pocket
    screws = {}
    for name, d in NP_CONTACTS.items():
        yc = bat_edge_y - d
        screws[name] = yc
        body -= cyl_x(yc, zc, -1, xi0 + 1, NP_SCREW_D)
        # hex pocket (flats vertical, so the nut can't spin) running up to the top of the wall
        hexp = hex_prism_x(yc, zc, xn - (nt + 0.3) / 2, xn + (nt + 0.3) / 2, nut_r)
        body -= hexp
        body -= box(xn - (nt + 0.3) / 2, xn + (nt + 0.3) / 2, yc - (af + 0.3) / 2, yc + (af + 0.3) / 2, zc, z_top + 1)
        # polarity mark engraved on top of the front wall: '+' (cross) or '-' (bar across the wall)
        mz, xm = z_top - 0.6, xn + (nt + 0.3) / 2 + 1.5
        body -= box(xm - 0.4, xm + 0.4, yc - 1.8, yc + 1.8, mz, z_top + 1)
        if name == '+':
            body -= box(xm - 1.8, xm + 1.8, yc - 0.4, yc + 0.4, mz, z_top + 1)
    # mounting holes through the floor (countersunk from the top so the battery sits flat)
    for xm in ((xi0 + 12.0, xi0 + NP_LEN - 10.0) if mount_holes else ()):
        body -= cyl(xm, 0, -1, zf + 1, NP_MOUNT_D)
        body -= cone(xm, 0, zf - (NP_CSK_D - NP_MOUNT_D) / 2 - 0.01, zf + 0.01, NP_MOUNT_D, NP_CSK_D)
    bat = _rounded_rect_x(-NP_W / 2, NP_W / 2, zf, zf + NP_H, 3.5, xi0 + 0.05, xi0 + NP_LEN - 0.05)
    info = dict(length=x1, width=2 * hy, height=z_top, screw_z=zc,
                screw_plus_y=screws['+'], screw_minus_y=screws['-'], screw_gap=abs(screws['+'] - screws['-']))
    return body, bat, info

# ---------------------------------------------------------------- top deck
# Flat plate on four M2.5 standoffs that replace the Inventor's corner screws. The Inventor is mounted
# turned round (USB / battery / audio plugs at the rear, Qw/ST sockets at the front). The deck carries
# the NP-BX1 holder (built in, lying across the deck, contacts on the +y side), the camera mount (screwed
# on at the front) and the VL53L5CX sensor bracket (screwed underneath the front edge).
STANDOFF = 22.0                      # standoff height above the Inventor board
INVENTOR_T = 1.6
DECK_Z0 = POST_TOP + INVENTOR_T + STANDOFF   # deck underside height on the robot
DECK_T = NP_FLOOR                    # plate thickness (same as the battery holder floor)
DECK_X = (-42.9, 33.0)               # front edge flush with the front panel / light bar
DECK_HY = 28.0
DECK_HOLE_D = 2.8                    # M2.5 clearance for the screws into the standoffs
NP_DECK_X = (-5.6, 27.4)             # battery holder footprint along the robot (33 mm wide)
CAM_DECK_X0 = -42.9 - CAM_OVERHANG   # camera mount front face, CAM_OVERHANG ahead of the deck / panel front
BRACKET_SCREWS = [(-38.2, -17.0), (-38.2, 17.0)]   # countersunk M2.5 screws, deck -> front panel flange
CSK_D = 5.2                          # countersink for M2.5 flat-head screws
# Slots for the camera board's serial wires, one each side (symmetry), beside the camera mount's flanges
# and next to its USB-C side slots, so the wires can drop straight down to the Inventor's GPIO header.
# Big enough to pass a Dupont plug. (x from, x to, y inner edge, y outer edge)
DECK_WIRE_SLOT = (-24.0, -14.0, 21.2, 25.2)

def deck_plate(z0=0.0):
    """Top deck with the battery holder built in. Built with its underside at z = z0 (robot x/y frame).
    Returns (deck, info)."""
    x0, x1 = DECK_X
    deck = box(x0, x1, -DECK_HY, DECK_HY, z0, z0 + DECK_T)
    # battery holder: its x (front wall -> back ledge) runs toward -y, its y runs along robot x
    hold, _, hinfo = np_holder(mount_holes=False)
    L = hinfo['length']
    xc = (NP_DECK_X[0] + NP_DECK_X[1]) / 2
    # (x_l, y_l, z) -> (x = xc + y_l, y = L/2 - x_l, z = z0 + z)
    hold = hold.transform([[0, 1, 0, xc], [-1, 0, 0, L / 2], [0, 0, 1, z0]])
    deck = deck + hold
    # standoff screw holes
    for (hx, hy) in POST_HOLES:
        deck -= cyl(hx, hy, z0 - 1, z0 + 20, DECK_HOLE_D)
    # camera mount screws (M2.5, nut underneath)
    _, cinfo = camera_mount()
    cam_screws = [(CAM_DECK_X0 + cinfo['screw_x'], s * cinfo['screw_y']) for s in (-1, 1)]
    for (cx, cy) in cam_screws:
        deck -= cyl(cx, cy, z0 - 1, z0 + DECK_T + 1, CAM_SCREW_D)
    # sensor bracket screws, countersunk from the top (heads flush; fit them before the camera mount)
    for (bx, by) in BRACKET_SCREWS:
        deck -= cyl(bx, by, z0 - 1, z0 + DECK_T + 1, DECK_HOLE_D)
        deck -= cone(bx, by, z0 + DECK_T - (CSK_D - DECK_HOLE_D) / 2, z0 + DECK_T + 0.01, DECK_HOLE_D, CSK_D)
    # serial wire slots, rounded ends, both sides
    sx0, sx1, sy0, sy1 = DECK_WIRE_SLOT
    r = (sy1 - sy0) / 2
    for sgn in (-1, 1):
        yc = sgn * (sy0 + sy1) / 2
        slot = CrossSection.batch_hull([CrossSection.circle(r, 32).translate([sx0 + r, yc]),
                                        CrossSection.circle(r, 32).translate([sx1 - r, yc])])
        deck -= Manifold.extrude(slot, DECK_T + 2).translate([0, 0, z0 - 1])
    info = dict(size=(x1 - x0, 2 * DECK_HY), holder_x=NP_DECK_X, holder_len=L,
                cam_screws=cam_screws, contacts_side='+y', deck_z0=z0)
    return deck, info

# ---------------------------------------------------------------- VL53L5CX front panel
# A flat front for the robot, flush with the light bar's front face, from just above the light bar up to
# the underside of the top deck. Narrower between the chassis corner tabs, full light-bar width above them.
# The Pimoroni VL53L5CX breakout (about 19 x 22 mm, M2.5 holes 13.5 mm apart near the sensor edge) sits
# behind the panel UPSIDE DOWN, its sensor looking out through a window that widens toward the front so it
# doesn't cut into the sensor's view. Held by 2x M2.5 countersunk screws from the front, nuts behind the board.
SEN_W, SEN_H, SEN_T = 19.0, 22.0, 1.6
SEN_HOLE_PITCH, SEN_HOLE_EDGE = 13.5, 2.0       # hole spacing, hole centre to the sensor edge
SEN_CHIP = (6.4, 3.0, 1.5)                      # sensor package: width, height, thickness
SEN_WINDOW_Z = 32.0                             # sensor height above the floor (robot z)
SEN_FOV_HALF = 35.0                             # window flare, a little over the sensor's diagonal half-angle
PANEL_FRONT_X = -42.9                           # flush with the light bar front
PANEL_T = 2.5
PANEL_Z0 = 24.2                                 # just above the light bar (its top is at 23.8)
PANEL_HY_LOW, PANEL_HY_HIGH = 20.5, 26.75       # between the corner tabs / full light-bar width
PANEL_STEP_Z = 32.5                             # above the corner tabs (they reach about 32)
PANEL_FLANGE = (5.4, 4.0)                       # flange under the deck: depth behind the panel, thickness
# Eyes printed into the panel's front face (multi-colour with the AMS): white 10 mm discs with black pupils.
# The panel prints front face down, so the eyes are in the first layers and come out flush.
EYE_D, PUPIL_D = 10.0, 4.5
EYE_Y, EYE_Z = 11.0, 46.0                       # eye centres: +/- y, height above the floor
PUPIL_DROP = 0.8                                # pupils sit a little low: a friendlier look
EYE_DEPTH = 0.8                                 # four 0.2 mm layers of white

def sensor_panel(z_deck):
    """Front panel + sensor proxy in robot coordinates (deck underside at z_deck). Returns (panel, sensor, info)."""
    x0, x1 = PANEL_FRONT_X, PANEL_FRONT_X + PANEL_T
    pnl = box(x0, x1, -PANEL_HY_LOW, PANEL_HY_LOW, PANEL_Z0, z_deck)
    pnl = pnl + box(x0, x1, -PANEL_HY_HIGH, PANEL_HY_HIGH, PANEL_STEP_Z, z_deck)
    fd, ft = PANEL_FLANGE
    pnl = pnl + box(x1 - 0.01, x1 + fd, -PANEL_HY_HIGH, PANEL_HY_HIGH, z_deck - ft, z_deck)
    for (bx, by) in BRACKET_SCREWS:                                   # M2.5 self-tapping from the deck
        pnl = pnl - cyl(bx, by, z_deck - ft - 1, z_deck + 1, 2.2)
    # sensor window: chip-sized at the back, flared toward the front
    cw, chh, ct = SEN_CHIP
    zc = SEN_WINDOW_Z
    wb, hb = cw + 1.0, chh + 1.0
    grow = 2 * PANEL_T * math.tan(math.radians(SEN_FOV_HALF))
    win = Manifold.extrude(CrossSection.square([wb + grow, hb + grow], center=True), PANEL_T + 0.02, 0, 0,
                           [wb / (wb + grow), hb / (hb + grow)])
    win = win.transform([[0, 0, 1, x0 - 0.01], [1, 0, 0, 0], [0, 1, 0, zc]])     # wide at the front face
    pnl = pnl - win
    # board mounting: holes on the hole line (board upside down: holes level with the sensor)
    hy = SEN_HOLE_PITCH / 2
    for sgn in (-1, 1):
        pnl = pnl - cyl_x(sgn * hy, zc, x0 - 1, x1 + 1, 2.8)
        pnl = pnl - cone_x(sgn * hy, zc, x0 - 0.01, x0 + 1.2, CSK_D, 2.8)
    pnl = pnl - panel_eyes()                     # recesses for the white eye discs (pupils stay black)
    sensor = box(x1, x1 + SEN_T, -SEN_W / 2, SEN_W / 2, zc - SEN_HOLE_EDGE, zc - SEN_HOLE_EDGE + SEN_H)
    info = dict(window_z=zc, front_x=x0, top_of_board_z=zc - SEN_HOLE_EDGE + SEN_H, size_z=z_deck - PANEL_Z0)
    return pnl, sensor, info

def panel_eyes():
    """The white parts of the eyes (discs minus pupils), in robot coordinates, flush with the panel front."""
    x0 = PANEL_FRONT_X
    eyes = None
    for sgn in (-1, 1):
        e = cyl_x(sgn * EYE_Y, EYE_Z, x0, x0 + EYE_DEPTH, EYE_D, 64)
        e = e - cyl_x(sgn * EYE_Y, EYE_Z - PUPIL_DROP, x0 - 1, x0 + EYE_DEPTH + 1, PUPIL_D, 48)
        eyes = e if eyes is None else eyes + e
    return eyes

def panel_print(pnl, ref=None):
    """Turn the panel (or a part of it, placed relative to `ref`) so the flat front face lies on the bed."""
    turn = [[0, 0, -1, 0], [0, 1, 0, 0], [1, 0, 0, 0]]
    t = pnl.transform(turn)
    bb = (ref.transform(turn) if ref is not None else t).bounding_box()
    return t.translate([-bb[0], -bb[1], -bb[2]])

def build():
    return battery_tray(), light_bar()

if __name__ == '__main__':
    os.makedirs('stl', exist_ok=True)
    tray, (bar, info) = build()
    tt = to_trimesh(tray); tt.apply_translation([0, 0, -tt.bounds[0][2]])
    bt = to_trimesh(bar)                  # print on its side: hook profile needs no supports
    bt.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [1, 0, 0]))
    bt.apply_translation(-bt.bounds[0])
    npb, _, npinfo = np_holder()
    deck, dinfo = deck_plate()
    print('top deck', dinfo)
    pnl, _, sinfo = sensor_panel(DECK_Z0)
    print('front panel', {k: round(v, 1) for k, v in sinfo.items()}, 'deck underside z', DECK_Z0)
    print('NP-BX1 holder', {k: round(v, 1) for k, v in npinfo.items()})
    cam, cinfo = camera_mount()
    ct = to_trimesh(cam)                  # print as exported: base down, no supports
    _, lid_p, _, phi_p = camera_lid(cinfo)
    for name, m in [('battery_tray', tt), ('light_bar', bt), ('camera_mount', ct), ('camera_lid', to_trimesh(lid_p)),
                    ('camera_lid_phi', to_trimesh(phi_p)), ('np_bx1_holder', to_trimesh(npb)), ('top_deck', to_trimesh(deck)), ('front_panel', to_trimesh(panel_print(pnl))),
                    ('front_panel_eyes', to_trimesh(panel_print(panel_eyes(), ref=pnl)))]:
        assert m.is_watertight, name
        m.export(f'stl/{name}.stl')
        print(name, 'size', m.extents.round(1), 'mm')
    print('camera mount', {k: (round(v, 1) if isinstance(v, float) else v) for k, v in cinfo.items()})
    print('light bar sticks out', round(info['depth'], 1), 'mm in front of the chassis wall;', info)
