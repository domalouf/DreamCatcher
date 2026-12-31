"""
DreamCatcher pod: concept enclosure and mask models.

Builds a small two-part plastic pod that holds the PCB and battery, a soft
TPU cradle that is sewn into the sleep mask, and a mask to show it on. The
pod clicks into the cradle (4 magnets + a snap bead) and lifts out for
charging and washing the mask.

Outputs (in ./out):
  pod_top.stl, pod_bottom.stl, pod_window.stl, mask_cradle.stl  - printable parts
  dreamcatcher_concept.glb / .gltf                               - assembly for the viewer (.gltf embeds its buffers)

Run:  pip install manifold3d trimesh numpy && python build_models.py

Frames: pod parts are built in the pod's own frame (mm): X along the pod,
Y across it, Z out of the face (Z=0 is the eye-side face of the pod). The
mask is built with X across the face, Y up, Z out of the face, and the pod
frame is placed on it by the `pod_frame` node in the GLB.
"""

import math
import os

import numpy as np
import trimesh
from manifold3d import CrossSection, JoinType, Manifold, Mesh, triangulate

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
SEG = 48

# ---------------------------------------------------------------- dimensions
L, W, H = 52.0, 30.0, 8.4      # pod outside (without the sensor dome)
R_PLAN, R_EDGE = 5.0, 2.0       # corner radius in plan, edge round-over
WALL, FLOOR, ROOF = 1.4, 1.2, 1.2
SPLIT = 2.6                     # bottom tray / top cap parting line
LIP_H, LIP_T = 1.4, 0.8         # bottom tray lip that keys into the cap

PCB_L, PCB_W, PCB_T = 47.0, 25.4, 1.0
PCB_Z = 1.6                     # PCB underside, resting on ribs

DOME_X = -8.0                   # sensor dome centre (sits over the eye)
DOME_L, DOME_W, DOME_H = 17.0, 9.5, 3.5
WIN_L, WIN_W, WIN_T = 13.0, 6.0, 1.0

MAG_D, MAG_T = 6.0, 2.0         # 6x2 mm N52 disc magnets
MAG_POS = [(sx * 20.5, sy * 9.5) for sx in (-1, 1) for sy in (-1, 1)]

BEAD_Z, BEAD_H, BEAD_D = 4.4, 1.0, 0.5   # snap groove around the cap

CR_WALL, CR_FLOOR, CR_H = 2.2, 2.2, 6.6  # cradle
CR_FLANGE, CR_FLANGE_T = 5.0, 1.0
CLEAR = 0.25

MASK_R = 95.0                   # face curvature
MASK_T = 13.0
EYE_X, EYE_Y = 33.0, 3.0
POD_ANGLE = EYE_X / MASK_R      # radians around the face


# ---------------------------------------------------------------- helpers
def torus(r_major, r_minor):
    circle = CrossSection.circle(r_minor, 24).translate((r_major, 0))
    return circle.revolve(SEG)


def rounded_box(l, w, h, r_plan, r_edge, z0=0.0):
    """Box centred in XY, z0..z0+h, plan corners r_plan, edges rounded r_edge."""
    r_edge = min(r_edge, h / 2 - 1e-3)
    r_plan = max(r_plan, r_edge + 0.01)
    parts = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for z in (z0 + r_edge, z0 + h - r_edge):
                t = torus(r_plan - r_edge, r_edge)
                parts.append(t.translate((sx * (l / 2 - r_plan), sy * (w / 2 - r_plan), z)))
    return Manifold.batch_hull(parts)


def rrect(l, w, r):
    return CrossSection.square((l - 2 * r, w - 2 * r), center=True).offset(r, JoinType.Round, circular_segments=SEG)


def prism(section, z0, z1):
    return section.extrude(z1 - z0).translate((0, 0, z0))


def box(cx, cy, cz, sx, sy, sz):
    return Manifold.cube((sx, sy, sz), center=True).translate((cx, cy, cz))


def stadium(l, w):
    return rrect(l, w, w / 2 - 0.01)


