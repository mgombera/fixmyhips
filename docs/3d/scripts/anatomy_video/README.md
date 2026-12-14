# 3D anatomy video (12/13/2026)

Builds `public/videos/2026-12-13-hip-impingement-anatomy.mp4` (58 seconds, 1920x1080, 30 fps) from `public/models/2026-12-13-hip.glb`. Script and captions approved by Dr. Gombera on 12/13/2026. Rendered with Blender 5.3 (Cycles) in background mode.

1. Decode the model: `node ../soft_tissue/decode.mjs ../../../../public/models/2026-12-13-hip.glb hip-plain.glb`.
2. Render the eight 3D shots: `Blender -b --python scene.py -- hip-plain.glb ../../../../src/components/hip/landmarks.json frames`. Add `--stills` for one frame per shot.
3. Assemble with dissolves, cards and burned-in captions: `Blender -b --python assemble.py -- frames <folder holding the @fontsource packages> out.mp4`.

Differences from the site viewer, by design:

- The pincer and capsule are hidden (not in the script).
- The labrum is shown whole until shot 6, where the tear appears.
- The femoral head cartilage is seated on the bone and tapers to flush at its edge, with no overhang and no shadow (Dr. Gombera, 12/13/2026).
- The socket cartilage stays with the pelvis during the motion.
- From the osteoplasty shot on, the head-neck junction is recontoured (bare bone only, about 6 mm at its deepest) so the neck clears the labrum by about 2 mm through the whole motion (Dr. Gombera, 12/14/2026).
