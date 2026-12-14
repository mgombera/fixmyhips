"""Hip impingement anatomy video: scene build and per-frame render (Blender, background mode).

Usage: Blender -b --python scene.py -- <plain.glb> <landmarks.json> <outdir> [--stills] [--shots 2,3] [--res 1920x1080] [--engine cycles|eevee] [--samples N] [--step N]

Coordinates: the site (glTF) frame is +Y superior, +Z anterior, lateral -X.
Blender's importer turns that into +Z superior, -Y anterior: g2b(x, y, z) = (x, -z, y).
"""
import bpy, sys, json, math, os
from mathutils import Vector, Quaternion, kdtree

argv = sys.argv[sys.argv.index("--") + 1:]
GLB, LANDMARKS, OUT = argv[0], argv[1], argv[2]
def opt(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default
STILLS = "--stills" in argv
SHOTS = [int(s) for s in opt("--shots", "2,3,4,5,6,7,8,9").split(",")]
RES = [int(v) for v in opt("--res", "1920x1080").split("x")]
ENGINE = opt("--engine", "cycles")
SAMPLES = int(opt("--samples", "48"))
STEP = int(opt("--step", "1"))
FPS = 30
HANDLE = 6  # extra frames on each side of a shot, for dissolves

g2b = lambda v: Vector((v[0], -v[2], v[1]))
L = json.load(open(LANDMARKS))
RIM_N = g2b(L["acetabular_rim"]["plane_normal"]).normalized()
ACET_C = g2b(L["acetabulum"]["center"])

def smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)
def lin(c):
    return ((c / 12.92) if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
def hexc(h, a=1.0):
    h = h.lstrip("#")
    return tuple(lin(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)) + (a,)

BONE, CARTILAGE, LABRUM, TEAR, BUMP, ANCHOR, NAVY = "#e8e0cf", "#9fc6e6", "#3aa7f0", "#ff4d4d", "#ff9b57", "#ffffff", "#0c1124"
PINCH_RED = "#ff1f1f"

# ---------- scene ----------
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
scene = bpy.context.scene
O = bpy.data.objects
for o in O:
    if o.type == "MESH":
        o.data.materials.clear()
        for p in o.data.polygons:
            p.use_smooth = True

def world_pts(o):
    return [o.matrix_world @ v.co for v in o.data.vertices]

def make_mat(name, color, rough, coat=0.0, coat_rough=0.3, sheen=0.0, vcol=False, alpha=1.0, mix_to=None, mix_attr=None, alpha_attr=None):
    """Principled material. Returns (material, controls) where controls are node sockets set per frame."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = 0.02
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Coat Roughness"].default_value = coat_rough
    b.inputs["Sheen Weight"].default_value = sheen
    b.inputs["Alpha"].default_value = alpha
    b.inputs["Emission Color"].default_value = hexc(color)
    b.inputs["Emission Strength"].default_value = 0.0
    ctl = {"alpha": b.inputs["Alpha"], "glow": b.inputs["Emission Strength"]}
    if alpha_attr:  # alpha = control value x per-vertex feather
        av = nt.nodes.new("ShaderNodeValue"); av.outputs[0].default_value = alpha
        aa = nt.nodes.new("ShaderNodeAttribute"); aa.attribute_name = alpha_attr
        am = nt.nodes.new("ShaderNodeMath"); am.operation = "MULTIPLY"
        nt.links.new(av.outputs[0], am.inputs[0]); nt.links.new(aa.outputs["Fac"], am.inputs[1])
        nt.links.new(am.outputs[0], b.inputs["Alpha"])
        ctl["alpha"] = av.outputs[0]
    base = nt.nodes.new("ShaderNodeRGB"); base.outputs[0].default_value = hexc(color)
    out = base.outputs[0]
    if mix_to:
        mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"
        nt.links.new(out, mix.inputs["A"]); mix.inputs["B"].default_value = hexc(mix_to)
        val = nt.nodes.new("ShaderNodeValue"); val.outputs[0].default_value = 0.0
        ctl["mix"] = val.outputs[0]
        fac = val.outputs[0]
        if mix_attr:
            at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = mix_attr
            mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"
            nt.links.new(at.outputs["Fac"], mul.inputs[0]); nt.links.new(val.outputs[0], mul.inputs[1])
            fac = mul.outputs[0]
        nt.links.new(fac, mix.inputs["Factor"])
        out = mix.outputs["Result"]
        em = nt.nodes.new("ShaderNodeMix"); em.data_type = "RGBA"  # glow follows the mixed colour
        nt.links.new(out, b.inputs["Emission Color"])
    if vcol:
        at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "Color"
        mul = nt.nodes.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"; mul.inputs["Factor"].default_value = 1.0
        nt.links.new(out, mul.inputs["A"]); nt.links.new(at.outputs["Color"], mul.inputs["B"])
        out = mul.outputs["Result"]
    nt.links.new(out, b.inputs["Base Color"])
    return m, ctl

MAT, CTL = {}, {}
def assign(obj, key, *a, **k):
    if key not in MAT:
        MAT[key], CTL[key] = make_mat(key, *a, **k)
    obj.data.materials.append(MAT[key])

assign(O["pelvis"], "bone_pelvis", BONE, 0.72, 0.08, 0.6, vcol=True)
assign(O["femur"], "bone_femur", BONE, 0.72, 0.08, 0.6, vcol=True)
assign(O["cartilage_acetabulum"], "cart_acet", CARTILAGE, 0.28, 0.6, 0.25, 0.3)
assign(O["cartilage_femoral"], "cart_fem", CARTILAGE, 0.28, 0.6, 0.25, 0.3, alpha=0.95, alpha_attr="feather")
assign(O["labrum_repaired"], "labrum", LABRUM, 0.34, 0.55, 0.3, 0.25, mix_to=PINCH_RED, mix_attr="pinch")
assign(O["labrum_intact"], "labrum_torn_ring", LABRUM, 0.34, 0.55, 0.3, 0.25)
assign(O["labrum_tear"], "tear", TEAR, 0.45, 0.4, 0.35)
assign(O["cam"], "cam", BONE, 0.62, 0.1, 0.5, mix_to=BUMP)
assign(O["anchors"], "implant", ANCHOR, 0.22, 0.9, 0.12)
assign(O["sutures"], "suture", ANCHOR, 0.4, 0.0, 0.3, 0.6)
for n in ("pincer", "capsule"):  # not part of this script
    O[n].hide_render = True

# Femoral head cartilage fades into the bone at its edge (no lip, no shadow line).
def feather_edge(o, width):
    from collections import Counter
    ec = Counter(k for p in o.data.polygons for k in p.edge_keys)
    bv = sorted({i for k, c in ec.items() if c == 1 for i in k})
    kdb = kdtree.KDTree(len(bv))
    for j, i in enumerate(bv): kdb.insert(o.data.vertices[i].co, j)
    kdb.balance()
    at = o.data.attributes.new("feather", "FLOAT", "POINT")
    sc = o.matrix_world.to_scale()[0]
    for v in o.data.vertices:
        at.data[v.index].value = smooth(0.0, width, kdb.find(v.co)[2] * sc)
feather_edge(O["cartilage_femoral"], 0.0025)
# Seat the cartilage on the bone: full thickness in the middle, tapering to flush at its edge (no overhang).
def seat_on(o, bone, width):
    from mathutils.bvhtree import BVHTree
    bm_ = bone.matrix_world
    bvh = BVHTree.FromPolygons([bm_ @ v.co for v in bone.data.vertices], [tuple(p.vertices) for p in bone.data.polygons])
    inv = o.matrix_world.inverted()
    f = o.data.attributes["feather"]
    from collections import Counter
    ec = Counter(k for p in o.data.polygons for k in p.edge_keys)
    bv = sorted({i for k, c in ec.items() if c == 1 for i in k})
    kdb = kdtree.KDTree(len(bv))
    for j, i in enumerate(bv): kdb.insert(o.matrix_world @ o.data.vertices[i].co, j)
    kdb.balance()
    moved = 0
    for v in o.data.vertices:
        w = o.matrix_world @ v.co
        loc, nrm, _, dist = bvh.find_nearest(w)
        if (w - loc).dot(nrm) < 0: nrm = -nrm if dist > 1e-5 and (w - loc).dot(nrm) < -1e-5 and (w.length > loc.length) else nrm
        out = loc.normalized() if loc.length > 0.02 else nrm   # radial on the head
        if out.dot(nrm) < 0.3: out = nrm
        t = smooth(0.0, width, kdb.find(w)[2])
        new = loc + nrm * 0.00015 + out * (min(dist, 0.002) * t)
        moved = max(moved, (new - w).length)
        v.co = inv @ new
    print("SEAT max move mm", round(moved * 1000, 2))
seat_on(O["cartilage_femoral"], O["femur"], 0.008)
O["cartilage_femoral"].visible_shadow = False

# Femur group turns about the femoral head center (the origin).
pivot = bpy.data.objects.new("femur_pivot", None)
scene.collection.objects.link(pivot)
pivot.rotation_mode = "QUATERNION"
FEMUR_GROUP = [O["femur"], O["cartilage_femoral"], O["cam"]]
for o in FEMUR_GROUP:
    o.parent = pivot

def femur_quat(flex, ir, add):
    Z, X = Vector((0, 0, 1)), Vector((1, 0, 0))
    return Quaternion(Z, math.radians(add)) @ Quaternion(X, -math.radians(flex)) @ Quaternion(Z, math.radians(ir))

FLEX_MAX, IR_MAX, ADD_MAX, FLEX_SHARE = 90, 30, 20, 0.6
def pose_at(p):
    flex = FLEX_MAX * min(1, p / FLEX_SHARE)
    k = max(0, (p - FLEX_SHARE) / (1 - FLEX_SHARE))
    return flex, IR_MAX * k, ADD_MAX * k

# Pinch weights on the labrum: distance to the cam at the end of the motion (as on the site).
bpy.context.view_layer.update()
qEnd = femur_quat(FLEX_MAX, IR_MAX, ADD_MAX)
cam_pts = [qEnd @ p for p in world_pts(O["cam"])[::6]]
kd = kdtree.KDTree(len(cam_pts))
for i, p in enumerate(cam_pts):
    kd.insert(p, i)
kd.balance()
lab = O["labrum_repaired"]
attr = lab.data.attributes.new("pinch", "FLOAT", "POINT")
wmax = 0
for i, p in enumerate(world_pts(lab)):
    d = kd.find(p)[2]
    w = 1 - smooth(0.002, 0.01, d)
    attr.data[i].value = w
    wmax = max(wmax, w)
print("PINCH max weight", round(wmax, 3))

# Osteoplasty: recontour the head-neck junction under the cam so that the neck clears the
# labrum and rim through the whole motion (Dr. Gombera, 12/14/2026). Applied from shot 7 on.
from mathutils.bvhtree import BVHTree
def bvh_of(objs):
    vs, fs = [], []
    for o in objs:
        base = len(vs); mw = o.matrix_world
        vs += [mw @ v.co for v in o.data.vertices]
        fs += [[base + i for i in pl.vertices] for pl in o.data.polygons]
    return BVHTree.FromPolygons(vs, fs)
RIM_BVH = bvh_of([O["labrum_repaired"], O["pelvis"]])
fem = O["femur"]
FEM_REST = [v.co.copy() for v in fem.data.vertices]
FEM_W = world_pts(fem)
FEM_N = [(fem.matrix_world.to_3x3() @ v.normal).normalized() for v in fem.data.vertices]
kc = kdtree.KDTree(len(O["cam"].data.vertices))
for i, q in enumerate(world_pts(O["cam"])): kc.insert(q, i)
kc.balance()
CAMD = [kc.find(q)[2] for q in FEM_W]
R_IN, R_OUT = float(opt("--resect-in", "0.006")), float(opt("--resect-out", "0.018"))
ZONE = [i for i, d in enumerate(CAMD) if d < R_OUT]
# Bone only: the weight falls to zero at the edge of the articular cartilage, which is left alone.
kcf = kdtree.KDTree(len(O["cartilage_femoral"].data.vertices))
for i, q in enumerate(world_pts(O["cartilage_femoral"])): kcf.insert(q, i)
kcf.balance()
ZW = {i: (1 - smooth(R_IN, R_OUT, CAMD[i])) * smooth(0.0008, 0.006, kcf.find(FEM_W[i])[2]) for i in ZONE}
POSES = [femur_quat(*pose_at(k / 40)) for k in range(41)]
def clearance(depth, zone_only=True):
    best = (9, None, None)
    for pi, q in enumerate(POSES):
        for i in (ZONE if zone_only else range(0, len(FEM_W), 3)):
            if zone_only and (CAMD[i] > 0.012 or kcf.find(FEM_W[i])[2] < 0.003): continue
            w = ZW.get(i, 0.0)
            pt = q @ (FEM_W[i] - FEM_N[i] * depth * w)
            d = RIM_BVH.find_nearest(pt)[3]
            if d < best[0]: best = (d, pi, i)
    return best
c0 = clearance(0.0)
print("CLEAR before: %.2f mm at pose %s (cam dist %.1f mm)" % (c0[0] * 1000, c0[1], CAMD[c0[2]] * 1000))
ca = clearance(0.0, zone_only=False)
print("CLEAR whole femur before: %.2f mm at pose %s (cam dist %.1f mm)" % (ca[0] * 1000, ca[1], CAMD[ca[2]] * 1000))
GAP = float(opt("--gap", "0.002"))
RESECT = 0.0
while RESECT < 0.008 and clearance(RESECT)[0] < GAP:
    RESECT += 0.0005
c1 = clearance(RESECT)
print("RESECT depth %.1f mm -> clearance %.2f mm at pose %s" % (RESECT * 1000, c1[0] * 1000, c1[1]))
inv_f = fem.matrix_world.inverted()
FEM_OFF = {i: (inv_f.to_3x3() @ (-FEM_N[i] * RESECT * ZW[i])) for i in ZONE}
print("RESECT verts femur", len(FEM_OFF))
_res = [None]
def set_resect(k):
    if _res[0] == k: return
    _res[0] = k
    for i, off in FEM_OFF.items(): fem.data.vertices[i].co = FEM_REST[i] + off * k
    fem.data.update()

# Torn segment peeled away from the rim in its middle (as on the site).
tear = O["labrum_tear"]
P = world_pts(tear)
c = sum(P, Vector()) / len(P)
far = max(P, key=lambda q: (q - c).length_squared)
half = (far - c).length
tan = (far - c).normalized()
d = ((ACET_C - c).normalized() * 0.8 + RIM_N * -0.6).normalized()
inv = tear.matrix_world.inverted()
for v, q in zip(tear.data.vertices, P):
    w = 1 - smooth(0.25, 1, abs((q - c).dot(tan)) / half)
    v.co = inv @ (q + d * 0.0022 * w)
TEAR_C = c

# Anchors and their suture loops, split so they can appear one by one.
def split_loose(o):
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.separate(type="LOOSE"); bpy.ops.object.mode_set(mode="OBJECT")
    parts = list(bpy.context.selected_objects)
    bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")
    return parts
anchor_parts = split_loose(O["anchors"])
suture_parts = split_loose(O["sutures"])
bpy.context.view_layer.update()
# Three anchor sites: cluster every piece to the nearest of 3 seeds spread along the rim.
allp = anchor_parts + suture_parts
axis = max(((a.matrix_world.translation - b.matrix_world.translation) for a in allp for b in allp), key=lambda v: v.length).normalized()
proj = sorted(allp, key=lambda o: o.matrix_world.translation.dot(axis))
lo, hi = proj[0].matrix_world.translation.dot(axis), proj[-1].matrix_world.translation.dot(axis)
GROUPS = [[], [], []]
for o in allp:
    k = (o.matrix_world.translation.dot(axis) - lo) / max(1e-9, hi - lo)
    GROUPS[min(2, int(k * 3))].append(o)
print("ANCHOR groups", [len(g) for g in GROUPS], "anchor pieces", len(anchor_parts), "suture pieces", len(suture_parts))
BASE_SCALE = {o.name: o.scale.copy() for o in allp}
REPAIR_C = sum((o.matrix_world.translation for o in allp), Vector()) / len(allp)

# ---------- camera and light ----------
cam_data = bpy.data.cameras.new("cam"); cam = bpy.data.objects.new("cam", cam_data)
scene.collection.objects.link(cam); scene.camera = cam
cam_data.sensor_fit = "VERTICAL"; cam_data.angle_y = math.radians(38)
cam_data.clip_start, cam_data.clip_end = 0.002, 10
cam.rotation_mode = "QUATERNION"
def look(pos, target, up=Vector((0, 0, 1))):
    cam.location = pos
    f = (target - pos).normalized()
    r = f.cross(up).normalized(); u = r.cross(f)
    from mathutils import Matrix
    cam.rotation_quaternion = Matrix((r, u, -f)).transposed().to_quaternion()

def add_light(name, kind, loc, energy, size=0.3, color=(1, 1, 1), target=Vector((0, 0, 0)), parent=None):
    d = bpy.data.lights.new(name, kind); d.energy = energy; d.color = color
    if kind == "AREA": d.size = size
    if kind == "POINT": d.shadow_soft_size = 0.02
    o = bpy.data.objects.new(name, d); scene.collection.objects.link(o)
    o.location = loc
    if kind != "POINT":
        o.rotation_mode = "QUATERNION"; o.rotation_quaternion = (target - Vector(loc)).to_track_quat("-Z", "Y")
    if parent: o.parent = parent
    return o
add_light("key", "AREA", g2b((-0.35, 0.5, 0.6)), 7.5, 0.5, (1.0, 0.97, 0.92))
add_light("fill", "AREA", g2b((0.55, 0.05, 0.25)), 1.6, 0.6, (0.82, 0.88, 1.0))
add_light("rim", "AREA", g2b((0.3, 0.35, -0.5)), 4.0, 0.4, (0.74, 0.83, 1.0))
add_light("under", "AREA", g2b((-0.1, -0.5, 0.2)), 0.6, 0.6)
head = add_light("headlight", "POINT", (0, 0, 0), 0.03, parent=cam)
head.data.color = (1.0, 0.96, 0.92)

world = bpy.data.worlds.new("w"); scene.world = world; world.use_nodes = True
nt = world.node_tree; nt.nodes.clear()
lp = nt.nodes.new("ShaderNodeLightPath"); bg1 = nt.nodes.new("ShaderNodeBackground"); bg2 = nt.nodes.new("ShaderNodeBackground")
mixs = nt.nodes.new("ShaderNodeMixShader"); outw = nt.nodes.new("ShaderNodeOutputWorld")
bg1.inputs[0].default_value = (0.55, 0.6, 0.75, 1); bg1.inputs[1].default_value = 0.24   # ambient
bg2.inputs[0].default_value = hexc(NAVY); bg2.inputs[1].default_value = 1.0               # what the camera sees
nt.links.new(lp.outputs["Is Camera Ray"], mixs.inputs[0]); nt.links.new(bg1.outputs[0], mixs.inputs[1]); nt.links.new(bg2.outputs[0], mixs.inputs[2])
nt.links.new(mixs.outputs[0], outw.inputs[0])

r = scene.render
r.resolution_x, r.resolution_y, r.resolution_percentage = RES[0], RES[1], 100
r.fps = FPS
r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGB"; r.image_settings.compression = 15
scene.view_settings.view_transform = "Standard"; scene.view_settings.look = "None"
if ENGINE == "cycles":
    r.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "METAL"; prefs.get_devices()
    for dv in prefs.devices: dv.use = True
    scene.cycles.device = "GPU"; scene.cycles.samples = SAMPLES; scene.cycles.use_denoising = True
    scene.cycles.use_adaptive_sampling = True; scene.cycles.adaptive_threshold = 0.02
    scene.cycles.max_bounces = 6; scene.cycles.transparent_max_bounces = 8
    r.use_persistent_data = True
else:
    r.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = SAMPLES
    try:
        scene.eevee.use_raytracing = True; scene.eevee.use_shadows = True
    except Exception as e: print("eevee opt", e)

# ---------- shots ----------
DUR = {2: 6, 3: 6, 4: 6, 5: 10, 6: 5, 7: 6, 8: 6, 9: 6}
TARGET = g2b((0.004, 0.012, 0))
CONTACT = g2b((-0.017, 0.0248, 0.0081))
CONTACT_CAM = CONTACT + g2b((-0.8, 0.5, -0.3)).normalized() * (7.5 / 40)
CAM_C = sum(world_pts(O["cam"]), Vector()) / len(O["cam"].data.vertices)
CAM_DIR = (CAM_C.normalized() * 0.6 + g2b((-0.25, 0.35, 0.9)).normalized()).normalized()
lerp = lambda a, b, t: a + (b - a) * t

def show(o, on):
    o.hide_render = not on
def state(shot, t):
    """Set everything for shot at time t (seconds from the shot start)."""
    femur = shot not in (6, 8)
    before = shot <= 7
    healthy = shot <= 5            # full labrum ring, tear not yet shown
    repaired = shot == 9 or (shot == 8 and t >= 1.5)
    p = 0.0
    cam_mix, cam_alpha, glow, pinch, tear_alpha = 0.0, 1.0, 0.0, 0.0, 1.0
    femur_alpha = 1.0
    if shot == 2:
        az = math.radians(lerp(-24, 24, t / DUR[2]))
        look(TARGET + Vector((math.sin(az), -math.cos(az), 0.06)).normalized() * 0.30, TARGET)
    elif shot == 3:
        k = smooth(0, 4.5, t)
        a = TARGET + Vector((math.sin(math.radians(24)), -math.cos(math.radians(24)), 0.06)).normalized() * 0.30
        tgt_b = ACET_C + RIM_N * 0.012
        b = tgt_b + (RIM_N * 0.55 + g2b((-0.1, 0.3, 0.8))).normalized() * 0.19
        look(a.lerp(b, k), TARGET.lerp(tgt_b, k))
        glow = smooth(1.5, 3.0, t) * (0.75 + 0.25 * math.sin(max(0, t - 3.0) * 2.4 + math.pi / 2))
        
    elif shot in (4, 7):
        k = smooth(0, DUR[shot], t)
        look(CAM_C + CAM_DIR * lerp(0.2, 0.165, k if shot == 4 else 1 - 0.3 * k), CAM_C)
        if shot == 4:
            cam_mix = smooth(1.0, 2.4, t)
        else:
            cam_mix, cam_alpha = 1.0, 1 - smooth(1.5, 4.0, t)
    elif shot in (5, 9):
        look(CONTACT_CAM, CONTACT)
        if shot == 5:
            p = 0.6 * smooth(0.5, 3.0, t) + 0.4 * smooth(3.0, 5.0, t)
            cam_mix = 1.0
            pinch = smooth(0.86, 0.98, p) * (0.8 + 0.2 * math.cos(max(0, t - 5.0) * 3.0))
        else:
            p = 0.6 * smooth(0.5, 3.2, t) + 0.4 * smooth(3.2, 5.0, t)
            cam_alpha = 0.0
    elif shot in (6, 8):
        k = smooth(0, DUR[shot], t)
        look(ACET_C + RIM_N * lerp(0.16, 0.135, k), ACET_C.lerp(TEAR_C, 0.35))
        if shot == 8:
            tear_alpha = 1 - smooth(1.5, 2.6, t)
    set_resect(round(smooth(1.5, 4.0, t), 3) if shot == 7 else (1.0 if shot >= 8 else 0.0))
    flex, ir, add = pose_at(p)
    pivot.rotation_quaternion = femur_quat(flex, ir, add)
    show(O["femur"], femur); show(O["cartilage_femoral"], femur)
    show(O["cam"], femur and shot <= 7 and cam_alpha > 0.003)
    show(O["labrum_repaired"], healthy or repaired)
    show(O["labrum_intact"], not healthy and not repaired)
    show(O["labrum_tear"], not healthy and shot != 9 and tear_alpha > 0.003)
    for i, g in enumerate(GROUPS):
        t0 = 2.9 + 0.8 * i
        s = 1.0 if shot == 9 else (smooth(t0, t0 + 0.45, t) if shot == 8 else 0.0)
        for o in g:
            show(o, s > 0.003); o.scale = BASE_SCALE[o.name] * max(s, 0.001)
    CTL["cam"]["mix"].default_value = cam_mix
    CTL["cam"]["alpha"].default_value = cam_alpha
    CTL["cam"]["glow"].default_value = 0.35 * cam_mix * (1 if shot != 5 else 0.4)
    CTL["labrum"]["glow"].default_value = 0.9 * glow + 0.5 * pinch
    CTL["labrum"]["mix"].default_value = pinch
    CTL["tear"]["alpha"].default_value = tear_alpha
    CTL["bone_femur"]["alpha"].default_value = femur_alpha
    CTL["cart_fem"]["alpha"].default_value = 0.95 * femur_alpha

if "--measure" in argv: SHOTS = []
for shot in SHOTS:
    n = DUR[shot] * FPS
    frames = [n // 2] if STILLS else range(-HANDLE, n + HANDLE, STEP)
    if STILLS and shot in (5,): frames = [int(7.5 * FPS)]
    if STILLS and shot in (8,): frames = [int(5.5 * FPS)]
    if STILLS and shot in (7,): frames = [int(5.0 * FPS)]
    if STILLS and shot in (9,): frames = [int(5.5 * FPS)]
    if STILLS and shot in (3, 4): frames = [int(4.5 * FPS)]
    for f in frames:
        path = os.path.join(OUT, f"shot{shot:02d}" + ("" if not STILLS else "_still"), f"{f + HANDLE:04d}.png")
        if os.path.exists(path) and not STILLS:
            continue
        state(shot, f / FPS)
        r.filepath = path
        bpy.ops.render.render(write_still=True)
print("DONE")