def to_trimesh(m, color):
    mesh = m.to_mesh()
    tm = trimesh.Trimesh(vertices=np.asarray(mesh.vert_properties)[:, :3], faces=np.asarray(mesh.tri_verts), process=True)
    mat = trimesh.visual.material.PBRMaterial(baseColorFactor=color, metallicFactor=0.0, roughnessFactor=0.6,
                                              alphaMode="BLEND" if color[3] < 255 else "OPAQUE", doubleSided=False)
    tm.visual = trimesh.visual.TextureVisuals(material=mat)
    return tm


def save_stl(m, name):
    to_trimesh(m, [200, 200, 200, 255]).export(os.path.join(OUT, name))


# ---------------------------------------------------------------- pod shells
def pod_outer():
    return rounded_box(L, W, H, R_PLAN, R_EDGE)


def pod_cavity():
    return rounded_box(L - 2 * WALL, W - 2 * WALL, H - FLOOR - ROOF, R_PLAN - WALL, 0.6, z0=FLOOR)


def dome_outer():
    d = rounded_box(DOME_L, DOME_W, DOME_H + 1.0, DOME_W / 2 - 0.01, 1.4, z0=-DOME_H)
    return d.translate((DOME_X, 0, 0))


def build_pod():
    shell = pod_outer() + dome_outer()
    # hollow, including the dome
    cavity = pod_cavity() + prism(stadium(DOME_L - 2 * WALL, DOME_W - 2 * WALL), -DOME_H + 1.0, FLOOR + 0.1).translate((DOME_X, 0, 0))
    shell = shell - cavity
    # window aperture in the dome face, with a ledge for the IR window
    shell -= prism(stadium(WIN_L - 1.6, WIN_W - 1.6), -DOME_H - 1, 0).translate((DOME_X, 0, 0))
    shell -= prism(stadium(WIN_L, WIN_W), -DOME_H - 0.01, -DOME_H + WIN_T).translate((DOME_X, 0, 0))
    # magnet bosses + pockets opening to the eye side
    for x, y in MAG_POS:
        shell += prism(CrossSection.circle(MAG_D / 2 + 1.2, SEG), FLOOR - 0.1, MAG_T + 0.4).translate((x, y, 0))
    for x, y in MAG_POS:
        shell -= prism(CrossSection.circle(MAG_D / 2 + 0.1, SEG), -0.01, MAG_T).translate((x, y, 0))
    # PCB support ribs
    for x in (-19, 4, 16):
        shell += box(x, 0, (FLOOR + PCB_Z) / 2, 1.0, W - 2 * WALL, PCB_Z - FLOOR + 0.05)
    # snap groove around the cap for the cradle bead
    groove = rounded_box(L + 2, W + 2, BEAD_H, R_PLAN + 1, 0.01, z0=BEAD_Z) - rounded_box(L - 2 * BEAD_D, W - 2 * BEAD_D, BEAD_H, R_PLAN - BEAD_D, 0.01, z0=BEAD_Z)
    shell -= groove
    # USB-C opening (-X end), top button, charge LED light pipe
    usb_z = PCB_Z + PCB_T + 1.6
    shell -= prism(rrect(3.8, 9.8, 1.6), -3, 3).rotate((0, 90, 0)).translate((-L / 2, 0, usb_z))
    shell -= prism(CrossSection.circle(2.1, SEG), H - 3, H + 1).translate((-9.8, -10.6, 0))
    shell -= prism(CrossSection.circle(0.9, SEG), H - 3, H + 1).translate((-15.0, 11.0, 0))
    # crescent moon relief on the cap
    moon = CrossSection.circle(5.5, SEG) - CrossSection.circle(4.8, SEG).translate((2.6, 1.6))
    shell -= prism(moon, H - 0.45, H + 1).translate((12, 0, 0))

    lower_cut = box(0, 0, (SPLIT - 20) / 2, 200, 200, SPLIT + 20)
    bottom = shell ^ lower_cut
    top = shell - lower_cut
    # tongue: lip on the bottom tray, matching relief inside the cap
    lip_outer = rrect(L - 2 * WALL - 2 * CLEAR, W - 2 * WALL - 2 * CLEAR, R_PLAN - WALL - CLEAR)
    lip_inner = lip_outer.offset(-LIP_T, JoinType.Round, circular_segments=SEG)
    lip = prism(lip_outer - lip_inner, SPLIT - 0.01, SPLIT + LIP_H)
    lip -= box(-L / 2, 0, SPLIT + 2, 8, 11, 6)
    bottom += lip
    # snap bumps on the lip, sockets in the cap wall
    for x in (-15, 15):
        for sy in (-1, 1):
            y = sy * (W / 2 - WALL - CLEAR)
            bump = Manifold.sphere(0.6, 16).scale((3, 1, 1)).translate((x, y, SPLIT + LIP_H - 0.6))
            bottom += bump
            top -= Manifold.sphere(0.7, 16).scale((3, 1, 1)).translate((x, y, SPLIT + LIP_H - 0.6))
    window = prism(stadium(WIN_L - 0.2, WIN_W - 0.2), -DOME_H, -DOME_H + WIN_T - 0.05).translate((DOME_X, 0, 0))
    return top, bottom, window


