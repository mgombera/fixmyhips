"""Replace the picture on the operating room monitors with real arthroscopy footage.
Usage: python3 monitor_comp.py <clip_frames_dir> <footage_frames_dir> <footage_first_frame> <out_dir> [--debug]
Tracks each monitor's dark screen area frame by frame (edge scans from the previous quad, line fits, temporal smoothing),
then perspective-warps the matching footage frame into it."""
import sys, os, glob
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

clip_dir, foot_dir, foot0, out_dir = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
DEBUG = "--debug" in sys.argv
frames = sorted(glob.glob(os.path.join(clip_dir, "*.jpg")))
N = len(frames)
os.makedirs(out_dir, exist_ok=True)

# Frame 1: rough corners of each screen's dark area (TL, TR, BR, BL), and how far the lit picture sits inside it.
INIT = {"big": ([(975, 85), (1610, 15), (1612, 458), (975, 458)], 0.955),
        "small": ([(632, 320), (848, 316), (848, 469), (632, 469)], 0.985)}

def lum(path):
    return np.asarray(Image.open(path).convert("L"), dtype=np.float32)

def scan(L, p, step, n=30, inset=9):
    """From a point inside the dark screen, walk outward along step until the bezel; return the subpixel crossing."""
    H, W = L.shape
    q = p - step * inset
    lo = None; prev = None
    for i in range(n + inset):
        x, y = q + step * i
        xi, yi = int(round(x)), int(round(y))
        if not (0 <= xi < W and 0 <= yi < H): return None
        v = L[yi, xi]
        if lo is None:
            if v > 60: return None          # start point is in the scope picture or an occluder, not the black
            lo = v
        lo = min(lo, v)
        thr = lo + 22
        if v > thr and prev is not None and i > 2:
            t = (thr - prev) / max(v - prev, 1e-3)
            return q + step * (i - 1 + min(max(t, 0), 1))
        prev = v
    return None

def fit_line(pts):
    """Robust total least squares line through points: returns (point, direction)."""
    pts = np.array(pts)
    for _ in range(3):
        c = pts.mean(0); u, s, vt = np.linalg.svd(pts - c); d = vt[0]; nrm = vt[1]
        r = np.abs((pts - c) @ nrm)
        keep = r <= max(1.2, 2.0 * np.median(r))
        if keep.all() or keep.sum() < 6: break
        pts = pts[keep]
    return c, d

def cross(l1, l2):
    (p, d), (q, e) = l1, l2
    t = np.linalg.solve(np.array([d, -e]).T, q - p)
    return p + d * t[0]

def refine(L, quad, n=30, inset=9):
    TL, TR, BR, BL = quad
    cen = quad.mean(0)
    edges = []
    # (start, end, fractions along the edge to sample). Top/bottom: corner zones only (the scope circle sits mid-edge).
    zones_tb = np.linspace(0.03, 0.97, 70)     # points that start in the scope picture are skipped by scan()
    zones_lr = np.linspace(0.05, 0.95, 50)
    for a, b, zs in ((TL, TR, zones_tb), (TR, BR, zones_lr), (BR, BL, zones_tb), (BL, TL, zones_lr)):
        e = (b - a); e /= np.linalg.norm(e)
        nrm = np.array([e[1], -e[0]])
        if nrm @ (cen - (a + b) / 2) > 0: nrm = -nrm          # outward
        pts = [r for r in (scan(L, a + (b - a) * z, nrm, n, inset) for z in zs) if r is not None]
        if len(pts) < 6: return None
        edges.append(fit_line(pts))
    t, r, b, l = edges
    return np.array([cross(l, t), cross(t, r), cross(r, b), cross(b, l)])

tracks = {}
for name, (q0, _) in INIT.items():
    L = lum(frames[0])
    q = np.array(q0, dtype=np.float64)
    q2 = refine(L, q, 45, 25); assert q2 is not None, "no edges found for " + name
    q = q2
    for _ in range(2):
        q2 = refine(L, q); q = q2 if q2 is not None else q
    tr = [q]
    miss = 0
    for f in frames[1:]:
        L = lum(f)
        q2 = refine(L, tr[-1])
        if q2 is not None: q2b = refine(L, q2); q2 = q2b if q2b is not None else q2
        if q2 is None or np.abs(q2 - tr[-1]).max() > 14:
            miss += 1; q2 = tr[-1] + (tr[-1] - tr[-2] if len(tr) > 1 else 0)
        tr.append(q2)
    tr = np.array(tr)                                           # N x 4 x 2
    t = np.linspace(-1, 1, N)
    sm = np.empty_like(tr)
    for c in range(4):
        for k in range(2):
            sm[:, c, k] = np.polyval(np.polyfit(t, tr[:, c, k], 7), t)
    res = np.abs(sm - tr)
    print(f"TRACK {name}: misses {miss}, residual mean {res.mean():.2f} px, max {res.max():.2f} px, "
          f"first {np.round(sm[0]).astype(int).tolist()} last {np.round(sm[-1]).astype(int).tolist()}")
    tracks[name] = sm

def coeffs(dst, src):
    """PIL PERSPECTIVE coefficients mapping output (dst) pixels to input (src) pixels."""
    A, B = [], []
    for (x, y), (u, v) in zip(dst, src):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); B.append(u)
        A.append([0, 0, 0, x, y, 1, -v * x, -v * y]); B.append(v)
    return np.linalg.solve(np.array(A, dtype=np.float64), np.array(B, dtype=np.float64)).tolist()

for k, f in enumerate(frames):
    base = Image.open(f).convert("RGB")
    src_full = Image.open(os.path.join(foot_dir, "%04d.jpg" % (foot0 + round(k * 29.97 / 24)))).convert("RGB")
    for name, tr in tracks.items():
        outer = tr[k]
        quad = outer.mean(0) + (outer - outer.mean(0)) * INIT[name][1]
        # Black out the old picture first, just inside the bezel.
        ImageDraw.Draw(base).polygon([tuple(p) for p in outer.mean(0) + (outer - outer.mean(0)) * 0.992], fill=(7, 9, 12))
        x0, y0 = np.floor(quad.min(0)).astype(int) - 3
        x1, y1 = np.ceil(quad.max(0)).astype(int) + 3
        w, h = x1 - x0, y1 - y0
        sw = int(w * 1.6); sh = int(sw * 9 / 16)
        src = src_full.resize((sw, sh), Image.LANCZOS)
        # Match the room: lift the blacks to the clip's screen black, cool the picture slightly, soften to the clip's sharpness.
        a = np.asarray(src, dtype=np.float32)
        a = a * np.array([0.95, 0.97, 1.0]) + np.array([8, 11, 16])
        src = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
        dst = quad - np.array([x0, y0])
        co = coeffs(dst, [(0, 0), (sw, 0), (sw, sh), (0, sh)])
        warped = src.transform((w, h), Image.PERSPECTIVE, co, Image.BICUBIC)
        S = 4
        m = Image.new("L", (w * S, h * S), 0)
        ImageDraw.Draw(m).polygon([tuple(p * S) for p in dst], fill=255)
        m = m.resize((w, h), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.6))
        warped = warped.filter(ImageFilter.GaussianBlur(1.0 if name == "big" else 0.7))
        base.paste(warped, (int(x0), int(y0)), m)
        if DEBUG:
            ImageDraw.Draw(base).polygon([tuple(p) for p in outer], outline=(0, 255, 0))
    base.save(os.path.join(out_dir, os.path.basename(f)), quality=95)
print("COMPOSITED", N)
