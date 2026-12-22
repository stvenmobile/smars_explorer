"""
smars_explorer hardware: battery tray + front light bar
for the SMARS Inventor chassis (chassis design by Kevin McAleer, SMARS by Kevin Thomas).

These parts are original designs; only the mounting positions were measured to fit
the SMARS Inventor chassis. Requires: pip install manifold3d trimesh numpy

All dimensions in mm. Robot frame: x = forward is NEGATIVE x (front wall at x=-35),
y = left/right, z = up from the chassis floor.
Run:  python make_parts.py      -> writes STL files in ./stl/
"""
import os
import numpy as np
import trimesh
from manifold3d import Manifold, Mesh

# ---------------------------------------------------------------- parameters
# Chassis interface (measured from the SMARS Inventor chassis)
TRAY_X, TRAY_Y = 66.0, 54.0          # tray plate footprint, centred on chassis
TRAY_Z0 = 12.0                       # plate sits on chassis ribs at this height
PLATE_T = 2.4                        # plate thickness
CHASSIS_SCREWS = [(18.0, 13.75), (-18.0, -13.75)]  # M2 tray screws into chassis
SCREW_D = 2.2                        # clearance hole for M2
CBORE_D, CBORE_H = 4.4, 1.5          # counterbore so screw heads sit flush (cells lie on top)
POST = 5.4                           # Inventor support post (square)
POST_TOP = 31.5                      # Inventor underside height
POST_HOLES = [(sx*30.3, sy*23.3) for sx in (-1, 1) for sy in (-1, 1)]
POST_HOLE_D = 2.0                    # pilot for M2.5 self-tapping into post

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
    tray = tray + box(rx0, rx1, ry0, ry1, z1 - 0.01, POST_TOP)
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
CAM_WIRE_GAP = 3.0                     # behind the board: wires, solder joints, a thin heatsink
CAM_WIN = (16.0, 14.0)                 # lens window (y, z), centred on the stack; widen if your lens is off-centre
CAM_USB_SLOT = (9.0, 13.0)             # side slot (x length from the board's back face, z height)
CAM_SCREW_D = 2.7                      # M2.5 clearance, two screws through the flanges into the deck
CAM_SCREW_Y = 16.8                     # screw holes at y = +/- this, mid-length
CAM_LIP = 0.6                          # snap lip overhang at the top of the side walls

def camera_mount():
    """Built with the base on z = 0 and the lens facing -x (robot front). Returns (mount, info)."""
    ix = CAM_X + 2 * CAM_CLR + CAM_WIRE_GAP
    iy = CAM_Y + 2 * CAM_CLR
    iz = CAM_Z + CAM_CLR
    x0 = 0.0                                   # outer front face
    xi0, xi1 = x0 + CAM_WALL, x0 + CAM_WALL + ix
    x1 = xi1 + CAM_WALL
    hy = iy / 2 + CAM_WALL
    z1 = CAM_FLOOR + iz + 1.2                 # walls rise 1.2 above the stack for the snap lips
    body = box(x0, x1, -hy, hy, 0, z1)
    body -= box(xi0, xi1, -iy / 2, iy / 2, CAM_FLOOR, z1 + 1)          # pocket, open top
    # flanges for the deck screws
    fl = box(x0 + 6, x1 - 6, -CAM_SCREW_Y - 3.2, CAM_SCREW_Y + 3.2, 0, CAM_FLOOR)
    xm = (x0 + x1) / 2
    for sgn in (-1, 1):
        fl -= cyl(xm, sgn * CAM_SCREW_Y, -1, CAM_FLOOR + 1, CAM_SCREW_D)
    body = body + fl
    # lens window in the front wall
    wy, wz = CAM_WIN
    zc = CAM_FLOOR + CAM_Z / 2
    body -= box(x0 - 1, xi0 + 1, -wy / 2, wy / 2, zc - wz / 2, zc + wz / 2)
    # board back face position; floor ridge just behind it (leaves the wire gap clear above the ridge)
    xb = xi0 + CAM_CLR + CAM_X
    body = body + box(xb + CAM_CLR, xb + CAM_CLR + 1.2, -iy / 2 + 0.01, iy / 2 - 0.01, CAM_FLOOR - 0.01, CAM_FLOOR + 1.5)
    # USB-C slots in both side walls, around the back (XIAO) board
    sl, sz = CAM_USB_SLOT
    for sgn in (-1, 1):
        ya, yb = (iy / 2 - 1, hy + 1) if sgn > 0 else (-hy - 1, -iy / 2 + 1)
        body -= box(xb - sl + 1.0, xb + 1.0, ya, yb, zc - sz / 2, zc + sz / 2)
        # vent slots in the side walls toward the front
        for k in range(3):
            xv = xi0 + 3 + k * 3.2
            body -= box(xv, xv + 1.6, ya, yb, CAM_FLOOR + 3, z1 - 3)
    # rear wall: big opening for wires and air
    body -= box(xi1 - 1, x1 + 1, -iy / 2 + 2.5, iy / 2 - 2.5, CAM_FLOOR + 2.0, z1 + 1)
    # snap lips along the top inside edges of the side walls
    for sgn in (-1, 1):
        ya, yb = (iy / 2 - CAM_LIP, iy / 2 + 0.01) if sgn > 0 else (-iy / 2 - 0.01, -iy / 2 + CAM_LIP)
        body = body + box(xi0 + 2, xi1 - 2, ya, yb, z1 - 1.2, z1)
    info = dict(length=x1 - x0, width=2 * (CAM_SCREW_Y + 3.2), height=z1, lens_z=zc,
                screw_x=xm, screw_y=CAM_SCREW_Y, board_back_x=xb)
    return body, info

def build():
    return battery_tray(), light_bar()

if __name__ == '__main__':
    os.makedirs('stl', exist_ok=True)
    tray, (bar, info) = build()
    tt = to_trimesh(tray); tt.apply_translation([0, 0, -tt.bounds[0][2]])
    bt = to_trimesh(bar)                  # print on its side: hook profile needs no supports
    bt.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [1, 0, 0]))
    bt.apply_translation(-bt.bounds[0])
    cam, cinfo = camera_mount()
    ct = to_trimesh(cam)                  # print as exported: base down, no supports
    for name, m in [('battery_tray', tt), ('light_bar', bt), ('camera_mount', ct)]:
        assert m.is_watertight, name
        m.export(f'stl/{name}.stl')
        print(name, 'size', m.extents.round(1), 'mm')
    print('camera mount', {k: round(v, 1) for k, v in cinfo.items()})
    print('light bar sticks out', round(info['depth'], 1), 'mm in front of the chassis wall;', info)
