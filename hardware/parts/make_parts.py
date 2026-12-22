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
BAY_X = 61.7 + 0.8                   # pocket length
BAY_Y = 36.0 + 0.8                   # pocket width
BAY_WALL_T = 0.8
BAY_WALL_H = 9.0                     # retaining wall height above plate
LEAD_GAP = 14.0                      # gap in the end stops for leads (cells' leads exit mid short side)
REAR_LEAD_SLOT = (6.0, 12.0)         # rear-centre slot in plate: robot cell lead down to the LiPo Amigo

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
    z0, z1 = TRAY_Z0, TRAY_Z0 + PLATE_T
    hx, hy = TRAY_X / 2, TRAY_Y / 2
    plate = box(-hx, hx, -hy, hy, z0, z1)
    # cable notches along both long edges (motor/encoder cables pass beside the cells)
    for xc in (-21.0, 0.0, 21.0):
        for s in (-1, 1):
            plate -= box(xc - 4, xc + 4, s * hy - 3.0 if s > 0 else -hy - 1, s * hy + 1 if s > 0 else -hy + 3.0, z0 - 1, z1 + 1)
    # rear-centre slot: the bottom (robot) cell's lead drops through to the LiPo Amigo
    sx_, sy_ = REAR_LEAD_SLOT
    plate -= box(hx - sx_, hx + 1, -sy_ / 2, sy_ / 2, z0 - 1, z1 + 1)
    bx, by = BAY_X / 2, BAY_Y / 2
    # chassis screw holes, counterbored from the top
    for x, y in CHASSIS_SCREWS:
        plate -= cyl(x, y, z0 - 1, z1 + 1, SCREW_D)
        plate -= cyl(x, y, z1 - CBORE_H, z1 + 1, CBORE_D)
    # Inventor posts
    posts = []
    for (hxp, hyp) in POST_HOLES:
        sx, sy = np.sign(hxp), np.sign(hyp)
        x0 = hx - POST if sx > 0 else -hx
        y0 = 26.0 - POST if sy > 0 else -26.0
        p = box(x0, x0 + POST, y0, y0 + POST, z1 - 0.01, POST_TOP)
        p -= cyl(hxp, hyp, z1, POST_TOP + 1, POST_HOLE_D)
        posts.append(p)
    # retaining walls: long sides (stop short of the posts and corners), short-end stops
    wz0, wz1 = z1 - 0.01, z1 + BAY_WALL_H
    walls = []
    side_len = min(BAY_X / 2, 27.6 - 1.0)         # keep clear of the Inventor posts
    end_half = by - 2.0
    for sgn in (-1, 1):
        y0 = by if sgn > 0 else -by - BAY_WALL_T
        walls.append(box(-side_len, side_len, y0, y0 + BAY_WALL_T, wz0, wz1))
    # rear stop: two segments, centre gap for the bottom cell's lead
    xr = min(bx, hx - BAY_WALL_T)
    for sgn in (-1, 1):
        ya, yb = (LEAD_GAP / 2, end_half) if sgn > 0 else (-end_half, -LEAD_GAP / 2)
        walls.append(box(xr, xr + BAY_WALL_T, ya, yb, wz0, wz1))
    # front stop: low, stays under the light bar's hook lip
    xfr = max(-bx - BAY_WALL_T, -hx)
    walls.append(box(xfr, xfr + BAY_WALL_T, -end_half, end_half, wz0, min(wz1, WALL_TOP - LIP_H - 0.5)))
    tray = plate
    for p in posts + walls:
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
def build():
    return battery_tray(), light_bar()

if __name__ == '__main__':
    os.makedirs('stl', exist_ok=True)
    tray, (bar, info) = build()
    tt = to_trimesh(tray); tt.apply_translation([0, 0, -tt.bounds[0][2]])
    bt = to_trimesh(bar)                  # print on its side: hook profile needs no supports
    bt.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [1, 0, 0]))
    bt.apply_translation(-bt.bounds[0])
    for name, m in [('battery_tray', tt), ('light_bar', bt)]:
        assert m.is_watertight, name
        m.export(f'stl/{name}.stl')
        print(name, 'size', m.extents.round(1), 'mm')
    print('light bar sticks out', round(info['depth'], 1), 'mm in front of the chassis wall;', info)
