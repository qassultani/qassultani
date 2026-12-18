"""Render the 1920x1080 / 30p asset library for the EDIUS template.

Outputs into ../assets:
  backgrounds/   grunge_bg_loop.mp4 (opaque, slow drift)
  overlays/      particles_*/  hud_ring_*/  hatch_header.png  (PNG sequences with alpha)
  transitions/   stripes_wipe_*/  glitch_*/  (alpha PNG seq)  +  *_matte.mp4 (B/W luma mattes)
  masks/         *_matte.png (white on black) and *_alpha.png (shape with transparency)
  lower_thirds/  bar_reveal_rtl_*/  bar_reveal_ltr_*/  (alpha PNG seq)
"""
import math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(__file__))
from common import *

W, H = 1920, 1080
OUT = os.path.join(os.path.dirname(__file__), "..", "assets")


def d(*p):
    path = os.path.join(OUT, *p)
    os.makedirs(path, exist_ok=True)
    return path


def seq_dir(cat, name):
    return d(cat, name)


def save_frame(img, folder, i, prefix):
    img.save(os.path.join(folder, f"{prefix}_{i:04d}.png"), optimize=False, compress_level=6)


def ffmpeg(args):
    subprocess.run(["ffmpeg", "-v", "error", "-y"] + args, check=True)


# ---------------------------------------------------------------- background
def background():
    big = grunge_texture(W + 240, H + 140, seed=11)
    tmp = os.path.join(d("backgrounds"), "_bg_plate.png")
    big.save(tmp)
    # 20 s slow diagonal drift + subtle flicker, seamless enough for looping by ping-pong
    out = os.path.join(d("backgrounds"), "grunge_bg_loop.mp4")
    ffmpeg(["-loop", "1", "-framerate", "30", "-i", tmp, "-t", "20",
            "-vf", "crop=1920:1080:'120+110*sin(2*PI*t/20)':'70+60*cos(2*PI*t/20)',"
                   "eq=brightness='0.015*sin(2*PI*t*0.7)':eval=frame,format=yuv420p",
            "-c:v", "libx264", "-crf", "22", "-preset", "slow", out])
    big.crop((120, 70, 120 + W, 70 + H)).save(os.path.join(d("backgrounds"), "grunge_bg_still.png"))
    os.remove(tmp)


# ---------------------------------------------------------------- particles
def particles():
    folder = seq_dir("overlays", "particles_10s_loop")
    rng = np.random.default_rng(3)
    n = 70
    x0, y0 = rng.random(n) * W, rng.random(n) * H
    size = rng.choice([3, 4, 6, 8, 10, 14], n, p=[.3, .25, .2, .12, .08, .05])
    ph, sp = rng.random(n) * 2 * math.pi, rng.integers(1, 3, n)
    ax, ay = rng.random(n) * 40 + 10, rng.random(n) * 30 + 10
    N = 10 * FPS
    for i in range(N):
        t = i / N * 2 * math.pi
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dr = ImageDraw.Draw(img)
        for k in range(n):
            x = x0[k] + ax[k] * math.sin(t * sp[k] + ph[k])
            y = y0[k] + ay[k] * math.cos(t * sp[k] + ph[k])
            a = int(255 * (0.35 + 0.65 * (0.5 + 0.5 * math.sin(3 * t * sp[k] + ph[k] * 2)) ** 2))
            s = size[k]
            dr.rectangle([x, y, x + s, y + s], fill=(255, 255, 255, a))
        save_frame(img, folder, i, "particles")


# ---------------------------------------------------------------- HUD ring
def hud_ring():
    folder = seq_dir("overlays", "hud_ring_4s_loop")
    S = 900
    N = 4 * FPS
    for i in range(N):
        t = i / N
        img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        dr = ImageDraw.Draw(img)
        c = S / 2
        def arc(r, a0, a1, wdt, alpha):
            dr.arc([c - r, c - r, c + r, c + r], a0, a1, fill=(235, 235, 235, alpha), width=wdt)
        rot = t * 360
        for k in range(3):
            arc(330, rot + k * 120, rot + k * 120 + 95, 3, 170)
        for k in range(4):
            arc(375, -rot * 0.5 + k * 90 + 20, -rot * 0.5 + k * 90 + 70, 2, 120)
        arc(400, rot * 0.25, rot * 0.25 + 200, 1, 90)
        for k in range(36):  # tick marks
            a = math.radians(k * 10 + rot * 0.25)
            r1, r2 = 420, 432 if k % 3 else 445
            dr.line([c + r1 * math.cos(a), c + r1 * math.sin(a), c + r2 * math.cos(a), c + r2 * math.sin(a)],
                    fill=(235, 235, 235, 110), width=2)
        save_frame(img, folder, i, "hud_ring")


