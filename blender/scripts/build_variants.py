"""Build the nine generic Nova Bus Phase 1 variants (original procedural geometry, 1 unit = 1 m).
Outputs blender/source/NA_Nova<Variant>.blend (objects NA_Nova<Variant>, _LOD1, _LOD2, RouteDisplay_*) and
models/export/NA_Nova<Variant>.fbx, _LOD1.fbx, _LOD2.fbx (main mesh unsuffixed, as the CS2 importer expects).
Run: python3 blender/scripts/build_variants.py [Variant ...]   (requires bpy)
Articulated (18.9 m, two sections + gangway): LFXA, LFSA. All others rigid 12.2 m.
Roofs: per-variant AC/fans, battery, CNG and hybrid packs, charging rails; diesel types get a raised rear
engine section with radiator grille, side louvres and exhaust stack; solid rear face with radiator louvres.
Details: wheel arches, recessed side glazing with pillars, glazed door leaves, windscreen + wipers, destination
sign recess, headlights, turn signals, tail lamps, ID/clearance and side marker lamps, rub rail and skirt, folded
front bike rack, rear engine grille, bumpers, mirrors, wheel hubs. LOD1/LOD2 are decimated from the core body only
(no small details), so decimation does not mangle them.
Generic shapes only: no logos, route-sign art or liveries.
"""
import bpy, bmesh, os, sys, math

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SRC = os.path.join(ROOT, "blender", "source")
EXP = os.path.join(ROOT, "models", "export")
os.makedirs(SRC, exist_ok=True); os.makedirs(EXP, exist_ok=True)

# name: (articulated, height, roof feature)
VARIANTS = {
    "LFS":         (False, 2.87, None),
    "LFX":         (False, 2.87, "express_pod"),
    "LFXA":        (True,  2.87, "express_pod"),
    "LFSe":        (False, 2.87, "battery"),
    "LFSePlus":    (False, 2.87, "battery_long"),
    "LFSSuburban": (False, 2.92, "suburban_ac"),
    "LFSHEV":      (False, 2.87, "hev"),
    "LFSA":        (True,  2.87, None),
    "LFSCNG":      (False, 2.87, "cng"),
}
W = 2.6
# Rigid side window bays, metres from the rear face (docs/blueprint/nova_lfs_40ft_blueprint.svg, from the CTA LFS
# mod UV template). Curb = -Y (door side), street = +Y.
CURB_WINDOWS = [(0.23, 0.82), (0.94, 2.29), (2.39, 3.77), (5.25, 5.58), (5.67, 7.04), (7.16, 8.52),
                (8.63, 9.99), (10.10, 10.32)]
STREET_WINDOWS = [(1.46, 2.17), (2.47, 3.81), (4.09, 5.42), (5.75, 7.07), (7.22, 8.53), (8.71, 9.97),
                  (10.20, 11.56), (11.71, 11.93)]
# Articulated (18.9 m) bays, metres from the rear face, measured off the ruetechnica artic drawing (~76.6 px/m);
# rear module 0-7.0, gangway 7.0-8.8, front module 8.8-18.9.
ART_CURB_WINDOWS = [(0.91, 2.15), (2.48, 3.68), (5.77, 6.92), (9.16, 10.35), (12.44, 13.64), (13.88, 15.05),
                    (15.31, 16.49)]
ART_STREET_WINDOWS = [(0.73, 1.98), (2.35, 3.54), (3.98, 5.17), (5.67, 6.79), (9.08, 10.29), (10.69, 11.90),
                      (12.37, 13.59), (13.83, 15.04), (15.26, 16.46), (16.95, 18.20)]

def make_mats():
    def m(name, rgba):
        mt = bpy.data.materials.new(name); mt.diffuse_color = rgba; return mt
    return {"body": m("NA_Body", (0.85, 0.85, 0.85, 1)), "glass": m("NA_Glass", (0.05, 0.1, 0.15, 1)),
            "trim": m("NA_Trim", (0.05, 0.05, 0.05, 1)), "lamp": m("NA_Lamp", (0.9, 0.9, 0.6, 1)),
            "red": m("NA_LampRed", (0.7, 0.03, 0.03, 1)), "amber": m("NA_LampAmber", (1.0, 0.45, 0.0, 1))}

