"""Assemble the anatomy video in Blender's sequencer: shots, dissolves, cards, burned-in captions.
Usage: Blender -b --python assemble.py -- <frames_dir> <fonts_dir> <out> [--stills]"""
import bpy, sys, os, glob
argv = sys.argv[sys.argv.index("--") + 1:]
FR, FONTS, OUT = [os.path.abspath(v) for v in argv[:3]]
STILLS = "--stills" in argv
FPS, H = 30, 6
def lin(c): return (c / 12.92) if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
def hexc(h, a=1.0):
    h = h.lstrip("#"); return tuple(int(h[i:i+2], 16) / 255 for i in (0, 2, 4)) + (a,)
NAVY, TEXT, ACCENT, MUTED = "#0c1124", "#e8ecf1", "#4db8ff", "#a3adc2"

# (shot, start s, end s, caption cues [(start, end, text)])
SHOTS = [
 (1, 0, 4, [(0, 4, "Understanding Hip Impingement · Developed by Mufaddal Gombera, MD · www.gomberamd.com")]),
 (2, 4, 10, [(4, 10, "Your hip is a ball (the femoral head) in a socket (the acetabulum).")]),
 (3, 10, 16, [(10, 16, "The labrum is a ring of cartilage around the rim of the socket.")]),
 (4, 16, 22, [(16, 22, "A cam bump is extra bone where the ball meets the neck of the femur.")]),
 (5, 22, 32, [(22, 27.5, "When the hip bends and turns inward, the cam pinches the labrum."), (27.5, 32, "Repeated pinching damages the labrum and cartilage.")]),
 (6, 32, 37, [(32, 37, "This is femoroacetabular impingement (FAI), and it often leads to a labral tear.")]),
 (7, 37, 43, [(37, 43, "Arthroscopy reshapes the bone. This is called osteoplasty.")]),
 (8, 43, 49, [(43, 49, "The labrum is repaired back to the bone with anchors and sutures.")]),
 (9, 49, 55, [(49, 55, "After osteoplasty, the hip moves without pinching the labrum.")]),
 (10, 55, 58, [(55, 58, "Understanding Hip Impingement · Developed by Mufaddal Gombera, MD · www.gomberamd.com")]),
]
TOTAL = 58 * FPS

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage, sc.render.fps = 1920, 1080, 100, FPS
sc.frame_start, sc.frame_end = 1, TOTAL
sc.view_settings.view_transform = "Standard"
se = sc.sequence_editor_create()
ST = se.strips if hasattr(se, "strips") else se.sequences
inter = bpy.data.fonts.load(os.path.join(FONTS, "inter/files/inter-latin-600-normal.woff2"))
barlow = bpy.data.fonts.load(os.path.join(FONTS, "barlow-condensed/files/barlow-condensed-latin-800-normal.woff2"))
F = lambda s: int(round(s * FPS)) + 1

def color(name, ch, a, b, hx):
    s = ST.new_effect(name, "COLOR", ch, frame_start=a, length=b - a); s.color = hexc(hx)[:3]; return s
def text(name, ch, a, b, txt, font, size, hx, y, x=0.5, box=False, anchor="CENTER", wrap=0.0):
    s = ST.new_effect(name, "TEXT", ch, frame_start=a, length=b - a)
    s.text = txt; s.font = font; s.font_size = size; s.color = hexc(hx)
    s.location = (x, y); s.wrap_width = wrap
    for k, v in (("anchor_x", anchor), ("anchor_y", "CENTER"), ("alignment_x", "CENTER")):
        try: setattr(s, k, v)
        except Exception as e: print("textprop", k, e)
    s.use_shadow = False
    if box:
        s.use_box = True; s.box_color = hexc(NAVY, 0.82); s.box_margin = 0.012
        try: s.box_roundness = 0.25
        except Exception: pass
    return s
def fade(s, a, b, n=8, fin=True, fout=True):
    s.blend_type = "ALPHA_OVER"
    keys = ([(a, 0.0), (a + n, 1.0)] if fin else [(a, 1.0)]) + ([(b - n, 1.0), (b, 0.0)] if fout else [])
    for f, v in keys:
        s.blend_alpha = v; s.keyframe_insert("blend_alpha", frame=f)

