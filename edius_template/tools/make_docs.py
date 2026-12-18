"""Write timeline_layers.csv and the scene tables (docs/_scene_tables.md) from timeline.py."""
import csv, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from timeline import SCENES, TEXTS, LOWER_THIRDS, RINGS, TRANSITIONS, END_SLOT

ROOT = os.path.join(os.path.dirname(__file__), "..")
FPS = 30

SHAPE_FA = {"rect": "مستطیل ساده", "cutcorner": "مستطیل گوشه‌بریده", "parallelogram": "متوازی‌الاضلاع",
            "pentagon": "پنج‌ضلعی", "diamond": "لوزی", "hexagon": "شش‌ضلعی"}
IN_FA = {"pixel": "پیکسلی (Track Matte: pixel_build_in)", "slide": "اسلاید + Opacity", "tilt": "چرخش سه‌بعدی Y",
         "scale": "بزرگ‌شدن ۶۰→۱۰۰٪ + Opacity"}
OUT_FA = {"pixel": "پیکسلی (pixel_build_out)", "zoom": "زوم به داخل ماسک + Blur", "fade": "فید"}


def tc(t):
    f = int(round(t * FPS))
    return f"00:00:{f // FPS:02d}:{f % FPS:02d}"


def center(box):
    x, y, w, h = box
    return round(x + w / 2 - 960), round(y + h / 2 - 540)


rows = []
for sc in SCENES:
    for c in sc["cards"]:
        cx, cy = center(c["box"])
        x, y, w, h = c["box"]
        rows.append({
            "scene": sc["name"].split(" ")[0], "layer": f"Card {c['slot']:02d}", "media_slot": f"{c['slot']:02d}",
            "in_tc": tc(c["in"]), "out_tc": tc(c["out"] + 0.4),
            "x_px": x, "y_px": y, "w_px": w, "h_px": h,
            "center_offset_x_px": cx, "center_offset_y_px": cy,
            "size_pct_of_width": round(w / 1920 * 100, 1),
            "mask": c["shape"], "anim_in": c["anim"] + (f" ({c.get('from_angle')} deg)" if c["anim"] == "tilt" else "")
                     + (f" (dx {c.get('from_dx')} px)" if c["anim"] == "slide" else ""),
            "anim_out": c["anim_out"], "grade": c.get("grade", "normal"),
            "extra": ", ".join(k for k in ("outline", "motion_blur") if c.get(k)),
        })
for i, tx in enumerate(TEXTS, 1):
    rows.append({"scene": "-", "layer": f"Text {i}", "media_slot": "title", "in_tc": tc(tx["in"]), "out_tc": tc(tx["out"] + 0.3),
                 "x_px": f"right edge {tx['pos'][0]}", "y_px": tx["pos"][1], "w_px": "", "h_px": f"font {tx['size']} px",
                 "anim_in": "wipe right-to-left 18f", "anim_out": "fade 9f", "extra": tx["text"]})
for i, lt in enumerate(LOWER_THIRDS, 1):
    rows.append({"scene": "-", "layer": f"Lower third {i}", "media_slot": "lower_thirds/bar_reveal_rtl_60f",
                 "in_tc": tc(lt["in"]), "out_tc": tc(lt["out"]),
                 "x_px": f"bar right edge {lt['pos'][0]}", "y_px": lt["pos"][1],
                 "anim_in": "PNG sequence (60f, last frame hold)", "anim_out": "fade 8f", "extra": lt["text"]})
for i, r in enumerate(RINGS, 1):
    rows.append({"scene": "-", "layer": f"HUD ring {i}", "media_slot": "overlays/hud_ring_4s_loop",
                 "in_tc": tc(r["in"]), "out_tc": tc(r["out"]), "x_px": f"center {r['center'][0]}", "y_px": f"center {r['center'][1]}",
                 "size_pct_of_width": f"{int(r['scale'] * 100)}% of 900 px", "anim_in": "fade 12f", "anim_out": "fade 9f"})
for tr in TRANSITIONS:
    rows.append({"scene": "-", "layer": f"Transition: {tr['name']}", "media_slot": tr.get("asset", "black color clip"),
                 "in_tc": tc(tr["at"]), "out_tc": tc(tr["at"] + (24 if tr["type"] == "stripes" else tr.get("frames", 12)) / FPS),
                 "anim_in": tr["type"]})
rows.append({"scene": "S10", "layer": "End slot", "media_slot": "logo / title", "in_tc": tc(END_SLOT["in"]), "out_tc": tc(44.0),
             "anim_in": "pixel_build_in on logo", "extra": END_SLOT["text"]})

fields = ["scene", "layer", "media_slot", "in_tc", "out_tc", "x_px", "y_px", "w_px", "h_px", "center_offset_x_px",
          "center_offset_y_px", "size_pct_of_width", "mask", "anim_in", "anim_out", "grade", "extra"]
with open(os.path.join(ROOT, "timeline_layers.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader()
    for r in rows:
        w.writerow({k: r.get(k, "") for k in fields})

# markdown scene tables
md = []
for sc in SCENES:
    md.append(f"#### {sc['name']}  —  `{tc(sc['start'])}` تا `{tc(sc['end'])}`\n")
    md.append("| اسلات | ورود | خروج | جعبه (x, y, w, h) | جابه‌جایی از مرکز | ماسک | انیمیشن ورود | انیمیشن خروج | نکته |")
    md.append("|---|---|---|---|---|---|---|---|---|")
    for c in sc["cards"]:
        cx, cy = center(c["box"])
        note = []
        if c.get("grade") == "bw": note.append("سیاه‌وسفید")
        if c.get("outline"): note.append("خط دور سفید")
        if c.get("drift"): note.append(f"حرکت آرام {c['drift'][0]}px/s")
        md.append(f"| {c['slot']:02d} | `{tc(c['in'])}` | `{tc(c['out'])}` | {c['box']} | ({cx}, {cy}) | {SHAPE_FA[c['shape']]} | "
                  f"{IN_FA[c['anim']]}{' ' + str(c.get('from_angle')) + '°' if c['anim'] == 'tilt' else ''} | {OUT_FA[c['anim_out']]} | {'، '.join(note)} |")
    md.append("")
os.makedirs(os.path.join(ROOT, "docs"), exist_ok=True)
with open(os.path.join(ROOT, "docs", "_scene_tables.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(md))
print(len(rows), "rows")

# assemble README_FA.md = docs/_guide_head.md + scene tables + transitions table
head = open(os.path.join(ROOT, "docs", "_guide_head.md"), encoding="utf-8").read()
tr = ["\n## ۵) ترنزیشن‌ها\n", "| زمان | نوع | فایل |", "|---|---|---|"]
for t in TRANSITIONS:
    tr.append(f"| `{tc(t['at'])}` | {t['name']} | `{t.get('asset', 'Color Clip سیاه')}` |")
tail = ("\n\n## ۶) تغییر کیت\nبرای تغییر رنگ پس‌زمینه، سرعت، زمان‌ها یا اندازه‌ها: `tools/timeline.py` و `tools/make_assets.py` را ویرایش کنید و اجرا کنید:\n\n"
        "```\npython3 tools/make_assets.py\npython3 tools/compose_preview.py\npython3 tools/make_docs.py\n```\n"
        "(به Python 3، numpy، Pillow و ffmpeg نیاز دارد.)\n")
with open(os.path.join(ROOT, "README_FA.md"), "w", encoding="utf-8") as f:
    f.write(head + "\n".join(md) + "\n".join(tr) + tail)
