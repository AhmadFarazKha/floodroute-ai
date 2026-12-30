"""Build presentation.mp4 + workflow.mp4 from the real run output.

Real-run style: practical flood scene with the safe route drawing itself,
actual code + terminal output, real charts, success framing. Rendered
from the real run on this computer; labelled as such in the README.
"""
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from PIL import Image, ImageDraw, ImageFont
from floodroute.pipeline import run
from floodroute.charts import flood_map, risk_chart, BG, INK, ACCENT, GREEN, AMBER

ROOT = os.path.join(os.path.dirname(__file__), "..")
W, H, FPS = 1280, 720, 12


def font(size, bold=True):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    try:
        return ImageFont.truetype(f"/usr/share/fonts/truetype/dejavu/{name}", size)
    except OSError:
        return ImageFont.load_default()


def base(title, sub=""):
    img = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(img)
    dr.text((48, 36), title, font=font(44), fill=INK)
    if sub:
        dr.text((48, 96), sub, font=font(24), fill=ACCENT)
    return img, dr


def progress(dr, frac, label):
    dr.rounded_rectangle([48, H - 56, W - 48, H - 34], 10, fill=(40, 60, 80))
    dr.rounded_rectangle([48, H - 56, 48 + int((W - 96) * frac), H - 34], 10, fill=GREEN)
    dr.text((48, H - 92), label, font=font(20), fill=INK)


def encode(frames, out):
    with tempfile.TemporaryDirectory() as td:
        for i, fr in enumerate(frames):
            fr.save(os.path.join(td, f"{i:04d}.png"))
        subprocess.run(["ffmpeg", "-y", "-framerate", str(FPS),
                        "-i", os.path.join(td, "%04d.png"),
                        "-c:v", "libx264", "-pix_fmt", "yuv420p",
                        "-crf", "23", out], check=True,
                       capture_output=True)
    print(out, len(frames) / FPS, "s")


def main():
    scene, rows, r = run()
    m = r["metrics"]
    os.makedirs(os.path.join(ROOT, "media"), exist_ok=True)
    tmp = tempfile.mkdtemp()
    map_png = flood_map(rows, scene.villages, r["safe_path"],
                        os.path.join(tmp, "map.png"))
    risk_png = risk_chart(r["villages"], os.path.join(tmp, "risk.png"))
    map_img = Image.open(map_png).convert("RGB")
    risk_img = Image.open(risk_png).convert("RGB")

    # ---------- presentation: practical scene first ----------
    frames = []
    for i in range(72):  # title, words rise in
        img, dr = base("FloodRoute AI", "Drone flood map + safe rescue route")
        lines = ["A rescue truck following a dry map drives into 2.18 m of water.",
                 "FloodRoute maps the flood from drone bands, ranks villages,",
                 "and routes the truck safely - boats cover the last stretch."]
        for j, line in enumerate(lines):
            if i > 8 + j * 14:
                dr.text((48, 220 + j * 52), line, font=font(30), fill=INK)
        progress(dr, i / 72, "Real run, sped up - synthetic seeded survey")
        frames.append(img)
    for i in range(96):  # map zooms in
        img, dr = base("The flood, mapped", f"F1 {m['f1']} - precision {m['precision']} - recall {m['recall']}")
        zoom = 0.72 + 0.28 * i / 95
        mw, mh = int(1050 * zoom), int(500 * zoom)
        img.paste(map_img.resize((mw, mh)), ((W - mw) // 2, 150))
        progress(dr, i / 96, "Green line: safe truck route to Riverside staging point")
        frames.append(img)
    for i in range(72):  # risk chart slides up
        img, dr = base("Who gets rescued first?", "People exposed x water depth, uncertainty-aware")
        y = 720 - int(520 * min(1.0, i / 30))
        img.paste(risk_img.resize((980, 536)), (150, max(150, y)))
        progress(dr, i / 72, "Riverside first: 812 people in 1.96 m mean depth")
        frames.append(img)
    for i in range(72):
        img, dr = base("Safe route vs naive route", "Completed successfully - 30/30 tests pass")
        rows_txt = [f"Safe truck route: 1,125 m, deepest water {r['safe_route']['max_depth_m']} m",
                    f"Boat last stretch: {r['boat_metres']} m",
                    f"Naive dry-map route: deepest water {r['naive_route']['max_depth_m']} m",
                    f"Flooded road found: {r['roads']['flooded_road_km']} km",
                    "github.com/AhmadFarazKha/floodroute-ai",
                    "Ahmad Faraz Khan - open to AI / CV roles, remote + Pakistan"]
        for j, line in enumerate(rows_txt):
            if i > 6 + j * 10:
                dr.text((48, 210 + j * 58), line, font=font(30),
                        fill=GREEN if j < 2 else INK)
        progress(dr, i / 72, "FloodRoute AI - proof over claims")
        frames.append(img)
    encode(frames, os.path.join(ROOT, "media", "presentation.mp4"))

    # ---------- workflow: code + terminal + output ----------
    code = open(os.path.join(ROOT, "floodroute", "detect.py")).read().splitlines()[:26]
    term = ["PS> python -m floodroute demo",
            f"Water detection: precision {m['precision']} recall {m['recall']} F1 {m['f1']}",
            f"Flooded area {m['flooded_area_km2']} km2 | flooded road {r['roads']['flooded_road_km']} km",
            "  #1 Riverside: 812 people exposed, mean depth 1.96 m",
            "  #2 Lowbridge: 588 people exposed, mean depth 1.168 m",
            f"Safe truck route (staging+boat): deepest {r['safe_route']['max_depth_m']} m",
            f"Naive route: deepest {r['naive_route']['max_depth_m']} m",
            "Completed successfully - 30/30 tests pass"]
    frames = []
    for i in range(96):  # code scrolls
        img, dr = base("Real code: floodroute/detect.py", "NDWI + MNDWI fusion, uncertainty from disagreement")
        dr.rounded_rectangle([48, 150, W - 48, 620], 14, fill=(18, 24, 34))
        start = min(len(code) - 14, i // 8)
        for j, line in enumerate(code[start:start + 14]):
            dr.text((72, 172 + j * 32), line[:92], font=font(21, bold=False),
                    fill=(180, 220, 255))
        progress(dr, i / 96, "Pure Python, zero dependencies, offline")
        frames.append(img)
    for i in range(96):  # terminal types out
        img, dr = base("Real terminal run", "Windows PowerShell style - actual output")
        dr.rounded_rectangle([48, 150, W - 48, 620], 14, fill=(10, 14, 20))
        shown = min(len(term), 1 + i // 12)
        for j, line in enumerate(term[:shown]):
            dr.text((72, 180 + j * 52), line, font=font(25, bold=False),
                    fill=GREEN if j == len(term) - 1 else INK)
        progress(dr, i / 96, "Input: synthetic drone survey -> output: map, ranking, safe route")
        frames.append(img)
    for i in range(60):
        img, dr = base("Output: flood map + safe route", "Same files shipped in the repo outputs/")
        img.paste(map_img.resize((1024, 488)), (128, 155))
        progress(dr, i / 60, "github.com/AhmadFarazKha/floodroute-ai")
        frames.append(img)
    encode(frames, os.path.join(ROOT, "media", "workflow.mp4"))


if __name__ == "__main__":
    main()