def build_cradle():
    """Soft TPU cradle, sewn into the mask through its flange."""
    il, iw = L + 2 * CLEAR, W + 2 * CLEAR
    ol, ow = il + 2 * CR_WALL, iw + 2 * CR_WALL
    z0 = -CR_FLOOR
    body = prism(rrect(ol, ow, R_PLAN + CR_WALL), z0, CR_H - 1.2)
    body = body + rounded_box(ol, ow, 2.4, R_PLAN + CR_WALL, 1.1, z0=CR_H - 2.4)
    body -= rounded_box(il, iw, CR_H + 4, R_PLAN + CLEAR, 0.01, z0=0)
    # bead that snaps into the pod groove
    ring_o = rrect(il + 0.2, iw + 0.2, R_PLAN + CLEAR)
    ring_i = rrect(il - 2 * BEAD_D + 0.1, iw - 2 * BEAD_D + 0.1, R_PLAN - BEAD_D)
    body += prism(ring_o - ring_i, BEAD_Z + 0.15, BEAD_Z + BEAD_H - 0.15)
    # flange with stitch holes
    flange = prism(rrect(ol + 2 * CR_FLANGE, ow + 2 * CR_FLANGE, R_PLAN + CR_WALL + CR_FLANGE), z0, z0 + CR_FLANGE_T)
    flange -= prism(rrect(ol - 1, ow - 1, R_PLAN + CR_WALL), z0 - 1, z0 + 2)
    body += flange
    hole = CrossSection.circle(0.6, 12)
    per = 2 * (ol + ow + 2 * CR_FLANGE)
    n = int(per / 3.2)
    for i in range(n):
        t = i / n * per
        hl, hw = (ol + CR_FLANGE) / 2 + 0.0, (ow + CR_FLANGE) / 2
        p = (2 * hl + 2 * hw) * (t / per)
        if p < 2 * hl:
            x, y = -hl + p, -hw
        elif p < 2 * hl + 2 * hw:
            x, y = hl, -hw + (p - 2 * hl)
        else:
            continue
        for sx, sy in ((1, 1), (-1, -1)):
            body -= prism(hole, z0 - 1, z0 + 2).translate((sx * x, sy * y, 0))
    # opening for the sensor dome, magnet pockets, finger notch to lift the pod out
    body -= prism(stadium(DOME_L + 2, DOME_W + 2), z0 - 1, 1).translate((DOME_X, 0, 0))
    for x, y in MAG_POS:
        body -= prism(CrossSection.circle(MAG_D / 2 + 0.1, SEG), -MAG_T, 0.5).translate((x, y, 0))
    body -= Manifold.cylinder(30, 7, 7, SEG, True).rotate((90, 0, 0)).scale((1, 1, 0.8)).translate((14, W / 2 + 15, CR_H + 1.5))
    return body


