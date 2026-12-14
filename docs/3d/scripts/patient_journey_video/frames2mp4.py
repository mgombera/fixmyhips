"""Encode a folder of numbered JPEG frames to H.264 MP4. Usage: Blender -b --python frames2mp4.py -- <frames_dir> <out.mp4> <fps>"""
import bpy, sys, os, glob
a = sys.argv[sys.argv.index("--")+1:]
d, out, fps = os.path.abspath(a[0]), os.path.abspath(a[1]), int(a[2])
fs = sorted(os.path.basename(f) for f in glob.glob(os.path.join(d, "*.jpg")))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.view_settings.view_transform = "Standard"
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1920, 1080, 100
sc.render.fps = fps
se = sc.sequence_editor_create()
st = se.strips.new_image("f", os.path.join(d, fs[0]), 1, 1)
for f in fs[1:]: st.elements.append(f)
sc.frame_start, sc.frame_end = 1, len(fs)
r = sc.render
try: r.image_settings.media_type = "VIDEO"
except Exception: pass
r.image_settings.file_format = "FFMPEG"
r.ffmpeg.format = "MPEG4"; r.ffmpeg.codec = "H264"; r.ffmpeg.constant_rate_factor = "HIGH"; r.ffmpeg.audio_codec = "NONE"
r.filepath = out
bpy.ops.render.render(animation=True)
print("ENCODED", len(fs))
