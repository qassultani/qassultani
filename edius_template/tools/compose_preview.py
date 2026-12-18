"""Assemble the full template preview (guide track) from the scene list in timeline.py.

Renders ../template_preview_720p.mp4 using the asset library and numbered placeholders,
so every card shows which media slot (01, 02, ...) you replace in EDIUS.
"""
import math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
sys.path.insert(0, os.path.dirname(__file__))
from common import *
from timeline import SCENES, TOTAL, TRANSITIONS, TEXTS, LOWER_THIRDS, RINGS, END_SLOT

ROOT = os.path.join(os.path.dirname(__file__), "..")
A = os.path.join(ROOT, "assets")
PW, PH = 1280, 720
K = PW / 1920
FONT_S = ImageFont.truetype(FONT_B, 26)


def S(v):
    return v * K


bg_still = Image.open(os.path.join(A, "backgrounds", "grunge_bg_still.png")).convert("RGB")
bg_big = bg_still.resize((PW + 80, PH + 46))


def load_seq(folder, prefix, n, size=None):
    out = []
    for i in range(n):
        im = Image.open(os.path.join(A, folder, f"{prefix}_{i:04d}.png")).convert("RGBA")
        out.append(im.resize(size or (PW, PH), Image.BILINEAR))
    return out


particles = load_seq("overlays/particles_10s_loop", "particles", 300)
ring = load_seq("overlays/hud_ring_4s_loop", "hud_ring", 120, (int(900 * K), int(900 * K)))
stripes = load_seq("transitions/stripes_wipe_24f", "stripes", 24)
glitch = load_seq("transitions/glitch_12f", "glitch", 12)
lt_rtl = load_seq("lower_thirds/bar_reveal_rtl_60f", "lt_rtl", 60)
hatch_img = Image.open(os.path.join(A, "overlays", "hatch_header.png")).convert("RGBA")


def placeholder(slot, w, h, t):
    """Moving placeholder footage: tinted gradient + slot number."""
    rng = np.random.default_rng(slot)
    c1 = np.array(rng.integers(60, 170, 3), np.float32)
    c2 = c1 * 0.45
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    g = (np.sin((xx / max(w, 1)) * 3 + t * 0.8 + slot) + np.cos((yy / max(h, 1)) * 2.5 - t * 0.6)) * 0.25 + 0.5
    rgb = c2 + (c1 - c2) * g[..., None]
    im = Image.fromarray(rgb.astype(np.uint8))
    dr = ImageDraw.Draw(im)
    txt = f"{slot:02d}"
    f = ImageFont.truetype(FONT_B, max(14, int(min(w, h) * 0.32)))
    bb = dr.textbbox((0, 0), txt, font=f)
    dr.text(((w - bb[2]) / 2, (h - bb[3]) / 2 - bb[1] / 2), txt, font=f, fill=(255, 255, 255))
    return im


