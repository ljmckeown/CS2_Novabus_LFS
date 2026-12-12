# CS2 Nova Bus (STM) mod

Cities: Skylines II mod adding generic New Flyer / Nova Bus LFS-family buses (Montreal STM style).

## Scope
- Phase 1: generic Nova Bus variants: LFS, LFX, LFXA, LFSe, LFSe+, LFS Suburban, LFS HEV, LFSA, LFS CNG.
- Phase 2: STM livery textures.
- Phase 3: Flyer and New Flyer models.

## Layout
- `blender/source/`: editable .blend source files (built from scratch, no reused third-party meshes).
- `textures/base/`: generic base-texture PNGs (square, power of 2).
- `models/export/`: FBX exports for the CS2 Asset Editor (FBX 2018, 1 unit = 1 m).
- `config/`: variant definitions and route-display settings.
- `docs/`: notes and the plan.

## Route display
Optional per-bus sign: route number and terminus on the front, route number on the side and rear. Built as a separate decal layer so it can be toggled and edited without touching the base model.

## Status
Phase 1 geometry is procedural placeholder block form for pipeline testing. Nine variants are built and exported (see Build), not final styling.

## Build (headless)
- `pip install bpy` (tested with bpy 5.3.1), then `python3 blender/scripts/build_body_rigid.py`.
- Outputs the first placeholder rigid body (12.2 x 2.6 x 3.3 m) with LOD0/1/2 FBX and the route-display decal planes.
- Note: the body is block-form placeholder geometry for pipeline testing, not final styling.
- `python3 blender/scripts/build_variants.py [Variant ...]` builds the nine Phase 1 variants to `blender/source/NA_Nova<Variant>.blend` and exports `models/export/NA_Nova<Variant>.fbx`, `_LOD1.fbx` and `_LOD2.fbx`. The main mesh is unsuffixed, as the CS2 importer expects. 1 unit = 1 m. LFXA and LFSA are 18.9 m articulated; the rest are 12.2 m rigid. Body width is 2.6 m.
- Approximations: door and axle positions come from the reference drawings and are estimates, not measured plans. Rigid buses follow docs/blueprint/nova_lfs_40ft_blueprint.svg: front door 10.42-11.57 m and rear door 3.98-5.19 m from the rear end, with per-side window bays from the CTA LFS mod UV template. Rigid axles: rear 3.1 m from the rear end, front 6.20 m further on (spec wheelbase). Articulated buses have a front door, a middle door in the front section and a door in the rear section. Articulated modules are 10.1 m front, 1.8 m gangway, 7.0 m rear, with axles about 2.9 m from the front overhang. Door widths are 1.1 to 1.25 m, sill 0.35 m, height 2.0 m.

## Reference credits
Proportions and features were taken from these drawings. Only body outlines, door and axle positions were used. No logos, route-sign art or livery graphics were used, and the drawings are not shipped in this repo.
- NovaBus LFS 40102 4G diesel side drawing: Jelo Gutierrez Cantos (2016).
- STM 2009 NovaBus LFS 40-ft papercraft: Chris Schmidt (2007), 2009 version by Cedric Collins.
- STM 2009 Nova LFS Articulated #29-837 papercraft: Jan Boic, with parts by Denny Yip, Felix Tse, Ryan Flores and Alexander Ly.
- VIA Route 14 Nova LFS drawing: Alexander Ly (2016), photo credit Ben Mooney.
- STM articulated route 172A drawing: artist not identified in the image.
- LFS generation rear sketch (1st to 4th gen): artist not identified in the image.
- getoutlines.com NYC MTA 4th-gen blueprint: artist not identified in the image.
- GTA V mod references (credited; no meshes, textures or game files reused, and no dimensions taken from them):
  - CTA-Based 2nd Gen NovaBus LFS Diesel by SCPDUnit23.
  - TTC Orion VII and New Flyer D40LF models: original model by b4good, interior model by Daramin 3D Design, conversion and liveries by SCPDUnit23.
  - 2020 Novabus LFS HEV/Diesel/Arctic: model made from scratch by Ay', conversion and liveries by SCPDUnit23.
- 4th Gen NovaBus LFS promo renders, Christopher D. Production (© 2024): used only to place roof equipment (AC and fans, battery, CNG and hybrid packs, charging rails) the raised rear engine section with its grille, louvres and stack per variant, and the front mirror and headlight layout. No meshes, textures or decals from that mod are used.
- ruetechnica (Zorin Transit) Nova LFS artic side, front and rear drawing: artist name not confirmed from the file name; used for articulated module lengths, door and axle positions, and front heights (windscreen, sign band, headlights, bumper, mirrors) only.
Published dimensions are used where available.
