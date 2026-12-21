# Checkpoint: research-dust — 2026-12-20

## What was done
- Researched "Dust" (Danny's FB link). Only the FB title was readable: "Model 9B viết file Python để dựng vật thể 3D" → Sandflow Dust (2B/4B/9B, writes Sand3D Python → GLB).
- Compared against DUSt3R/MASt3R/VGGT and Dust.tt.

## Files changed
- Created docs/vipla/research/2026-12-20-dust-research.md

## Current state
- Conclusion: Dust weights are CC BY-NC 4.0, so no commercial use. Technically weak for a whole humanoid robot. It does fit 16 GB VRAM (9B int8). Sand3D lib (Apache-2.0) is OK.
- Recommendation: try Claude-written manifold3d code for one armor part first. A Dust test is R&D only, after Danny approves.

## Next steps
- Danny decides whether to test (option A or B in the report).

## Blockers / Risks
- License (NC). comfyui_dust cache defaults to %LOCALAPPDATA%, which is outside env/. RAM ≥32 GB and ComfyUI ≥0.47 are unverified.