MATS = {}  # set per build()

def bands(x0, x1, gaps):
    """Sub-intervals of [x0, x1] not covered by gaps; keeps only pieces longer than 0.3 m."""
    out = []; cur = x0
    for g0, g1 in sorted(gaps):
        if g0 >= x1: break
        if g0 > cur: out.append((cur, g0))
        cur = max(cur, g1)
    if cur < x1: out.append((cur, x1))
    return [(a, b) for a, b in out if b - a > 0.3]

def box(name, size, loc, bevel=0.0, mat="body"):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.active_object; o.name = name
    o.scale = (size[0] / 2 * 2 / 2 * 1, size[1] / 2 * 2 / 2, size[2] / 2 * 2 / 2)
    o.scale = (size[0], size[1], size[2])
    bpy.ops.object.transform_apply(scale=True)
    o.data.materials.append(MATS[mat])
    if bevel:
        m = o.modifiers.new("Bevel", 'BEVEL'); m.width = bevel; m.segments = 3
        bpy.ops.object.modifier_apply(modifier=m.name)
    return o

def wheel(name, x, y):
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.5, depth=0.3,
                                        location=(x, y, 0.5), rotation=(math.pi / 2, 0, 0))
    o = bpy.context.active_object; o.name = name
    o.data.materials.append(MATS["trim"])
    return o

def hub(name, x, y):
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.22, depth=0.04,
                                        location=(x, y, 0.5), rotation=(math.pi / 2, 0, 0))
    o = bpy.context.active_object; o.name = name
    o.data.materials.append(MATS["trim"])
    return o

def disc(name, loc, r, depth, mat, axis="z", verts=12):
    """Cylinder along z (roof fans, stacks) or x (rear lamps, vents)."""
    rot = (0, math.pi / 2, 0) if axis == "x" else (0, 0, 0)
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name
    o.data.materials.append(MATS[mat])
    return o

def wedge(name, x_low, x_high, z0, h, width, mat="body"):
    """Ramp: zero height at x_low rising to h at x_high, full width."""
    w = width / 2
    v = [(x_low, -w, z0), (x_low, w, z0), (x_high, -w, z0), (x_high, w, z0), (x_high, -w, z0 + h), (x_high, w, z0 + h)]
    f = [(0, 2, 3, 1), (2, 4, 5, 3), (0, 1, 5, 4), (0, 4, 2), (1, 3, 5)]
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    o.data.materials.append(MATS[mat])
    return o

def join(parts, name):
    bpy.ops.object.select_all(action='DESELECT')
    for p in parts: p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    o = bpy.context.active_object; o.name = name
    return o