# ---------------------------------------------------------------- electronics (visual only)
def disc_set(z0, z1, r):
    out = None
    for x, y in MAG_POS:
        d = prism(CrossSection.circle(r, SEG), z0, z1).translate((x, y, 0))
        out = d if out is None else out + d
    return out


def build_electronics():
    top = PCB_Z + PCB_T
    pcb = prism(rrect(PCB_L, PCB_W, 3.0), PCB_Z, top) - disc_set(PCB_Z - 1, top + 1, MAG_D / 2 + 1.5)
    smd = lambda x, y, sx, sy, h=0.5: box(x, y, top + h / 2, sx, sy, h)
    return {
        "pcb": pcb,
        "esp32_module": box(-9.8, 0, top + 1.2, 13.2, 16.6, 2.4),
        "esp32_can": box(-9.8, -1.8, top + 2.5, 11.4, 11.0, 0.2),
        "battery": rounded_box(25.0, 20.0, 4.0, 1.5, 0.8, z0=top + 0.3).translate((10.8, 0, 0)),
        "usb_c": rounded_box(7.4, 9.0, 3.2, 1.5, 0.01, z0=top).translate((-L / 2 + 4.6, 0, 0)),
        "button": smd(-9.8, -10.6, 3.5, 3.5, 2.0),
        "button_cap": prism(CrossSection.circle(1.9, SEG), top + 2.0, H + 0.35).translate((-9.8, -10.6, 0))
        + prism(CrossSection.circle(2.6, SEG), top + 2.0, top + 2.6).translate((-9.8, -10.6, 0)),
        "light_pipe": prism(CrossSection.circle(0.8, SEG), top + 0.6, H).translate((-15.0, 11.0, 0)),
        "charge_led": smd(-15.0, 11.0, 1.6, 0.8, 0.6),
        "ir_sensor": box(DOME_X - 2.2, 0, PCB_Z - 0.85, 3.6, 2.9, 1.7),
        "cue_led_a": box(DOME_X + 2.6, -1.0, PCB_Z - 0.4, 1.6, 0.8, 0.8),
        "cue_led_b": box(DOME_X + 2.6, 1.0, PCB_Z - 0.4, 1.6, 0.8, 0.8),
        "charger_ic": smd(-11.0, 10.5, 2.0, 2.0, 0.8) + smd(-6.5, 10.5, 2.9, 1.6, 1.0),
        "passives": smd(-13.0, 10.5, 1.0, 0.5) + smd(-8.6, 10.5, 1.0, 0.5) + smd(-13.5, -10.6, 1.6, 0.8, 0.8)
        + smd(-6.0, -10.6, 1.0, 0.5) + smd(-4.6, -10.6, 1.0, 0.5) + smd(-17.0, 6.0, 1.0, 0.5),
        "battery_wires": smd(-2.45, 5.0, 1.0, 1.4, 0.8) + smd(-2.45, 7.2, 1.0, 1.4, 0.8),
        "magnets": disc_set(0.02, MAG_T - 0.02, MAG_D / 2),
        "cradle_magnets": disc_set(-MAG_T + 0.02, -0.02, MAG_D / 2),
    }


# ---------------------------------------------------------------- mask (visual only)
def mask_outline(n=220):
    """Sleep mask outline (mm), wide lobes over the eyes with a nose notch."""
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        c, s = math.cos(t), math.sin(t)
        x = 96 * math.copysign(abs(c) ** 0.75, c)
        top = 40 + 4 * (1 - abs(c)) - 6 * c * c
        bottom = 42 + 2 * abs(c)
        y = (top if s > 0 else bottom) * math.copysign(abs(s) ** 0.9, s)
        if s < 0:  # nose notch
            notch = 22 * math.exp(-((x / 20.0) ** 2))
            y += notch
        pts.append((x, y + 2))
    return np.array(pts)


