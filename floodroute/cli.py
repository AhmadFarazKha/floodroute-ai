"""CLI: python -m floodroute demo | route --vehicle boat"""
import argparse
import json

from .pipeline import run


def main(argv=None):
    ap = argparse.ArgumentParser(prog="floodroute")
    ap.add_argument("command", choices=["demo", "route"], nargs="?", default="demo")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--river-level", type=float, default=3.4)
    ap.add_argument("--vehicle", default="truck",
                    choices=["foot", "car", "truck", "boat"])
    args = ap.parse_args(argv)
    _, _, r = run(args.seed, args.river_level, args.vehicle)
    m = r["metrics"]
    print("FloodRoute AI - drone flood map + safe rescue route (synthetic survey)")
    print(f"Water detection: precision {m['precision']} recall {m['recall']} "
          f"F1 {m['f1']} IoU {m['iou']} depth MAE {m['depth_mae_m']} m")
    print(f"Flooded area {m['flooded_area_km2']} km2 | flooded road "
          f"{r['roads']['flooded_road_km']} km | impassable-for-truck tiles "
          f"{r['roads']['impassable_truck_tiles']}")
    for v in r["villages"]:
        flag = " RECHECK" if v["needs_recheck"] else ""
        print(f"  #{v['priority']} {v['village']}: {v['people_exposed']} people "
              f"exposed, mean depth {v['mean_depth_m']} m, risk {v['risk_score']}{flag}")
    s, n = r["safe_route"], r["naive_route"]
    print(f"Safe {args.vehicle} route to {r['target_village']} "
          f"({r['route_mode']}): {s['distance_m']} m, max depth "
          f"{s['max_depth_m']} m, flooded {s['flooded_metres']} m, "
          f"boat last stretch {r['boat_metres']} m")
    print(f"Naive dry-map route: {n['distance_m']} m, max depth "
          f"{n['max_depth_m']} m, flooded {n['flooded_metres']} m")
    print(f"Completed successfully in {r['runtime_ms']} ms")
    if args.command == "route":
        print(json.dumps({"safe": s, "naive": n}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
