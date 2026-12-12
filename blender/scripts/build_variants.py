"""Build the nine generic Nova Bus Phase 1 variants (original procedural geometry, 1 unit = 1 m).
Outputs blender/source/NA_Nova<Variant>.blend (objects NA_Nova<Variant>, _LOD1, _LOD2, RouteDisplay_*) and
models/export/NA_Nova<Variant>.fbx, _LOD1.fbx, _LOD2.fbx (main mesh unsuffixed, as the CS2 importer expects).
Run: python3 blender/scripts/build_variants.py [Variant ...]   (requires bpy)
Articulated (18.9 m, two sections + gangway): LFXA, LFSA. All others rigid 12.2 m.
Details: wheel arches, recessed side glazing with pillars, glazed door leaves, windscreen + wipers, destination
sign recess, headlights, turn signals, tail lamps, ID/clearance and side marker lamps, rub rail and skirt, folded
front bike rack, rear engine grille, bumpers, mirrors, wheel hubs. LOD1/LOD2 are decimated from the core body only
(no small details), so decimation does not mangle them.
Generic shapes only: no logos, route-sign art or liveries.
"""
import bpy, os, sys, math

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SRC = os.path.join(ROOT, "blender", "source")
EXP = os.path.join(ROOT, "models", "export")
os.makedirs(SRC, exist_ok=True); os.makedirs(EXP, exist_ok=True)