# ---------------------------------------------------------------- stripes wipe (3.5 s in the reference)
def stripes_wipe():
    folder = seq_dir("transitions", "stripes_wipe_24f")
    N = 24
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    mattes = []
    for i in range(N):
        t = i / (N - 1)
        cover = ease(t / 0.4)              # 0-40 %: stripes sweep in from the left (diagonal edge)
        thin = ease((t - 0.55) / 0.45)     # 55-100 %: stripes get thinner and vanish
        edge = (xx + (H - yy) * 0.6) < cover * (W + H * 0.6 + 40)
        period = 46
        thick = 30 * (1 - thin)
        stripe = ((xx + yy) % period) < thick
        m = edge & stripe
        a = np.zeros((H, W, 4), np.uint8)
        a[m] = (205, 188, 168, 215)
        # behind the stripes a darker veil that hides scene A, then disappears
        veil = edge & ~stripe
        a[veil] = (40, 34, 30, int(200 * (1 - thin)))
        save_frame(Image.fromarray(a, "RGBA"), folder, i, "stripes")
        mattes.append(255 if t >= 0.45 else 0)
    # cut point info
    with open(os.path.join(folder, "README.txt"), "w", encoding="utf-8") as f:
        f.write("Put this on the top track over the cut. Cut A->B at frame 11 (fully covered).\n")


# ---------------------------------------------------------------- glitch
def glitch():
    folder = seq_dir("transitions", "glitch_12f")
    rng = np.random.default_rng(5)
    for i in range(12):
        a = np.zeros((H, W, 4), np.uint8)
        strength = math.sin(math.pi * (i + 0.5) / 12)
        for _ in range(int(4 + 22 * strength)):
            y = rng.integers(0, H); hgt = rng.integers(2, 40)
            x = rng.integers(-200, W); wd = rng.integers(80, 900)
            col = rng.choice([0, 1, 2])
            c = [(255, 255, 255), (120, 200, 255), (255, 90, 90)][col]
            a[y:y + hgt, max(0, x):min(W, x + wd)] = (*c, int(rng.integers(60, 200) * strength))
        noise = (rng.random((H // 4, W // 4)) * 255 * strength * 0.25).astype(np.uint8)
        n = np.asarray(Image.fromarray(noise).resize((W, H), Image.NEAREST))
        a[..., 3] = np.maximum(a[..., 3], (n * 0.5).astype(np.uint8))
        a[..., :3][a[..., 3] > 0] = np.maximum(a[..., :3][a[..., 3] > 0], 160)
        save_frame(Image.fromarray(a, "RGBA"), folder, i, "glitch")


# ---------------------------------------------------------------- pixel-block mattes
def block_mattes():
    base = d("transitions")
    for name, rev, n in [("pixel_build_in_15f", False, 15), ("pixel_build_out_12f", True, 12)]:
        folder = seq_dir("transitions", name + "_png")
        for i in range(n):
            p = ease_out((i + 1) / n)
            m = block_mask(W, H, 60, p * 1.18, seed=9, reverse=rev)
            save_frame(m.convert("L"), folder, i, name)
        ffmpeg(["-framerate", "30", "-i", os.path.join(folder, name + "_%04d.png"),
                "-c:v", "libx264", "-crf", "10", "-pix_fmt", "yuv420p", os.path.join(base, name + "_matte.mp4")])


# ---------------------------------------------------------------- shape masks
def masks():
    folder = d("masks")
    boxes = {
        "cutcorner": (560, 240, 800, 600), "parallelogram": (460, 290, 1000, 500), "pentagon": (560, 140, 800, 800),
        "diamond": (610, 190, 700, 700), "hexagon": (560, 140, 800, 800), "rect": (460, 240, 1000, 600),
    }
    for name, box in boxes.items():
        pts = shape_points(name, *box)
        m = Image.new("L", (W, H), 0)
        ImageDraw.Draw(m).polygon(pts, fill=255)
        m.save(os.path.join(folder, f"{name}_matte.png"))
        a = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(a).polygon(pts, fill=(255, 255, 255, 255))
        a.save(os.path.join(folder, f"{name}_alpha.png"))
    # outline frames (thin white border to put on top of masked cards)
    for name in ("pentagon", "cutcorner"):
        pts = shape_points(name, *boxes[name])
        a = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(a).line(pts + [pts[0]], fill=(255, 255, 255, 220), width=3)
        a.save(os.path.join(folder, f"{name}_outline.png"))


# ---------------------------------------------------------------- lower third
def lower_third():
    for direction in ("rtl", "ltr"):
        folder = seq_dir("lower_thirds", f"bar_reveal_{direction}_60f")
        N = 60
        for i in range(N):
            t = i / FPS
            img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            dr = ImageDraw.Draw(img)
            bx, by, bh, bw = 1520, 860, 58, 760          # anchored at the right (RTL text)
            bar_h = bh * ease_out(t / 0.25)
            box_w = bw * ease_out((t - 0.2) / 0.6)
            if box_w > 1:
                dr.rectangle([bx - box_w, by, bx, by + bh], fill=(0, 0, 0, 200))
            if bar_h > 1:
                dr.rectangle([bx + 6, by + (bh - bar_h) / 2, bx + 16, by + (bh + bar_h) / 2], fill=(255, 255, 255, 255))
            if direction == "ltr":
                img = img.transpose(Image.FLIP_LEFT_RIGHT)
            save_frame(img, folder, i, f"lt_{direction}")


def hatch_header():
    hatch(420, 46, color=(220, 210, 195, 170)).save(os.path.join(d("overlays"), "hatch_header.png"))


if __name__ == "__main__":
    jobs = sys.argv[1:] or ["background", "particles", "hud_ring", "stripes_wipe", "glitch",
                            "block_mattes", "masks", "lower_third", "hatch_header"]
    for j in jobs:
        print("rendering", j, flush=True)
        globals()[j]()
