"""Extract a frame range of a movie to 1920x1080 JPEG frames. Usage: Blender -b --python extract_range.py -- <outdir> <movie> <first> <last>"""
import bpy, sys, os
a = sys.argv[sys.argv.index("--")+1:]
out, mp4, f0, f1 = os.path.abspath(a[0]), os.path.abspath(a[1]), int(a[2]), int(a[3])
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.view_settings.view_transform = "Standard"
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1920, 1080, 100
se = sc.sequence_editor_create()
st = se.strips.new_movie("m", mp4, 1, 1, fit_method="FIT")
sc.frame_start, sc.frame_end = f0, f1
sc.render.image_settings.file_format = "JPEG"; sc.render.image_settings.quality = 95
sc.render.filepath = os.path.join(out, "")
bpy.ops.render.render(animation=True)
print("EXTRACTED", f0, f1)
