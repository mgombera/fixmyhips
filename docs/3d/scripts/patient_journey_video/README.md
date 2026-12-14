# Patient journey video (12/14/2026)

Builds `public/videos/2026-12-14-hip-impingement-patient-journey.mp4` (90 seconds, 1920x1080, 30 fps, no sound). Script, captions and cut approved by Dr. Gombera on 12/14/2026.

The video has three parts:

- Seven live scenes (trail, desk, clinic, operating room, coming home, physical therapy, running again). These are generated illustrations made in Higgsfield, not real patients. Each clip is 1280x720 at 24 fps; 4.6 seconds of each is used.
- The eight 3D anatomy shots from the anatomy video (`../anatomy_video/`), unchanged.
- The same title and end cards as the anatomy video.

The surgeon in the operating room scene is modelled on Dr. Gombera from his own photos and is seen from behind. The picture on both monitors is his own arthroscopy footage, placed over the generated picture by `monitor_comp.py`.

Steps:

1. Extract each live clip to frames: `Blender -b --python extract.py -- clips <clip.mp4>...`.
2. Operating room clip only: extract a caption-free stretch of the arthroscopy footage with `extract_range.py`, then `python3 -I monitor_comp.py <clip frames> <footage frames> <first footage frame> <out frames>`.
3. Assemble: `Blender -b --python assemble.py -- <anatomy frames> <folder holding the @fontsource packages> out.mp4 --clips clips --crf LOW`.

Clinical checks made on every clip: brace on when walking and sitting, light weight on the operated leg with crutches, hip not bent past 90 degrees, no identifiable faces in the operating room, no blood.