def cut(obj, size, loc, cyl=False, round_r=0.0):
    """Boolean-subtract a box (or a Y-axis cylinder of radius size[0]) from obj; new faces get NA_Trim.
    round_r rounds the box's four Y-running edges, i.e. the corners of a side-wall opening."""
    if cyl:
        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=size[0], depth=size[1], location=loc,
                                            rotation=(math.pi / 2, 0, 0))
        c = bpy.context.active_object
    else:
        bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
        c = bpy.context.active_object; c.scale = size
        bpy.ops.object.transform_apply(scale=True)
        if round_r:
            bm = bmesh.new(); bm.from_mesh(c.data)
            ys = [e for e in bm.edges if abs(e.verts[0].co.y - e.verts[1].co.y) > 1e-4]
            bmesh.ops.bevel(bm, geom=ys, offset=round_r, segments=3, profile=0.5, affect='EDGES')
            bm.to_mesh(c.data); bm.free()
    c.data.materials.append(MATS["trim"])
    m = obj.modifiers.new("Cut", 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.object = c
    m.solver = 'EXACT'; m.material_mode = 'TRANSFER'  # TRANSFER: no empty slot, cut walls read dark
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.data.objects.remove(c)

def door_cut(obj, xc, w, h=2.0, z0=0.35, depth=0.4):
    """Door opening on the -Y side (same side as RouteDisplay_Side_L): 0.4 m deep pocket, 0.35 m sill."""
    cut(obj, (w, 2 * depth, h), (xc, -W / 2, z0 + h / 2))

def door_leaves(xc, w, h=2.0, z0=0.35):
    """Two glazed leaves with a trim frame and centre split, set 8 cm back from the shell face."""
    y = -W / 2 + 0.08; out = [box("door_glass", (w - 0.06, 0.02, h - 0.1), (xc, y, z0 + h / 2), 0, "glass")]
    for x in (xc - w / 2 + 0.03, xc, xc + w / 2 - 0.03):
        out.append(box("door_stile", (0.06, 0.04, h), (x, y - 0.01, z0 + h / 2), 0, "trim"))
    for z in (z0 + 0.03, z0 + h - 0.03, z0 + 0.9):
        out.append(box("door_rail", (w, 0.04, 0.06), (xc, y - 0.01, z), 0, "trim"))
    return out

def section(tag, x0, length, H, with_cab, doors=()):
    """Body section spanning x0 .. x0+length. doors: (x_centre, width) openings."""
    cx = x0 + length / 2
    parts = [box(f"{tag}_shell", (length, W, H - 0.35), (cx, 0, 0.35 + (H - 0.35) / 2), 0.2)]
    for xc, w in doors:
        if x0 < xc < x0 + length: door_cut(parts[0], xc, w)
    if with_cab:  # raked windscreen block on the front
        parts.append(box(f"{tag}_nose", (0.5, W - 0.1, 1.75), (x0 + length - 0.1, 0, 1.95), 0.06, "trim"))
        # body-colour lower fascia, flush with the nose face (headlight pods sit on it)
        parts.append(box(f"{tag}_fascia", (0.15, W - 0.1, 0.4), (x0 + length + 0.075, 0, 0.88), 0.04))
    return parts

def build(var):
    global MATS
    art, H, feat = VARIANTS[var]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = 'METRIC'; sc.unit_settings.scale_length = 1.0
    MATS = make_mats()
    parts = []; det = []  # core (all LODs) vs small details (LOD0 only)
    if art:
        L = 18.9
        # from the ruetechnica artic side drawing (~77 px/m): front module 10.1, gangway 1.8, rear 7.0
        front_len, rear_len, gap = 10.1, 7.0, 1.8       # front + gangway + rear = 18.9
        xf = L / 2 - front_len                          # front section occupies x in [xf, L/2]
        doors = [(L / 2 - 1.4, 1.2), (1.95, 1.25), (-L / 2 + 4.7, 1.25)]
        parts += section("F", xf, front_len, H, True, doors)
        shells = [(parts[0], xf, L / 2)]
        parts += section("R", -L / 2, rear_len, H, False, doors)
        shells.append((parts[-1], -L / 2, -L / 2 + rear_len))
        gaps = [(-L / 2 + rear_len, -L / 2 + rear_len + gap)]  # gangway bellows
        # gangway bellows between sections
        gx = -L / 2 + rear_len + gap / 2
        parts.append(box("gangway", (gap, W - 0.3, H - 0.6), (gx, 0, 0.35 + (H - 0.6) / 2), 0, "trim"))
        for k in range(-3, 4):  # bellows folds
            det.append(box("bellows_rib", (0.06, W - 0.24, H - 0.55), (gx + k * 0.24, 0, 0.35 + (H - 0.6) / 2), 0, "trim"))
        axles = [6.55, 0.25, -6.35]   # front, middle (in front module), rear; drawing overhangs ~2.9 m
    else:
        L = 12.2
        doors = [(-L / 2 + 4.585, 1.21), (-L / 2 + 10.995, 1.15)]   # blueprint: rear 3.98-5.19, front 10.42-11.57
        parts += section("B", -L / 2, L, H, True, doors)
        shells = [(parts[0], -L / 2, L / 2)]
        gaps = []
        axles = [-L / 2 + 9.3, -L / 2 + 3.1]   # rear axle 3.1 m from rear end; front = rear + 6.20 m spec wheelbase (Jelo drawing ~9.3-9.5)
    def shell_cut(x, size, loc, cyl=False, round_r=0.0):
        for sh, a, b in shells:
            if a - 0.7 < x < b + 0.7: cut(sh, size, loc, cyl, round_r)
    for i, ax in enumerate(axles):
        for s, sg in (("L", -1), ("R", 1)):
            shell_cut(ax, (0.6, 0.7), (ax, sg * W / 2, 0.5), cyl=True)  # wheel arch, 0.35 m deep
            parts.append(wheel(f"wheel_{i}{s}", ax, sg * (W / 2 - 0.2)))
            det.append(hub(f"hub_{i}{s}", ax, sg * (W / 2 - 0.03)))
    # roof equipment and rear engine section, laid out from the Christopher D. LFS reference renders
    # (positions only; original shapes). Diesel-type variants get a raised rear engine section with a
    # radiator grille and exhaust stack; battery-electric ones keep a flat rear roof with a grille panel.
    electric = feat in ("battery", "battery_long")
    tower_h = 0.0 if electric else 0.23  # blueprint rear shroud 3.10 m
    def fans(xs, ys, z):
        for x in xs:
            for y in ys:
                det.append(disc("fan", (x, y, z), 0.17, 0.03, "trim"))
    def strips(c, length, z, ys=(-0.35, 0.35)):  # dark walkway / grip strips
        for y in ys:
            det.append(box("roof_strip", (length, 0.12, 0.01), (c, y, z), 0, "trim"))
    def grille(c, size, z, ribs=4):  # dark grille panel with light ribs across it
        det.append(box("grille", (size[0], size[1], 0.02), (c, 0, z), 0, "trim"))
        for k in range(ribs):
            det.append(box("grille_rib", (0.04, size[1], 0.02), (c - size[0] / 2 + (k + 0.5) * size[0] / ribs, 0, z + 0.01)))
    def ac(c, length, n_fans, h=0.27, row=False, width=2.0):
        parts.append(box("roof_ac", (length, width, h), (c, 0, H + h / 2 - 0.02), 0.08))
        if not n_fans: return
        if row:  # fans in a line along the bus, grille strip beside them
            fans([c - (n_fans - 1) * 0.21 + k * 0.42 for k in range(n_fans)], [0.25], H + h - 0.005)
            det.append(box("ac_grille", (n_fans * 0.42, 0.45, 0.02), (c, -0.45, H + h - 0.01), 0, "trim"))
        else:    # 2x2 fans at the front end, angled intake grilles behind
            fans([c + length / 2 - 0.9, c + length / 2 - 0.45], [-0.25, 0.25], H + h - 0.005)
            for k in range(4):
                det.append(box("ac_intake", (0.22, 0.45, 0.02), (c - 0.2 - k * 0.3, -0.5, H + h - 0.01), 0, "trim"))
    xr = -L / 2  # rear face; on artics the rear module carries the engine
    if electric:
        grille(xr + 1.0, (1.6, 1.6), H + 0.01)
    else:
        parts.append(box("engine_tower", (2.3, W - 0.04, tower_h + 0.05), (xr + 1.15, 0, H + tower_h / 2 - 0.025), 0.08))
        parts.append(wedge("engine_ramp", xr + 3.0, xr + 2.3, H - 0.02, tower_h + 0.02, W - 0.3))
        grille(xr + 1.0, (1.5, 1.7), H + tower_h + 0.01)
        for sg in (-1, 1):  # side louvres on the raised section
            for k in range(6):
                det.append(box("tower_louvre", (0.04, 0.02, 0.14), (xr + 1.55 + k * 0.1, sg * (W / 2 - 0.01), H + tower_h / 2), 0, "trim"))
        det.append(disc("exhaust", (xr + 0.25, W / 2 - 0.25, H + tower_h), 0.06, 0.1, "trim", verts=10))
    if art:  # rear module: plain AC; front module: diesel AC with fans
        ac(xr + 4.6, 3.0, 0, h=0.25, width=1.9)
        ac(4.5, 4.2, 4)
    elif feat == "hev":
        parts.append(box("roof_ess", (4.0, 1.9, 0.3), (xr + 5.0, 0, H + 0.13), 0.06))
        strips(xr + 5.0, 3.2, H + 0.285)
        ac(2.9, 2.6, 4, h=0.22, row=True, width=1.8)
    elif feat == "cng":
        parts.append(box("roof_cng", (5.0, W - 0.3, 0.45), (xr + 5.5, 0, H + 0.2), 0.15))
        strips(xr + 5.5, 4.2, H + 0.43)
        ac(3.2, 3.0, 5, h=0.25, row=True, width=1.9)
    elif feat == "battery":
        parts.append(box("roof_batt", (5.0, 2.0, 0.32), (xr + 4.9, 0, H + 0.14), 0.06))
        strips(xr + 5.2, 2.6, H + 0.305, ys=(-0.2, -0.05, 0.1, 0.25))
        det.append(box("batt_grille", (0.7, 0.6, 0.02), (xr + 3.6, -0.5, H + 0.305), 0, "trim"))
        ac(2.6, 2.8, 5, h=0.25, row=True, width=1.9)
    elif feat == "battery_long":
        parts.append(box("roof_batt", (2.8, 2.0, 0.32), (xr + 3.8, 0, H + 0.14), 0.06))
        strips(xr + 4.1, 1.6, H + 0.305, ys=(-0.15, 0.05, 0.25))
        ac(0.2, 2.0, 4, h=0.3, row=True, width=1.6)
        parts.append(box("roof_batt", (2.2, 2.0, 0.32), (2.4, 0, H + 0.14), 0.06))
        strips(2.4, 1.6, H + 0.305, ys=(-0.15, 0.05, 0.25))
    else:  # LFS, LFX diesel; Suburban gets a taller AC
        ac(2.4, 4.2, 4, h=0.35 if feat == "suburban_ac" else 0.27)
    if electric:  # roof charging rails at the front
        for x in (4.4, 5.0):
            det.append(box("charge_rail", (0.08, 1.6, 0.06), (x, 0, H + 0.25), 0, "trim"))
            for y in (-0.7, 0.7):
                det.append(box("rail_post", (0.06, 0.06, 0.22), (x, y, H + 0.11), 0, "trim"))
    # details: side glazing between doors, windscreen, lamps, bumpers, mirrors (generic shapes only)
    door_gaps = [(xc - w / 2 - 0.15, xc + w / 2 + 0.15) for xc, w in doors]
    gaps += door_gaps
    for xc, w in doors:
        det.extend(door_leaves(xc, w))
    # side windows: 4 cm recess per bay with rounded corners, glass inside it (blueprint: 1.23-2.45 m, r 6 cm)
    def side_window(a, b, sg, z0=1.23, z1=2.45):
        xc, zc, h = (a + b) / 2, (z0 + z1) / 2, z1 - z0
        shell_cut(xc, (b - a, 0.08, h), (xc, sg * W / 2, zc), round_r=0.06 if b - a > 0.3 else 0.04)
        parts.append(box("glass_side", (b - a, 0.01, h), (xc, sg * (W / 2 - 0.03), zc), 0, "glass"))
        if b - a > 1.0:  # upper tip-in sash bar
            det.append(box("transom", (b - a, 0.02, 0.03), (xc, sg * (W / 2 - 0.02), 2.2), 0, "trim"))
    # separate cut-outs per bay, so the body between them forms the pillars
    curb, street = (ART_CURB_WINDOWS, ART_STREET_WINDOWS) if art else (CURB_WINDOWS, STREET_WINDOWS)
    for sg, bays in ((-1, curb), (1, street)):
        for a, b in bays:
            if b > L - 0.3:  # small front quarter pane (blueprint 1.30-2.40 m)
                side_window(a - L / 2, b - L / 2, sg, 1.30, 2.40)
            else:
                side_window(a - L / 2, b - L / 2, sg)
        side_window(L / 2 - 0.24, L / 2 - 0.14, sg, 1.12, 2.40)  # windscreen wrap at the front corner
    fx = L / 2 + 0.15  # front face of the windscreen nose
    parts.append(box("glass_front", (0.02, 2.34, 1.18), (fx + 0.01, 0, 1.79), 0, "glass"))
    for k in range(6 if tower_h else 3):  # radiator louvres across the top of the solid rear face
        det.append(box("rear_louvre", (0.03, 1.8, 0.05), (-L / 2 - 0.015, 0, H - 0.6 + k * 0.14), 0, "trim"))
    det.append(box("dest_sign", (0.02, 1.97, 0.28), (fx + 0.01, 0, 2.595), 0, "glass"))
    det.append(box("rear_sign", (0.02, 0.75, 0.28), (-L / 2 - 0.01, 0, 1.85), 0, "trim"))
    for sg in (-1, 1):
        det.append(disc("headlight_pod", (fx + 0.005, sg * 1.0, 0.9), 0.16, 0.02, "trim", axis="x", verts=16))
        det.append(disc("headlight", (fx + 0.02, sg * 1.0, 0.9), 0.11, 0.03, "lamp", axis="x", verts=16))
        det.append(disc("turn_front", (fx + 0.015, sg * 1.12, 1.12), 0.06, 0.03, "amber", axis="x"))
        for z, m in ((1.6, "amber"), (1.35, "red"), (1.1, "red")):  # round rear lamp cluster
            det.append(disc("rear_lamp", (-L / 2 - 0.02, sg * 1.05, z), 0.1, 0.05, m, axis="x"))
        # mirrors ahead of the front corners: curb side hangs high, street side sits low on a stalk
        mz0, mz1, az = (2.0, 2.5, 2.55) if sg < 0 else (1.44, 1.81, 1.3)
        det.append(box("mirror_arm", (0.05, 0.22, 0.04), (L / 2 + 0.1, sg * (W / 2 + 0.06), az), 0, "trim"))
        det.append(box("mirror_stalk", (0.04, 0.04, abs(mz0 - az) if sg > 0 else abs(az - mz1)),
                       (L / 2 + 0.1, sg * (W / 2 + 0.17), (az + (mz0 if sg > 0 else mz1)) / 2), 0, "trim"))
        det.append(box("mirror", (0.12, 0.2, mz1 - mz0), (L / 2 + 0.1, sg * (W / 2 + 0.17), (mz0 + mz1) / 2), 0, "trim"))
        det.append(box("wiper", (0.015, 0.7, 0.03), (fx + 0.025, sg * 0.45, 1.3), 0, "trim"))
        # roof-edge clearance lamps, front and rear corners
        for x in (L / 2 + 0.01, -L / 2 - 0.01):
            det.append(box("clearance", (0.04, 0.1, 0.06), (fx - 0.03 if x > 0 else x, sg * 1.1, 2.85 if x > 0 else H - 0.2 + tower_h), 0,
                           "amber" if x > 0 else "red"))
        # side markers, rub rail and black skirt (broken at doors and wheel arches)
        side_gaps = (door_gaps if sg < 0 else []) + [(ax - 0.65, ax + 0.65) for ax in axles] + gaps[:len(gaps) - len(door_gaps)]
        for a, b in bands(-L / 2 + 0.25, L / 2 - 0.25, side_gaps):
            det.append(box("rub_rail", (b - a, 0.03, 0.06), ((a + b) / 2, sg * (W / 2 + 0.01), 1.15), 0, "trim"))
            det.append(box("skirt", (b - a, 0.03, 0.12), ((a + b) / 2, sg * (W / 2 + 0.01), 0.41), 0, "trim"))
        for x in [ax + d for ax in axles for d in (-0.85, 0.85)]:
            if not any(g0 < x < g1 for g0, g1 in side_gaps):
                det.append(box("side_marker", (0.1, 0.03, 0.05), (x, sg * (W / 2 + 0.02), 0.75), 0,
                                "red" if x < -L / 2 + 4 else "amber"))  # NA: red at the rear, amber elsewhere
    for y in (-0.15, 0, 0.15):  # three-lamp ID bar, front and rear
        det.append(box("id_lamp", (0.04, 0.08, 0.06), (fx - 0.03, y, 2.85), 0, "amber"))
        det.append(box("id_lamp", (0.04, 0.08, 0.06), (-L / 2 - 0.01, y, H - 0.2 + tower_h), 0, "red"))
    det.append(disc("rear_vent", (-L / 2 - 0.015, 0, 0.95), 0.25, 0.03, "trim", axis="x", verts=16))
    # folded front bike rack: outline frame on two arms off the bumper
    rx = L / 2 + 0.32
    for y in (-0.5, 0.5):
        det.append(box("rack_rail", (0.05, 0.05, 0.6), (rx, y, 0.95), 0, "trim"))
        det.append(box("rack_arm", (0.15, 0.05, 0.05), (rx - 0.1, y, 0.68), 0, "trim"))
    for z in (0.68, 0.95, 1.22):
        det.append(box("rack_bar", (0.05, 1.05, 0.05), (rx, 0, z), 0, "trim"))
    parts.append(box("bumper_front", (0.3, W + 0.02, 0.32), (L / 2 + 0.1, 0, 0.54), 0.04, "trim"))
    parts.append(box("bumper_rear", (0.12, W - 0.3, 0.3), (-L / 2 - 0.04, 0, 0.5), 0, "trim"))
    body = join(parts, f"NA_Nova{var}")
    body.data.name = body.name

    def make_lod(name, ratio):
        lod = body.copy(); lod.data = body.data.copy()
        bpy.context.collection.objects.link(lod); lod.name = name; lod.data.name = name
        m = lod.modifiers.new("Decimate", 'DECIMATE'); m.ratio = ratio
        bpy.context.view_layer.objects.active = lod
        bpy.ops.object.modifier_apply(modifier=m.name)
        return lod
    make_lod(f"NA_Nova{var}_LOD1", 0.5)
    make_lod(f"NA_Nova{var}_LOD2", 0.2)
    body = join([body] + det, f"NA_Nova{var}")
    body.data.name = body.name

    def decal(name, loc, rot, size):
        bpy.ops.mesh.primitive_plane_add(size=1, location=loc, rotation=rot)
        d = bpy.context.active_object; d.name = name
        d.scale = (size[0], size[1], 1); bpy.ops.object.transform_apply(scale=True)
    decal("RouteDisplay_Front", (fx + 0.03, 0, 2.595), (0, math.pi / 2, 0), (0.35, 0.8))  # just ahead of the sign
    # side display sits above the 2.45 m window tops
    decal("RouteDisplay_Side_L", (L / 2 - 2.0 if art else 0, -W / 2 - 0.01, 2.61), (math.pi / 2, 0, 0), (2.4, 0.3))  # faces -Y (out), width along +X
    decal("RouteDisplay_Rear", (-L / 2 - 0.025, 0, 1.85), (0, -math.pi / 2, 0), (0.22, 0.65))

    for o in [body, bpy.data.objects[f"NA_Nova{var}_LOD1"], bpy.data.objects[f"NA_Nova{var}_LOD2"]]:
        bpy.ops.object.select_all(action='DESELECT')
        o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.export_scene.fbx(
            filepath=os.path.join(EXP, o.name + ".fbx"),
            use_selection=True, apply_unit_scale=True, apply_scale_options='FBX_SCALE_NONE',
            global_scale=1.0, axis_forward='-Z', axis_up='Y', bake_space_transform=False,
            object_types={'MESH'}, add_leaf_bones=False)

    out = os.path.join(SRC, f"NA_Nova{var}.blend")
    bpy.ops.wm.save_as_mainfile(filepath=out)
    print("saved", out)

if __name__ == "__main__":
    names = [a for a in sys.argv[1:] if a in VARIANTS] or list(VARIANTS)
    for v in names: build(v)
