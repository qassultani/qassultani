"""Shared helpers for building the EDIUS template kit (assets + preview)."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

FPS = 30
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def ease_out(t):
    t = min(max(t, 0.0), 1.0)
    return 1 - (1 - t) ** 3


def fractal_noise(w, h, seed, octaves=6, base=4):
    rng = np.random.default_rng(seed)
    out = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        cw, ch = base * 2 ** o, max(2, int(base * 2 ** o * h / w))
        small = rng.random((ch, cw)).astype(np.float32)
        img = Image.fromarray((small * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
        out += np.asarray(img, np.float32) / 255 * amp
        tot += amp
        amp *= 0.55
    return out / tot


def grunge_texture(w, h, seed=7):
    """Dark brown/charcoal grunge plate like the reference background."""
    n1 = fractal_noise(w, h, seed, 7, 3)
    n2 = fractal_noise(w, h, seed + 1, 5, 8)
    rng = np.random.default_rng(seed + 2)
    grain = rng.random((h, w)).astype(np.float32)
    v = 0.55 * n1 + 0.35 * n2 + 0.10 * grain
    v = (v - v.min()) / (v.max() - v.min())
    v = np.clip((v - 0.25) * 1.6, 0, 1)
    # blotches
    blot = fractal_noise(w, h, seed + 3, 4, 5)
    v = v * (0.7 + 0.5 * (blot > 0.55))
    dark = np.array([22, 19, 18], np.float32)
    light = np.array([92, 78, 66], np.float32)
    rgb = dark + (light - dark) * v[..., None] * 0.75
    # vignette
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
    vig = np.clip(1.15 - 0.55 * d ** 1.6, 0.25, 1)
    rgb *= vig[..., None]
    return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8))


def shape_points(shape, x, y, w, h):
    """Polygon for each mask shape inside box (x, y, w, h)."""
    c = min(w, h) * 0.16
    if shape == "rect":
        return [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
    if shape == "cutcorner":  # top-right and bottom-left corners cut
        return [(x, y), (x + w - c, y), (x + w, y + c), (x + w, y + h), (x + c, y + h), (x, y + h - c)]
    if shape == "parallelogram":
        s = w * 0.12
        return [(x + s, y), (x + w, y), (x + w - s, y + h), (x, y + h)]
    if shape == "pentagon":
        cx, cy, r = x + w / 2, y + h / 2 + h * 0.04, min(w, h) / 2
        return [(cx + r * math.cos(math.radians(-90 + 72 * i)), cy + r * math.sin(math.radians(-90 + 72 * i))) for i in range(5)]
    if shape == "diamond":
        return [(x + w / 2, y), (x + w, y + h / 2), (x + w / 2, y + h), (x, y + h / 2)]
    if shape == "hexagon":
        cx, cy, r = x + w / 2, y + h / 2, min(w, h) / 2
        return [(cx + r * math.cos(math.radians(60 * i)), cy + r * math.sin(math.radians(60 * i))) for i in range(6)]
    raise ValueError(shape)


def hatch(w, h, period=18, thick=7, color=(200, 185, 165, 200), angle_dir=1):
    yy, xx = np.mgrid[0:h, 0:w]
    m = ((xx + angle_dir * yy) % period) < thick
    a = np.zeros((h, w, 4), np.uint8)
    a[m] = color
    return Image.fromarray(a, "RGBA")


def block_mask(w, h, block, progress, seed, reverse=False):
    """Random pixel-block build mask (L image). progress 0..1."""
    gw, gh = math.ceil(w / block), math.ceil(h / block)
    rng = np.random.default_rng(seed)
    thr = rng.random((gh, gw)) * 0.85
    m = (thr < progress).astype(np.uint8) * 255 if not reverse else (thr >= progress).astype(np.uint8) * 255
    img = Image.fromarray(m).resize((gw * block, gh * block), Image.NEAREST).crop((0, 0, w, h))
    return img


def perspective_coeffs(dst, src):
    """Coeffs for Image.transform(PERSPECTIVE): maps output (dst) pts -> input (src) pts."""
    A, B = [], []
    for (x, y), (u, v) in zip(dst, src):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); B.append(u)
        A.append([0, 0, 0, x, y, 1, -v * x, -v * y]); B.append(v)
    return np.linalg.solve(np.array(A, float), np.array(B, float)).tolist()


def y_rotate_quad(x, y, w, h, angle_deg, persp=0.35):
    """Fake 3D rotation around the vertical axis: returns the 4 corners (tl, tr, br, bl)."""
    a = math.radians(angle_deg)
    cx = x + w / 2
    half = w / 2 * math.cos(a)
    dz = math.sin(a) * persp  # >0 => right side farther
    hl, hr = h * (1 + dz) / 2, h * (1 - dz) / 2
    cy = y + h / 2
    return [(cx - half, cy - hl), (cx + half, cy - hr), (cx + half, cy + hr), (cx - half, cy + hl)]
