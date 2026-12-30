"""Run the demo and write outputs/results.json + maps/charts."""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from floodroute.pipeline import run
from floodroute.charts import flood_map, risk_chart

ROOT = os.path.join(os.path.dirname(__file__), "..")


def main():
    scene, rows, r = run()
    os.makedirs(os.path.join(ROOT, "outputs"), exist_ok=True)
    flood_map(rows, scene.villages, r["safe_path"],
              os.path.join(ROOT, "outputs", "flood_map.png"))
    risk_chart(r["villages"], os.path.join(ROOT, "outputs", "village_risk.png"))
    slim = {k: v for k, v in r.items() if k not in ("safe_path", "naive_path")}
    with open(os.path.join(ROOT, "outputs", "results.json"), "w") as f:
        json.dump(slim, f, indent=2)
    print(json.dumps(slim, indent=2))


if __name__ == "__main__":
    main()
