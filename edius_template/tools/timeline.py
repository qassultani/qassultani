"""Single source of truth for the template timeline (1920x1080, 30p, seconds).

Used by compose_preview.py (guide video) and make_docs.py (timeline tables / EDL / CSV).
box = (x, y, w, h) in pixels from the top-left of a 1920x1080 frame.
"""

def C(slot, box, t_in, t_out, shape="rect", anim="pixel", anim_out="pixel", **kw):
    d = dict(slot=slot, box=box, shape=shape, anim=anim, anim_out=anim_out)
    d["in"], d["out"] = t_in, t_out
    d.update(kw)
    return d


SCENES = [
    dict(name="S1 Intro: one masked card + three text lines", start=0.0, end=3.6, cards=[
        C(1, (60, 330, 380, 300), 0.8, 3.45, "cutcorner", "slide", "pixel", from_dx=-260, outline=True, drift=(4, 0)),
    ]),
    dict(name="S2 Small cards build up + lower third", start=3.6, end=10.0, cards=[
        C(2, (120, 600, 260, 160), 4.2, 9.7, grade="bw"),
        C(3, (560, 520, 300, 220), 5.0, 9.7, grade="bw"),
        C(4, (980, 140, 420, 280), 7.0, 9.7, "rect", "tilt", from_angle=-65),
        C(5, (420, 110, 330, 210), 7.4, 9.7),
    ]),
    dict(name="S3 Collage: tall card + 3D tilt cards", start=10.0, end=12.7, cards=[
        C(6, (560, 220, 300, 560), 10.0, 12.4, "rect", "tilt", from_angle=60),
        C(7, (900, 220, 170, 250), 10.25, 12.4),
        C(8, (1110, 300, 300, 500), 10.5, 12.4, "rect", "tilt", from_angle=-55),
    ]),
    dict(name="S4a Shaped cards row + lower third", start=13.0, end=15.4, cards=[
        C(9, (300, 280, 260, 340), 13.0, 15.2, "cutcorner", outline=True),
        C(10, (600, 320, 250, 330), 13.3, 15.2),
        C(11, (880, 250, 300, 400), 13.6, 15.2, "parallelogram"),
    ]),
    dict(name="S4b Wide hero card with 3D swing", start=15.4, end=17.8, cards=[
        C(12, (520, 240, 720, 360), 15.4, 17.5, "rect", "tilt", from_angle=55, drift=(-10, 0)),
        C(13, (240, 260, 220, 130), 15.7, 17.5),
        C(14, (420, 740, 220, 130), 15.9, 17.5),
        C(15, (1020, 760, 220, 130), 16.1, 17.5),
    ]),
    dict(name="S5 Pentagon mask + HUD ring, zoom-through exit", start=18.0, end=21.0, cards=[
        C(16, (710, 310, 500, 500), 18.0, 20.4, "pentagon", "scale", "zoom", outline=True, motion_blur=True),
        C(17, (90, 230, 260, 150), 18.2, 20.4),
        C(18, (380, 820, 260, 150), 18.4, 20.4),
        C(19, (1500, 760, 260, 150), 18.6, 20.4),
    ]),
    dict(name="S6 Pixel-build cards + title", start=21.0, end=24.0, cards=[
        C(20, (860, 640, 440, 240), 21.2, 23.8),
        C(21, (1480, 560, 300, 250), 21.6, 23.8),
    ]),
    dict(name="S7a Grid collage", start=24.0, end=27.2, hatches=[dict(pos=(1250, 190), w=420, **{"in": 24.3, "out": 31.0})], cards=[
        C(22, (80, 60, 240, 170), 24.0, 27.0),
        C(23, (360, 60, 240, 170), 24.2, 27.0),
        C(24, (120, 280, 460, 330), 24.4, 27.0),
        C(25, (1000, 230, 430, 300), 24.6, 27.0, "rect", "slide", from_dx=220),
    ]),
    dict(name="S7b Collage 2 + lower third", start=27.2, end=31.4, cards=[
        C(26, (1150, 250, 430, 320), 27.2, 31.0, drift=(-6, 0)),
        C(27, (820, 500, 290, 180), 27.5, 31.0),
        C(28, (1580, 260, 240, 160), 28.6, 31.0),
        C(29, (1060, 560, 160, 330), 29.4, 31.0, "rect", "slide", from_dx=-200),
    ]),
    dict(name="S8 Three vertical cards swing in + ring", start=32.0, end=35.0, cards=[
        C(30, (150, 250, 260, 440), 32.0, 34.7, "rect", "tilt", from_angle=70),
        C(31, (460, 250, 230, 440), 32.25, 34.7, "rect", "tilt", from_angle=70),
        C(32, (740, 250, 260, 440), 32.5, 34.7, "rect", "tilt", from_angle=70),
    ]),
    dict(name="S9 Hero card + three small cards", start=35.2, end=38.6, cards=[
        C(33, (560, 130, 800, 420), 35.2, 38.2, "rect", "scale", "fade"),
        C(34, (420, 640, 300, 190), 35.6, 38.2, anim_out="fade"),
        C(35, (780, 650, 300, 190), 35.8, 38.2, anim_out="fade"),
        C(36, (1140, 640, 300, 190), 36.0, 38.2, anim_out="fade"),
    ]),
]

