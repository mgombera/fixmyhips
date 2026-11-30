# Soft tissue and baked shading (11/30/2026)

Builds `public/models/2026-11-30-hip.glb` from the original bone model (`public/models/hip.glb`, HuBMAP Visible Human Male, CC BY 4.0) and `src/components/hip/landmarks.json`.

1. `node decode.mjs ../../../../public/models/hip.glb bones.glb`, then export `pelvis.ply` and `femur.ply` from it.
2. `python3 build_soft.py`: labrum (intact, torn, repaired) swept along the acetabular rim; lunate (horseshoe) and femoral head cartilage.
3. `python3 build_soft2.py`: cam (anterolateral head-neck junction), pincer, anchors with suture loops around the labrum, capsule.
4. `python3 bake.py`: subdivides the bones and bakes ambient occlusion and a subtle bone texture into vertex colours.
5. `python3 pack.py` the parts into one GLB, then `gltf-transform meshopt`.

The gluteus medius and minimus are built in the browser by `src/components/hip/glute/gluteTissue.ts` (shared with gluterepair.com).