color("bg", 1, 1, TOTAL + 1, NAVY)
# 3D shots with 12-frame dissolves (each shot has H extra frames on both sides).
prev = None
for shot, a, b, cues in SHOTS:
    if shot in (1, 10): continue
    ch = 2 + (shot % 2) * 2
    if STILLS:
        f = sorted(glob.glob(os.path.join(FR, f"shot{shot:02d}_still", "*.png")))[0]
        s = ST.new_image(f"s{shot}", f, ch, F(a) - H)
        fs, fe = F(a) - H, F(b) + H
        s.frame_final_duration = fe - fs
        print("STRIP", shot, s.frame_final_start, s.frame_final_end, s.channel)
    else:
        files = sorted(glob.glob(os.path.join(FR, f"shot{shot:02d}", "*.png")))
        s = ST.new_image(f"s{shot}", files[0], ch, F(a) - H)
        for f in files[1:]: s.elements.append(os.path.basename(f))
    s.blend_type = "ALPHA_OVER"
    A, B = F(a) - H, F(b) + H
    first, last = shot == 2, shot == 9
    for f, v in ((A, 0.0), (A + 2 * H, 1.0), (B - 2 * H, 1.0), (B, 0.0)):
        if ch == 2 and not (first and f <= A + 2 * H) and not (last and f >= B - 2 * H):
            continue  # the lower channel stays solid; the upper one dissolves over it
        s.blend_alpha = v; s.keyframe_insert("blend_alpha", frame=f)
    if ch == 2 and not first and not last:
        s.blend_alpha = 1.0

# Captions (shots 2 to 9), bottom of the frame.
for shot, a, b, cues in SHOTS:
    if shot in (1, 10): continue
    for i, (ca, cb, txt) in enumerate(cues):
        t = text(f"cap{shot}_{i}", 8, F(ca) + 4, F(cb) - 4, txt, inter, 46, TEXT, 0.105, box=True, wrap=0.86)
        fade(t, F(ca) + 4, F(cb) - 4)

# Title card and end card.
def logo(ch, a, b, y, size):
    import blf
    fid = blf.load(barlow.filepath); blf.size(fid, size)
    w = {k: blf.dimensions(fid, k)[0] / 1920 for k in ("FIX", "/", "MY HIPS")}
    gap = 0.004
    tot = w["FIX"] + w["/"] + w["MY HIPS"] + 2 * gap
    x = 0.5 - tot / 2
    out = [text("lg1", ch, a, b, "FIX", barlow, size, TEXT, y, x, anchor="LEFT")]
    x += w["FIX"] + gap
    out.append(text("lg2", ch + 1, a, b, "/", barlow, size, ACCENT, y, x, anchor="LEFT"))
    x += w["/"] + gap
    out.append(text("lg3", ch + 2, a, b, "MY HIPS", barlow, size, TEXT, y, x, anchor="LEFT"))
    print("LOGO widths", w)
    return out
a, b = F(0), F(4) + H
card = [color("c1", 10, a, b, NAVY)] + logo(11, a, b, 0.66, 170) + [text("t1", 14, a, b, "Understanding Hip Impingement", inter, 60, TEXT, 0.46),
        text("t2", 15, a, b, "Developed by Mufaddal Gombera, MD", inter, 44, MUTED, 0.345),
        text("t3", 16, a, b, "www.gomberamd.com", inter, 40, MUTED, 0.265)]
for s in card: fade(s, a, b, n=2 * H, fin=False)
a, b = F(55) - H, TOTAL + 1
card = [color("c2", 10, a, b, NAVY), text("e1", 14, a, b, "Understanding Hip Impingement", inter, 60, TEXT, 0.46),
        text("e2", 15, a, b, "Developed by Mufaddal Gombera, MD", inter, 44, MUTED, 0.345),
        text("e3", 16, a, b, "www.gomberamd.com", inter, 40, MUTED, 0.265)] + logo(11, a, b, 0.66, 170)
for s in card: fade(s, a, b, n=2 * H, fout=False)

r = sc.render
if STILLS:
    r.image_settings.file_format = "JPEG"; r.image_settings.quality = 88
    for shot, a, b, cues in SHOTS:
        sc.frame_set(F((a + b) / 2)); r.filepath = os.path.join(OUT, f"shot{shot:02d}.jpg")
        bpy.ops.render.render(write_still=True)
else:
    try: r.image_settings.media_type = "VIDEO"
    except Exception: pass
    r.image_settings.file_format = "FFMPEG"
    r.ffmpeg.format = "MPEG4"; r.ffmpeg.codec = "H264"
    r.ffmpeg.constant_rate_factor = argv[argv.index("--crf") + 1] if "--crf" in argv else "HIGH"
    r.ffmpeg.ffmpeg_preset = "GOOD"; r.ffmpeg.gopsize = 60; r.ffmpeg.audio_codec = "NONE"
    r.filepath = OUT
    bpy.ops.render.render(animation=True)
print("DONE")