def offset_poly(pts, d):
    n = len(pts)
    out = []
    for i in range(n):
        a, b = pts[i - 1], pts[(i + 1) % n]
        t = b - a
        nrm = np.array([t[1], -t[0]])
        nrm /= np.linalg.norm(nrm)
        out.append(pts[i] - nrm * d)
    return np.array(out)


def pillow_slab(pts, thick, round_back, round_front, rings=10):
    """Lofted slab, z from -thick (back) to 0 (front), with rounded edges."""
    area = 0.5 * np.sum(pts[:, 0] * np.roll(pts[:, 1], -1) - np.roll(pts[:, 0], -1) * pts[:, 1])
    if area < 0:
        pts = pts[::-1]
    layers = []
    for k in range(rings + 1):
        a = math.pi / 2 * k / rings
        layers.append((-thick + round_back * (1 - math.sin(a)), round_back * (1 - math.cos(a))))
    for k in range(rings + 1):
        a = math.pi / 2 * k / rings
        layers.append((-round_front * (1 - math.cos(a)), round_front * (1 - math.sin(a))))
    n = len(pts)
    verts, tris = [], []
    for z, d in layers:
        p = offset_poly(pts, d)
        verts.extend([(x, y, z) for x, y in p])
    for li in range(len(layers) - 1):
        a0, b0 = li * n, (li + 1) * n
        for i in range(n):
            j = (i + 1) % n
            tris.append((a0 + i, a0 + j, b0 + j))
            tris.append((a0 + i, b0 + j, b0 + i))
    # caps
    bottom = offset_poly(pts, round_back)
    top = offset_poly(pts, round_front)
    cap_b = np.asarray(triangulate([bottom.astype(np.float64)]))
    cap_t = np.asarray(triangulate([top.astype(np.float64)]))
    last = (len(layers) - 1) * n
    for a, b, c in cap_b:
        tris.append((a, c, b))
    for a, b, c in cap_t:
        tris.append((last + a, last + b, last + c))
    mesh = Mesh(vert_properties=np.array(verts, dtype=np.float32), tri_verts=np.array(tris, dtype=np.uint32))
    return Manifold(mesh)


def bend(m, r=MASK_R):
    def f(v):
        x, y, z = v
        th = x / r
        rho = r + z
        return (rho * math.sin(th), y, rho * math.cos(th) - r)
    return m.refine_to_length(6.0).warp(f)


def pod_transform():
    th = POD_ANGLE
    seat = -3.0  # cradle floor recessed this far into the mask front
    o = np.array([(MASK_R + seat + CR_FLOOR) * math.sin(th), EYE_Y, (MASK_R + seat + CR_FLOOR) * math.cos(th) - MASK_R])
    c, s = math.cos(th), math.sin(th)
    T = np.eye(4)
    T[:3, :3] = [[c, 0, s], [0, 1, 0], [-s, 0, c]]
    T[:3, 3] = o
    return T


def apply(m, T):
    return m.transform(T[:3, :].tolist())


def build_mask():
    """Contoured foam mask with eye cups and a padded housing that the cradle sews into."""
    slab = pillow_slab(mask_outline(), MASK_T, 4.0, 5.5)
    cups = None
    for sx in (-1, 1):
        cup = Manifold.sphere(1.0, 64).scale((24, 17, 9.0)).translate((sx * EYE_X, EYE_Y, -MASK_T - 1.5))
        cups = cup if cups is None else cups + cup
    slab -= cups
    slab -= Manifold.sphere(1.0, 48).scale((16, 20, 9)).translate((0, -38, -MASK_T))
    slab = bend(slab)
    cups = bend(cups)

    T = pod_transform()
    ol, ow = L + 2 * CLEAR + 2 * CR_WALL, W + 2 * CLEAR + 2 * CR_WALL
    fl, fw = ol + 2 * CR_FLANGE, ow + 2 * CR_FLANGE
    flange_top = -CR_FLOOR + CR_FLANGE_T
    pad = rounded_box(fl + 8, fw + 8, 11.0, R_PLAN + CR_WALL + CR_FLANGE + 4, 3.5, z0=flange_top - 11.0 + 0.8)
    slab = (slab + apply(pad, T)) - cups
    pocket = prism(rrect(ol + 0.4, ow + 0.4, R_PLAN + CR_WALL), -CR_FLOOR - 0.01, 20)
    pocket += prism(rrect(fl + 0.4, fw + 0.4, R_PLAN + CR_WALL + CR_FLANGE), -CR_FLOOR - 0.01, 20)
    tunnel = prism(stadium(DOME_L + 2, DOME_W + 2), -30, 1).translate((DOME_X, 0, 0))
    slab -= apply(pocket + tunnel, T)

    strap = prism(rrect(70, 26, 3), -MASK_T + 3, -MASK_T + 5.5)
    straps = [bend(strap.translate((sx * (96 + 30), 4, 0))) for sx in (-1, 1)]
    return slab, straps