def card_layer(frame, card, t):
    """Render one card (dict from timeline) onto frame (RGBA)."""
    t0, t1 = card["in"], card["out"]
    if t < t0 or t > t1 + 0.6:
        return
    x, y, w, h = card["box"]
    anim_in, anim_out = card.get("anim", "pixel"), card.get("anim_out", "pixel")
    lt, lo = t - t0, t1 - t  # local time since in / until out
    dx = dy = 0.0
    scale, angle, alpha = 1.0, 0.0, 1.0
    pmask = 1.0
    if anim_in == "slide":
        p = ease_out(lt / 0.5); dx = (1 - p) * card.get("from_dx", 300); alpha = p
    elif anim_in == "tilt":
        p = ease_out(lt / 0.6); angle = (1 - p) * card.get("from_angle", 70); alpha = min(1, lt / 0.25)
    elif anim_in == "pixel":
        pmask = ease_out(lt / 0.45)
    elif anim_in == "scale":
        p = ease_out(lt / 0.5); scale = 0.6 + 0.4 * p; alpha = p
    # gentle drift (push-in on the whole card) while held
    drift = card.get("drift", (0, 0))
    dx += drift[0] * lt; dy += drift[1] * lt
    if lo < 0:  # out animation
        q = min(1, -lo / 0.35)
        if anim_out == "pixel":
            pmask = min(pmask, 1 - q)
        elif anim_out == "zoom":
            q = ease(-lo / 0.6); scale *= 1 + 7 * q ** 2; alpha = 1 - max(0, q - 0.7) / 0.3
        else:
            alpha = min(alpha, 1 - q)
    if pmask <= 0 or alpha <= 0:
        return
    cw, ch = int(S(w) * scale), int(S(h) * scale)
    if cw < 2 or ch < 2:
        return
    cx = S(x + w / 2 + dx); cy = S(y + h / 2 + dy)
    bx, by = cx - cw / 2, cy - ch / 2
    content = placeholder(card["slot"], max(2, int(S(w))), max(2, int(S(h))), t)
    # Ken Burns push inside the card
    zb = 1 + 0.06 * min(1, lt / 4)
    cz = content.resize((int(content.width * zb), int(content.height * zb)))
    ox, oy = (cz.width - content.width) // 2, (cz.height - content.height) // 2
    content = cz.crop((ox, oy, ox + content.width, oy + content.height)).resize((cw, ch))
    if card.get("grade") == "bw":
        content = content.convert("L").convert("RGB")
    m = Image.new("L", (cw, ch), 0)
    ImageDraw.Draw(m).polygon(shape_points(card.get("shape", "rect"), 0, 0, cw, ch), fill=255)
    if pmask < 1:
        bm = block_mask(cw, ch, max(4, int(S(36))), pmask * 1.18, seed=card["slot"] * 7)
        m = Image.fromarray(np.minimum(np.asarray(m), np.asarray(bm)))
    if alpha < 1:
        m = m.point(lambda v: int(v * alpha))
    layer = Image.new("RGBA", (cw, ch))
    layer.paste(content, (0, 0)); layer.putalpha(m)
    if card.get("motion_blur") and anim_out == "zoom" and lo < 0:
        layer = layer.filter(ImageFilter.GaussianBlur(3 + 10 * min(1, -lo / 0.6)))
    if angle:
        quad = y_rotate_quad(0, 0, cw, ch, angle)
        minx = min(p[0] for p in quad)
        dst = [(px - minx, py) for px, py in quad]
        ow = int(max(p[0] for p in dst)) + 1
        coeffs = perspective_coeffs(dst, [(0, 0), (cw, 0), (cw, ch), (0, ch)])
        layer = layer.transform((max(ow, 2), ch), Image.PERSPECTIVE, coeffs, Image.BILINEAR)
        bx += minx
    # drop shadow
    sh = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    sh.putalpha(layer.getchannel("A").point(lambda v: int(v * 0.6)))
    sh = sh.resize((max(1, sh.width // 4), max(1, sh.height // 4))).filter(ImageFilter.GaussianBlur(2)).resize(layer.size)
    frame.alpha_composite(sh, (int(bx + S(10)), int(by + S(12))))
    frame.alpha_composite(layer, (int(bx), int(by)))
    if card.get("outline"):
        o = Image.new("RGBA", (cw + 2, ch + 2), (0, 0, 0, 0))
        pts = shape_points(card.get("shape", "rect"), 1, 1, cw - 1, ch - 1)
        ImageDraw.Draw(o).line(pts + [pts[0]], fill=(255, 255, 255, int(200 * alpha * pmask)), width=2)
        frame.alpha_composite(o, (int(bx), int(by)))


def text_layer(frame, item, t):
    t0, t1 = item["in"], item["out"]
    if not (t0 <= t <= t1 + 0.3):
        return
    x, y = item["pos"]
    f = ImageFont.truetype(FONT_B, int(S(item.get("size", 46))))
    reveal = ease_out((t - t0) / 0.6)
    fade = 1 - min(1, max(0, t - t1) / 0.3)
    tl = Image.new("RGBA", (PW, PH), (0, 0, 0, 0))
    dr = ImageDraw.Draw(tl)
    bb = dr.textbbox((0, 0), item["text"], font=f, direction="rtl", language="fa")
    tw = bb[2] - bb[0]
    xr = S(x)  # right-aligned anchor
    dr.text((xr - tw, S(y)), item["text"], font=f, fill=(255, 255, 255, int(255 * fade)), direction="rtl", language="fa")
    # wipe from right to left (typewriter-like reveal for RTL)
    m = Image.new("L", (PW, PH), 0)
    ImageDraw.Draw(m).rectangle([xr - tw * reveal - 2, 0, xr + 4, PH], fill=255)
    a = np.minimum(np.asarray(tl.getchannel("A")), np.asarray(m))
    tl.putalpha(Image.fromarray(a))
    frame.alpha_composite(tl)


def render():
    tmpd = os.path.join("/tmp/claude-0/s/304810670342/scratchpad", "preview_frames")
    os.makedirs(tmpd, exist_ok=True)
    N = int(TOTAL * FPS)
    for i in range(N):
        t = i / FPS
        ox = 40 + 38 * math.sin(2 * math.pi * t / 20); oy = 23 + 21 * math.cos(2 * math.pi * t / 20)
        frame = bg_big.crop((int(ox), int(oy), int(ox) + PW, int(oy) + PH)).convert("RGBA")
        for r in RINGS:
            if r["in"] <= t <= r["out"]:
                im = ring[int(t * FPS) % 120].copy()
                a = min(1, (t - r["in"]) / 0.4, (r["out"] - t) / 0.3)
                im.putalpha(im.getchannel("A").point(lambda v: int(v * a * r.get("scale", 1) ** 0)))
                sz = int(im.width * r.get("scale", 1))
                im = im.resize((sz, sz))
                frame.alpha_composite(im, (int(S(r["center"][0]) - sz / 2), int(S(r["center"][1]) - sz / 2)))
        for sc in SCENES:
            for h in sc.get("hatches", []):
                if h["in"] <= t <= h["out"]:
                    im = hatch_img.resize((int(S(h["w"])), int(S(46))))
                    frame.alpha_composite(im, (int(S(h["pos"][0])), int(S(h["pos"][1]))))
            for c in sc["cards"]:
                card_layer(frame, c, t)
        for tx in TEXTS:
            text_layer(frame, tx, t)
        for lt in LOWER_THIRDS:
            if lt["in"] <= t <= lt["out"]:
                k = min(59, int((t - lt["in"]) * FPS))
                im = lt_rtl[k]
                fade = min(1, (lt["out"] - t) / 0.25)
                if fade < 1:
                    im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * fade)))
                dxp, dyp = S(lt["pos"][0] - 1520), S(lt["pos"][1] - 860)
                frame.alpha_composite(im, (int(dxp), int(dyp)))
                if k > 20:
                    text_layer(frame, {"in": lt["in"] + 0.7, "out": lt["out"] - 0.25, "pos": (lt["pos"][0] - 20, lt["pos"][1] + 6),
                                       "text": lt["text"], "size": 34}, t)
        # end slot (logo / title reveal)
        if t >= END_SLOT["in"]:
            p = ease_out((t - END_SLOT["in"] - 0.6) / 1.2)
            f = ImageFont.truetype(FONT_B, int(S(110)))
            tl = Image.new("RGBA", (PW, PH), (0, 0, 0, 0))
            dr = ImageDraw.Draw(tl)
            bb = dr.textbbox((0, 0), END_SLOT["text"], font=f, direction="rtl", language="fa")
            dr.text(((PW - bb[2]) / 2, (PH - bb[3]) / 2), END_SLOT["text"], font=f, fill=(255, 255, 255), direction="rtl", language="fa")
            bm = block_mask(PW, PH, int(S(30)), p * 1.18, seed=99)
            tl.putalpha(Image.fromarray(np.minimum(np.asarray(tl.getchannel("A")), np.asarray(bm))))
            frame.alpha_composite(tl)
        frame.alpha_composite(particles[i % 300])
        for tr in TRANSITIONS:
            k = int(round((t - tr["at"]) * FPS))
            if tr["type"] == "stripes" and 0 <= k < 24:
                frame.alpha_composite(stripes[k])
            elif tr["type"] == "glitch" and 0 <= k < 12:
                frame.alpha_composite(glitch[k])
            elif tr["type"] == "dip" and 0 <= k < tr["frames"]:
                v = math.sin(math.pi * k / tr["frames"])
                frame.alpha_composite(Image.new("RGBA", (PW, PH), (0, 0, 0, int(230 * v))))
            elif tr["type"] == "fadeout" and k >= 0:
                v = min(1, k / tr["frames"]) if k < tr["frames"] + tr.get("hold", 0) else max(0, 1 - (k - tr["frames"] - tr.get("hold", 0)) / tr["frames"])
                frame.alpha_composite(Image.new("RGBA", (PW, PH), (0, 0, 0, int(255 * v))))
        frame.convert("RGB").save(os.path.join(tmpd, f"f_{i:05d}.png"), compress_level=1)
        if i % 150 == 0:
            print("frame", i, "/", N, flush=True)
    out = os.path.join(ROOT, "template_preview_720p.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", "30", "-i", os.path.join(tmpd, "f_%05d.png"),
                    "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], check=True)
    print("wrote", out)


if __name__ == "__main__":
    render()
