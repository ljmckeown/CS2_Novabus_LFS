"""Build the 12.2 m rigid Nova Bus LFS body (placeholder-accurate block form) at 1 m scale.
Outputs: blender/source/NA_NovaBodyRigid.blend and models/export/NA_NovaBodyRigid_LOD{0,1,2}.fbx
Run: python3 blender/scripts/build_body_rigid.py  (requires bpy)
"""
import bpy, bmesh, os
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SRC = os.path.join(ROOT, "blender", "source")
EXP = os.path.join(ROOT, "models", "export")
os.makedirs(SRC, exist_ok=True); os.makedirs(EXP, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.unit_settings.system = 'METRIC'
sc.unit_settings.scale_length = 1.0   # 1 Blender unit = 1 m

# Nova LFS-family rigid body dimensions (approx.): length 12.2 m, width 2.6 m, height 3.3 m
L, W, H = 12.2, 2.6, 3.3
bpy.ops.mesh.primitive_cube_add(size=1)
body = bpy.context.active_object
body.name = "NA_NovaBodyRigid"
body.scale = (L, W, H)  # unit cube -> full published size
body.location = (0, 0, H / 2)
bpy.ops.object.transform_apply(scale=True)

# Bevel the edges so the box reads as a bus body rather than a crate
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.bevel(offset=0.25, offset_pct=0, segments=3)
bpy.ops.object.mode_set(mode='OBJECT')

# Wheel-arch-free placeholder: lower the bottom 0.3 m as the chassis skirt
bpy.ops.object.modifier_add(type='SUBSURF')
body.modifiers["Subdivision"].levels = 1
bpy.ops.object.modifier_apply(modifier="Subdivision")

# Door openings on the -Y side (same side as RouteDisplay_Side_L). Positions measured from the rear (-X):
# rear door ~4.7 m, front door ~11.0 m. Sill 0.35 m (low floor), 2.0 m high; widths ~1.25 m rear, ~1.1 m front.
def door_cut(obj, xc, w, h=2.0, z0=0.35, depth=0.4):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(xc, -W / 2, z0 + h / 2))
    c = bpy.context.active_object; c.scale = (w, 2 * depth, h)
    bpy.ops.object.transform_apply(scale=True)
    m = obj.modifiers.new("Door", 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.object = c
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.data.objects.remove(c)
door_cut(body, -L / 2 + 4.7, 1.25)
door_cut(body, -L / 2 + 11.0, 1.1)

# Derive LOD1 and LOD2 by decimation (copies, so each LOD is its own object)
def make_lod(src, name, ratio):
    lod = src.copy(); lod.data = src.data.copy()
    bpy.context.collection.objects.link(lod)
    lod.name = name
    m = lod.modifiers.new("Decimate", 'DECIMATE'); m.ratio = ratio
    bpy.context.view_layer.objects.active = lod
    bpy.ops.object.modifier_apply(modifier=m.name)
    return lod

lod1 = make_lod(body, "NA_NovaBodyRigid_LOD1", 0.5)
lod2 = make_lod(body, "NA_NovaBodyRigid_LOD2", 0.2)

# Route display: separate decal planes so they can be toggled. Front/side/rear.
def decal(name, loc, rot, size):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc, rotation=rot)
    d = bpy.context.active_object
    d.name = name
    d.scale = (size[0], size[1], 1)
    bpy.ops.object.transform_apply(scale=True)
    return d
decal("RouteDisplay_Front", (L / 2 + 0.01, 0, H * 0.75), (0, 1.5708, 0), (0.35, 0.8))
decal("RouteDisplay_Side_L", (0, -W / 2 - 0.01, H * 0.75), (1.5708, 0, 3.1416), (2.4, 0.35))
decal("RouteDisplay_Rear", (-L / 2 - 0.01, 0, H * 0.75), (0, -1.5708, 0), (0.35, 0.8))


# --- Proportions from the 4th-gen Nova LFS side drawing (credited in README) ---
# Measured on a ~80 px/m scale, all from the rear (-X) end: rear axle ~3.1 m, front axle ~9.2 m
# (wheelbase ~6.1 m); rear door ~4.7 m, front door ~11.0 m; roof level ~3.1 m.
# Body outline / door and axle positions only; no logos or livery art is used.
FRONT_AXLE_X = -L / 2 + 3.1
REAR_AXLE_X = -L / 2 + 9.2
for name, x in [("Wheel_Rear", FRONT_AXLE_X), ("Wheel_Front", REAR_AXLE_X)]:
    bpy.ops.mesh.primitive_cylinder_add(radius=0.52, depth=0.3, location=(x, -W / 2, 0.52), rotation=(1.5708, 0, 0))
    w = bpy.context.active_object; w.name = name + "_L"
    bpy.ops.mesh.primitive_cylinder_add(radius=0.52, depth=0.3, location=(x, W / 2, 0.52), rotation=(1.5708, 0, 0))
    w2 = bpy.context.active_object; w2.name = name + "_R"

# Squared 4th-gen rear: lamp clusters on the rear face as thin markers
for sy in (-1, 1):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-L / 2 - 0.02, sy * (W / 2 - 0.35), H * 0.45))
    lamp = bpy.context.active_object; lamp.name = "RearLamp_%s" % ("L" if sy < 0 else "R")
    lamp.scale = (0.02, 0.18, 0.18)

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SRC, "NA_NovaBodyRigid.blend"))

# Export: FBX, metric, 1 unit = 1 m, apply transforms. Blender writes FBX 7.4 (binary).
main_parts = [o for o in bpy.data.objects if o.type == 'MESH' and (o is body or o.name.startswith(("Wheel_", "RearLamp_")))]
for obj, fname in [(body, "NA_NovaBodyRigid"), (lod1, "NA_NovaBodyRigid_LOD1"), (lod2, "NA_NovaBodyRigid_LOD2")]:
    bpy.ops.object.select_all(action='DESELECT')
    parts = main_parts if obj is body else [obj]
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.fbx(
        filepath=os.path.join(EXP, fname + ".fbx"),
        use_selection=True, apply_unit_scale=True, apply_scale_options='FBX_SCALE_NONE',
        global_scale=1.0, axis_forward='-Z', axis_up='Y', bake_space_transform=False,
        object_types={'MESH'}, add_leaf_bones=False)
print("done")