# ---------------------------------------------------------------- main
def main():
    os.makedirs(OUT, exist_ok=True)
    top, bottom, window = build_pod()
    cradle = build_cradle()
    elec = build_electronics()
    mask, straps = build_mask()

    save_stl(top, "pod_top.stl")
    save_stl(bottom, "pod_bottom.stl")
    save_stl(window, "pod_window.stl")
    save_stl(cradle, "mask_cradle.stl")

    colors = {
        "pod_top": [236, 238, 240, 255],
        "pod_bottom": [236, 238, 240, 255],
        "pod_window": [60, 20, 30, 200],
        "mask_cradle": [124, 212, 198, 255],
        "pcb": [24, 58, 78, 255],
        "esp32_module": [32, 36, 44, 255],
        "esp32_can": [190, 194, 200, 255],
        "battery": [208, 178, 92, 255],
        "usb_c": [190, 194, 200, 255],
        "button": [40, 40, 44, 255],
        "button_cap": [255, 111, 97, 255],
        "light_pipe": [255, 230, 200, 230],
        "ir_sensor": [20, 20, 24, 255],
        "cue_led_a": [255, 111, 97, 255],
        "cue_led_b": [255, 111, 97, 255],
        "charge_led": [255, 193, 69, 255],
        "charger_ic": [30, 30, 34, 255],
        "passives": [150, 120, 90, 255],
        "battery_wires": [200, 50, 50, 255],
        "magnets": [170, 175, 185, 255],
        "cradle_magnets": [170, 175, 185, 255],
        "mask": [34, 40, 78, 255],
        "strap": [26, 30, 58, 255],
    }
    scene = trimesh.Scene()
    scene.add_geometry(to_trimesh(mask, colors["mask"]), node_name="mask", geom_name="mask")
    for i, s in enumerate(straps):
        scene.add_geometry(to_trimesh(s, colors["strap"]), node_name=f"strap_{i}", geom_name=f"strap_{i}")
    scene.graph.update(frame_to="pod_frame", frame_from=scene.graph.base_frame, matrix=pod_transform())
    pod_parts = {"pod_top": top, "pod_bottom": bottom, "pod_window": window, "mask_cradle": cradle}
    pod_parts.update(elec)
    for name, m in pod_parts.items():
        scene.add_geometry(to_trimesh(m, colors[name]), node_name=name, geom_name=name, parent_node_name="pod_frame")
    scene.export(os.path.join(OUT, "dreamcatcher_concept.glb"))
    # same assembly as one self-contained JSON file (what the viewer page loads)
    gltf = trimesh.exchange.gltf.export_gltf(scene, embed_buffers=True)
    with open(os.path.join(OUT, "dreamcatcher_concept.gltf"), "wb") as f:
        f.write(gltf["model.gltf"])

    for name, m in [("pod_top", top), ("pod_bottom", bottom), ("mask_cradle", cradle)]:
        b = m.bounding_box()
        print(f"{name:12s} {b[3]-b[0]:6.1f} x {b[4]-b[1]:5.1f} x {b[5]-b[2]:5.1f} mm  vol {m.volume()/1000:5.2f} cm3  genus {m.genus()}")
    print("written to", OUT)


if __name__ == "__main__":
    main()
