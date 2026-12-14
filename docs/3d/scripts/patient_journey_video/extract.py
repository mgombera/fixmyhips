"""Extract a clip to 1920x1080 JPEG frames. Usage: Blender -b --python extract.py -- <outdir> <clip.mp4>..."""
import bpy, sys, os
a = sys.argv[sys.argv.index("--")+1:]
out = os.path.abspath(a[0])
for mp4 in a[1:]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.view_settings.view_transform = "Standard"
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1920, 1080, 100
    se = sc.sequence_editor_create()
    st = se.strips.new_movie("m", os.path.abspath(mp4), 1, 1, fit_method="FIT")
    st.transform.filter = "CUBIC_MITCHELL" if "CUBIC_MITCHELL" in [e.identifier for e in st.transform.bl_rna.properties["filter"].enum_items] else st.transform.filter
    sc.frame_start, sc.frame_end = 1, st.frame_final_duration
    sc.render.image_settings.file_format = "JPEG"; sc.render.image_settings.quality = 95
    name = os.path.basename(mp4)[:-4]
    sc.render.filepath = os.path.join(out, name, "")
    bpy.ops.render.render(animation=True)
    print("EXTRACTED", name, st.frame_final_duration, st.transform.filter)