# name: (articulated, height, roof feature)
VARIANTS = {
    "LFS":         (False, 3.30, None),
    "LFX":         (False, 3.30, "express_pod"),
    "LFXA":        (True,  3.30, "express_pod"),
    "LFSe":        (False, 3.30, "battery"),
    "LFSePlus":    (False, 3.30, "battery_long"),
    "LFSSuburban": (False, 3.45, "suburban_ac"),
    "LFSHEV":      (False, 3.30, "hev"),
    "LFSA":        (True,  3.30, None),
    "LFSCNG":      (False, 3.30, "cng"),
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

def join(parts, name):
    bpy.ops.object.select_all(action='DESELECT')
    for p in parts: p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    o = bpy.context.active_object; o.name = name
    return o

def cut(obj, size, loc, cyl=False):
    """Boolean-subtract a box (or a Y-axis cylinder of radius size[0]) from obj; new faces get NA_Trim."""
    if cyl:
        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=size[0], depth=size[1], location=loc,
                                            rotation=(math.pi / 2, 0, 0))
        c = bpy.context.active_object
    else:
        bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
        c = bpy.context.active_object; c.scale = size
        bpy.ops.object.transform_apply(scale=True)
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
        parts.append(box(f"{tag}_nose", (0.5, W - 0.3, 1.4), (x0 + length - 0.1, 0, 2.0), 0.15))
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
    def shell_cut(x, size, loc, cyl=False):
        for sh, a, b in shells:
            if a - 0.7 < x < b + 0.7: cut(sh, size, loc, cyl)
    for i, ax in enumerate(axles):
        for s, sg in (("L", -1), ("R", 1)):
            shell_cut(ax, (0.6, 0.7), (ax, sg * W / 2, 0.5), cyl=True)  # wheel arch, 0.35 m deep
            parts.append(wheel(f"wheel_{i}{s}", ax, sg * (W / 2 - 0.2)))
            det.append(hub(f"hub_{i}{s}", ax, sg * (W / 2 - 0.03)))
    # roof features (original shapes, per powertrain/role)
    rl = (6.0 if not art else 7.5)
    if feat == "express_pod":
        parts.append(box("roof_pod", (rl, 1.6, 0.25), (-L / 2 + rl / 2 + 0.8, 0, H + 0.12), 0.05))
    elif feat == "battery":
        parts.append(box("roof_batt", (rl, 2.0, 0.45), (-L / 2 + rl / 2 + 0.8, 0, H + 0.22), 0.08))
    elif feat == "battery_long":
        parts.append(box("roof_batt", (rl + 2.5, 2.0, 0.5), (-L / 2 + (rl + 2.5) / 2 + 0.6, 0, H + 0.25), 0.08))
    elif feat == "suburban_ac":
        parts.append(box("roof_ac", (2.2, 1.8, 0.35), (-L / 2 + 2.0, 0, H + 0.17), 0.06))
    elif feat == "hev":
        parts.append(box("roof_hev", (2.8, 1.6, 0.4), (-L / 2 + 2.4, 0, H + 0.2), 0.08))
    elif feat == "cng":
        for k in range(3):  # roof-mounted CNG cylinders as capsule-like boxes
            parts.append(box(f"cng_{k}", (2.6, 0.7, 0.55), (-L / 2 + 1.8 + k * 2.9, 0, H + 0.27), 0.2))
    # details: side glazing between doors, windscreen, lamps, bumpers, mirrors (generic shapes only)
    door_gaps = [(xc - w / 2 - 0.15, xc + w / 2 + 0.15) for xc, w in doors]
    gaps += door_gaps
    for xc, w in doors:
        det.extend(door_leaves(xc, w))
    # side windows: 4 cm recess per bay, glass inside it
    def side_window(a, b, sg):
        shell_cut((a + b) / 2, (b - a, 0.08, 1.1), ((a + b) / 2, sg * W / 2, 1.75))
        parts.append(box("glass_side", (b - a, 0.01, 1.1), ((a + b) / 2, sg * (W / 2 - 0.03), 1.75), 0, "glass"))
    # separate cut-outs per bay, so the body between them forms the pillars
    curb, street = (ART_CURB_WINDOWS, ART_STREET_WINDOWS) if art else (CURB_WINDOWS, STREET_WINDOWS)
    for sg, bays in ((-1, curb), (1, street)):
        for a, b in bays:
            side_window(a - L / 2, b - L / 2, sg)
    fx = L / 2 + 0.15  # front face of the windscreen nose
    parts.append(box("glass_front", (0.02, W - 0.7, 0.9), (fx + 0.01, 0, 1.85), 0, "glass"))
    parts.append(box("glass_rear", (0.02, W - 0.8, 1.0), (-L / 2 - 0.005, 0, 1.55), 0, "glass"))
    det.append(box("dest_sign", (0.02, W - 0.9, 0.32), (fx + 0.01, 0, H * 0.75), 0, "trim"))
    det.append(box("rear_sign", (0.02, W - 1.2, 0.3), (-L / 2 - 0.01, 0, H * 0.75), 0, "trim"))
    for sg in (-1, 1):
        det.append(box("headlight", (0.06, 0.5, 0.25), (L / 2 + 0.02, sg * 0.75, 0.85), 0, "lamp"))
        det.append(box("turn_front", (0.05, 0.14, 0.12), (L / 2 + 0.02, sg * 1.1, 1.08), 0, "amber"))
        det.append(box("taillight", (0.06, 0.3, 0.25), (-L / 2 - 0.02, sg * 1.0, 0.85), 0, "red"))
        det.append(box("turn_rear", (0.05, 0.3, 0.12), (-L / 2 - 0.02, sg * 1.0, 1.08), 0, "amber"))
        det.append(box("mirror_arm", (0.06, 0.25, 0.04), (L / 2 - 0.55, sg * (W / 2 + 0.1), 2.69), 0, "trim"))
        det.append(box("mirror", (0.15, 0.14, 0.35), (L / 2 - 0.55, sg * (W / 2 + 0.2), 2.5), 0, "trim"))
        det.append(box("wiper", (0.015, 0.7, 0.03), (fx + 0.025, sg * 0.45, 1.45), 0, "trim"))
        # roof-edge clearance lamps, front and rear corners
        for x in (L / 2 + 0.01, -L / 2 - 0.01):
            det.append(box("clearance", (0.04, 0.1, 0.06), (x, sg * 1.0, H - 0.2), 0, "amber" if x > 0 else "red"))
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
        det.append(box("id_lamp", (0.04, 0.08, 0.06), (L / 2 + 0.01, y, H - 0.2), 0, "amber"))
        det.append(box("id_lamp", (0.04, 0.08, 0.06), (-L / 2 - 0.01, y, H - 0.2), 0, "red"))
    for k in range(5):  # rear engine door louvres
        det.append(box("louvre", (0.03, 1.2, 0.04), (-L / 2 - 0.015, 0, 0.62 + k * 0.08), 0, "trim"))
    # folded front bike rack: outline frame on two arms off the bumper
    rx = L / 2 + 0.25
    for y in (-0.5, 0.5):
        det.append(box("rack_rail", (0.05, 0.05, 0.6), (rx, y, 0.95), 0, "trim"))
        det.append(box("rack_arm", (0.15, 0.05, 0.05), (rx - 0.1, y, 0.68), 0, "trim"))
    for z in (0.68, 0.95, 1.22):
        det.append(box("rack_bar", (0.05, 1.05, 0.05), (rx, 0, z), 0, "trim"))
    parts.append(box("bumper_front", (0.12, W - 0.3, 0.3), (L / 2 + 0.04, 0, 0.5), 0, "trim"))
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
    hz = H * 0.75
    decal("RouteDisplay_Front", (L / 2 + 0.17, 0, hz), (0, math.pi / 2, 0), (0.35, 0.8))
    decal("RouteDisplay_Side_L", (L / 2 - 2.0 if art else 0, -W / 2 - 0.01, hz), (math.pi / 2, 0, math.pi), (2.4, 0.35))
    decal("RouteDisplay_Rear", (-L / 2 - 0.01, 0, hz), (0, -math.pi / 2, 0), (0.35, 0.8))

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
