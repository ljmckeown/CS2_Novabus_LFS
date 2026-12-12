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
Scaffold only. No models yet.

## Build (headless)
- `pip install bpy` (tested with bpy 5.3.1), then `python3 blender/scripts/build_body_rigid.py`.
- Outputs the first placeholder rigid body (12.2 x 2.6 x 3.3 m) with LOD0/1/2 FBX and the route-display decal planes.
- Note: the body is block-form placeholder geometry for pipeline testing, not final styling.

## Reference credits
Proportions and features were taken from these drawings. Only body outlines, door and axle positions were used. No logos, route-sign art or livery graphics were used, and the drawings are not shipped in this repo.
- NovaBus LFS 40102 4G diesel side drawing: Jelo Gutierrez Cantos (2016).
- STM 2009 NovaBus LFS 40-ft papercraft: Chris Schmidt (2007), 2009 version by Cedric Collins.
- STM 2009 Nova LFS Articulated #29-837 papercraft: Jan Boic, with parts by Denny Yip, Felix Tse, Ryan Flores and Alexander Ly.
- VIA Route 14 Nova LFS drawing: Alexander Ly (2016), photo credit Ben Mooney.
- STM articulated route 172A drawing: artist not identified in the image.
- LFS generation rear sketch (1st to 4th gen): artist not identified in the image.
- getoutlines.com NYC MTA 4th-gen blueprint: artist not identified in the image.
Published dimensions are used where available.
