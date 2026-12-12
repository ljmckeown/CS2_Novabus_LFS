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
