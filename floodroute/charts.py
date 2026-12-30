"""PIL charts/maps from the real run (no matplotlib dependency)."""
from PIL import Image, ImageDraw, ImageFont

from .scene import WIDTH, HEIGHT

BG = (13, 27, 42)
INK = (240, 246, 252)
ACCENT = (64, 196, 255)
GREEN = (74, 222, 128)
AMBER = (251, 191, 36)
RED = (248, 113, 113)


def _font(size):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _depth_color(d):
    if d <= 0.05:
        return (34, 84, 52)
    if d < 0.3:
        return (56, 150, 210)
    if d < 0.6:
        return (30, 110, 200)
    if d < 1.2:
        return (18, 70, 170)
    return (10, 40, 130)


def flood_map(rows, villages, path, out, title="FloodRoute AI - drone flood map + safe rescue route"):
    scale, top = 16, 92
    img = Image.new("RGB", (WIDTH * scale, HEIGHT * scale + top + 46), BG)
    dr = ImageDraw.Draw(img)
    dr.text((18, 14), title, font=_font(25), fill=INK)
    dr.text((18, 50), "Synthetic seeded survey - blue = estimated water depth, "
                      "green line = safe truck route", font=_font(16), fill=ACCENT)
    grid = {(r["x"], r["y"]): r for r in rows}
    for (x, y), r in grid.items():
        c = _depth_color(r["est_depth"])
        if r["road"] and r["est_depth"] <= 0.05:
            c = (120, 120, 120)
        dr.rectangle([x * scale, top + y * scale, (x + 1) * scale - 1,
                      top + (y + 1) * scale - 1], fill=c)
    pts = [(x * scale + scale // 2, top + y * scale + scale // 2) for x, y in path]
    if len(pts) > 1:
        dr.line(pts, fill=GREEN, width=5)
    for name, info in villages.items():
        cx, cy = info["centre"]
        px, py = cx * scale, top + cy * scale
        dr.ellipse([px - 7, py - 7, px + 7, py + 7], fill=AMBER, outline=INK)
        dr.text((px + 10 if cx < 50 else px - 118, py - 8), name, font=_font(15), fill=INK)
    dr.text((18, HEIGHT * scale + top + 12),
            "Depth legend: pale <0.3 m | mid 0.3-0.6 m | dark >0.6 m (truck limit)",
            font=_font(15), fill=INK)
    img.save(out)
    return out


def risk_chart(risks, out):
    w, h = 1024, 560
    img = Image.new("RGB", (w, h), BG)
    dr = ImageDraw.Draw(img)
    dr.text((24, 18), "Village rescue priority (people exposed x depth)",
            font=_font(26), fill=INK)
    dr.text((24, 56), "Synthetic seeded survey - ranked by FloodRoute risk score",
            font=_font(16), fill=ACCENT)
    top = max((v["risk_score"] for v in risks), default=1) or 1
    y = 110
    for v in risks:
        label = f"#{v['priority']} {v['village']}  ({v['people_exposed']} people, {v['mean_depth_m']} m)"
        dr.text((24, y), label, font=_font(19), fill=INK)
        bw = int(880 * v["risk_score"] / top)
        dr.rounded_rectangle([24, y + 30, 24 + bw, y + 58], 8,
                             fill=RED if v["priority"] == 1 else AMBER
                             if v["people_exposed"] else GREEN)
        dr.text((32 + bw, y + 32), str(v["risk_score"]), font=_font(18), fill=INK)
        y += 86
    img.save(out)
    return out
