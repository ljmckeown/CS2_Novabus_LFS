"""Build the nine generic Nova Bus Phase 1 variants (original procedural geometry, 1 unit = 1 m).
Outputs blender/source/NA_Nova<Variant>.blend (objects NA_Nova<Variant>, _LOD1, _LOD2, RouteDisplay_*) and
models/export/NA_Nova<Variant>.fbx, _LOD1.fbx, _LOD2.fbx (main mesh unsuffixed, as the CS2 importer expects).
Run: python3 blender/scripts/build_variants.py [Variant ...]   (requires bpy)
Articulated (18.9 m, two sections + gangway): LFXA, LFSA. All others rigid 12.2 m.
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

def box(name, size, loc, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.active_object; o.name = name
    o.scale = (size[0] / 2 * 2 / 2 * 1, size[1] / 2 * 2 / 2, size[2] / 2 * 2 / 2)
    o.scale = (size[0], size[1], size[2])
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        m = o.modifiers.new("Bevel", 'BEVEL'); m.width = bevel; m.segments = 3
        bpy.ops.object.modifier_apply(modifier=m.name)
    return o

def wheel(name, x, y):
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.5, depth=0.3,
                                        location=(x, y, 0.5), rotation=(math.pi / 2, 0, 0))
    o = bpy.context.active_object; o.name = name
    return o

def join(parts, name):
    bpy.ops.object.select_all(action='DESELECT')
    for p in parts: p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    o = bpy.context.active_object; o.name = name
    return o

def door_cut(obj, xc, w, h=2.0, z0=0.35, depth=0.4):
    """Door opening on the -Y side (same side as RouteDisplay_Side_L): 0.4 m deep pocket, 0.35 m sill."""
    bpy.ops.mesh.primitive_cube_add(size=1, location=(xc, -W / 2, z0 + h / 2))
    c = bpy.context.active_object; c.scale = (w, 2 * depth, h)
    bpy.ops.object.transform_apply(scale=True)
    m = obj.modifiers.new("Door", 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.object = c
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.data.objects.remove(c)

def section(tag, x0, length, H, with_cab, doors=()):
    """Body section spanning x0 .. x0+length. doors: (x_centre, width) openings."""
    cx = x0 + length / 2
    parts = [box(f"{tag}_shell", (length, W, H - 0.35), (cx, 0, 0.35 + (H - 0.35) / 2), 0.2)]
    for xc, w in doors:
        door_cut(parts[0], xc, w)
    if with_cab:  # raked windscreen block on the front
        parts.append(box(f"{tag}_nose", (0.5, W - 0.3, 1.4), (x0 + length - 0.1, 0, 2.0), 0.15))
    return parts

def build(var):
    art, H, feat = VARIANTS[var]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = 'METRIC'; sc.unit_settings.scale_length = 1.0
    parts = []
    if art:
        L = 18.9
        front_len, rear_len, gap = 8.4, 9.4, 1.1       # front + gangway + rear = 18.9
        xf = L / 2 - front_len                          # front section occupies x in [xf, L/2]
        parts += section("F", xf, front_len, H, True, [(L / 2 - 1.1, 1.1), (L / 2 - 5.0, 1.25)])
        parts += section("R", -L / 2, rear_len, H, False, [(-L / 2 + 4.7, 1.25)])
        # gangway bellows between sections
        parts.append(box("gangway", (gap, W - 0.3, H - 0.6), (-L / 2 + rear_len + gap / 2, 0, 0.35 + (H - 0.6) / 2)))
        axles = [L / 2 - 2.0, L / 2 - 6.4, -L / 2 + 2.0]
        axles = [L / 2 - 1.8, L / 2 - 6.9, -L / 2 + 2.2]
    else:
        L = 12.2
        parts += section("B", -L / 2, L, H, True, [(-L / 2 + 4.7, 1.25), (-L / 2 + 11.0, 1.1)])
        axles = [-L / 2 + 9.2, -L / 2 + 3.1]   # measured from the rear, same as build_body_rigid.py
    for i, ax in enumerate(axles):
        for s, y in (("L", -W / 2 + 0.05), ("R", W / 2 - 0.05)):
            parts.append(wheel(f"wheel_{i}{s}", ax, y))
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

    def decal(name, loc, rot, size):
        bpy.ops.mesh.primitive_plane_add(size=1, location=loc, rotation=rot)
        d = bpy.context.active_object; d.name = name
        d.scale = (size[0], size[1], 1); bpy.ops.object.transform_apply(scale=True)
    hz = H * 0.75
    decal("RouteDisplay_Front", (L / 2 + 0.01, 0, hz), (0, math.pi / 2, 0), (0.35, 0.8))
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