TEXTS = [
    {"text": "متن اول شما اینجا", "pos": (1800, 330), "in": 1.0, "out": 3.3, "size": 54},
    {"text": "خط دوم متن", "pos": (1800, 410), "in": 1.4, "out": 3.3, "size": 46},
    {"text": "خط سوم متن", "pos": (1800, 480), "in": 1.8, "out": 3.3, "size": 46},
    {"text": "عنوان صحنه ششم", "pos": (1400, 300), "in": 21.4, "out": 23.7, "size": 44},
    {"text": "زیرنویس کوتاه", "pos": (1400, 360), "in": 21.7, "out": 23.7, "size": 36},
]

LOWER_THIRDS = [
    {"text": "زیرنویس شماره یک", "pos": (1600, 180), "in": 4.8, "out": 9.6},
    {"text": "زیرنویس شماره دو", "pos": (1300, 840), "in": 13.6, "out": 15.2},
    {"text": "زیرنویس شماره سه", "pos": (1750, 880), "in": 25.0, "out": 26.9},
    {"text": "زیرنویس شماره چهار", "pos": (1750, 880), "in": 27.8, "out": 30.9},
    {"text": "زیرنویس شماره پنج", "pos": (1150, 900), "in": 32.6, "out": 34.6},
]

RINGS = [
    {"center": (960, 560), "in": 18.0, "out": 20.6, "scale": 0.9},
    {"center": (1900, 520), "in": 31.6, "out": 35.0, "scale": 1.1},
]

TRANSITIONS = [
    {"type": "stripes", "at": 3.25, "name": "Diagonal stripes wipe", "asset": "transitions/stripes_wipe_24f"},
    {"type": "glitch", "at": 9.75, "name": "Glitch hit", "asset": "transitions/glitch_12f"},
    {"type": "dip", "at": 12.5, "frames": 15, "name": "Dip to dark (veil)"},
    {"type": "dip", "at": 17.6, "frames": 15, "name": "Dip to dark (veil)"},
    {"type": "glitch", "at": 20.85, "name": "Zoom-through + glitch", "asset": "transitions/glitch_12f"},
    {"type": "glitch", "at": 23.85, "name": "Glitch hit", "asset": "transitions/glitch_12f"},
    {"type": "dip", "at": 31.2, "frames": 24, "name": "Dark flash"},
    {"type": "dip", "at": 34.8, "frames": 15, "name": "Dip to dark (veil)"},
    {"type": "fadeout", "at": 38.2, "frames": 12, "hold": 6, "name": "Fade through black to end slot"},
]

END_SLOT = {"in": 39.0, "text": "لوگوی شما", "name": "End slot: logo / title pixel reveal"}
TOTAL = 44.0
