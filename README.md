# FloodRoute AI — drone flood map + safe rescue route

**By Ahmad Faraz Khan, Senior Full-Stack AI Engineer (Islamabad, Pakistan).**

When a river floods, a rescue truck following an ordinary dry map can drive
straight into deep water. FloodRoute AI turns a drone survey into three
decisions rescue teams actually need: **where the water is and how deep,
which village to rescue first, and which route the truck can safely drive**
(with boats covering the last stretch when the village itself is under
deep water).

![Flood map + safe route](outputs/flood_map.png)
![Village rescue priority](outputs/village_risk.png)

Demo videos: [`media/presentation.mp4`](media/presentation.mp4) (26 s) and
[`media/workflow.mp4`](media/workflow.mp4) (21 s) — real run, sped up,
rendered from the actual code and output on the build computer.

## Measured results (seeded synthetic survey, stated honestly)

| Metric | Value |
|---|---|
| Water detection precision / recall / F1 / IoU | 0.981 / 0.850 / **0.911** / 0.837 |
| Depth estimation MAE | 0.074 m |
| Flooded area found | 0.772 km² |
| Flooded road | 1.2 km (41 tiles impassable for a truck) |
| Top priority village | Riverside — 812 people exposed, 1.96 m mean depth |
| Safe truck route | 1,125 m, deepest water **0.571 m**, + 275 m boat last stretch |
| Naive dry-map route (same start/goal) | deepest water **2.183 m**, 400 m flooded |
| Tests | **30/30 pass** |
| Runtime | ~57 ms, pure Python, zero dependencies, offline |

The safe route is the point: the naive route looks shorter on a dry map
and puts the truck in 2.18 m of water. FloodRoute keeps the truck at or
below its 0.6 m limit, stages at the closest reachable dry tile, and hands
the final 275 m to boats.

## How it works

```mermaid
flowchart LR
    A[Drone survey tiles<br/>green / NIR / SWIR bands] --> B[NDWI + MNDWI fusion<br/>water probability]
    B --> C[Depth estimate +<br/>uncertainty]
    C --> D[Village risk ranking<br/>people x depth]
    C --> E[A* routing with<br/>depth cost + vehicle limit]
    E --> F[Safe route or<br/>staging point + boat]
    D --> G[Rescue priority list]
```

- **Detection** — NDWI (McFeeters 1996) and MNDWI (Xu 2006) fused into a
  water probability. Wet-soil/shadow tiles are simulated as the classic
  false alarm, which is why precision is 0.981 and not a fake 1.000.
- **Uncertainty** — disagreement between the two indices plus borderline
  probability. Uncertain villages are flagged for a drone recheck instead
  of being silently ranked as safe.
- **Routing** — A* where cost mixes distance, depth² penalty, uncertainty
  margin and a road bonus; tiles deeper than the vehicle limit
  (foot 0.4 m / car 0.3 m / truck 0.6 m / boat unlimited) are impassable.
- **Staging** — if the village is unreachable by truck, the route ends at
  the closest reachable tile and reports the boat distance honestly.

## Run it

Windows PowerShell:

```powershell
git clone https://github.com/AhmadFarazKha/floodroute-ai.git
cd floodroute-ai
python -m floodroute demo
python -m floodroute route --vehicle boat
python -m unittest discover -s tests -v
```

Linux / macOS:

```bash
git clone https://github.com/AhmadFarazKha/floodroute-ai.git
cd floodroute-ai
python3 -m floodroute demo
python3 scripts/run_demo.py        # writes outputs/ maps + results.json
python3 -m unittest discover -s tests -v
```

Open `index.html` for the 4-language dashboard (English | Urdu | Arabic |
Chinese, RTL where needed, choice persisted).

## Honest limitations

- The survey is **seeded synthetic data**: simulated spectral bands over a
  generated valley, labelled everywhere. The detector never reads the
  hidden ground truth, but real drone imagery will be messier.
- Depth is estimated from probability + elevation headroom, not measured
  bathymetry. Treat it as planning-grade, not survey-grade.
- No live weather, river-gauge or road-closure feeds yet; the planner
  works from one survey snapshot.
- Population exposure uses village tile shares, not household records.

## Roadmap

- Real GeoTIFF / drone orthomosaic input with band calibration
- River-gauge + rainfall nowcast to forecast the next 6 hours of spread
- Multi-vehicle fleet routing (trucks + boats) with capacity limits
- ONNX segmentation model option beside the index baseline, benchmarked
  against it on the same metrics

## Credits & licence

NDWI: McFeeters (1996). MNDWI: Xu (2006). Original code by Ahmad Faraz
Khan, MIT licence (see `LICENSE`). No third-party code or data.

**Open to AI Engineer / Computer Vision roles — Islamabad, Rawalpindi,
Pakistan and remote worldwide.**
