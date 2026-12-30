"""End-to-end pipeline: scene -> detect -> risk -> safe route."""
import time

from .scene import make_scene
from .detect import detect
from .risk import village_risk, road_report
from .route import straight_line, route_stats
from .staging import plan_rescue


def run(seed=42, river_level=3.4, vehicle="truck"):
    t0 = time.perf_counter()
    scene = make_scene(seed=seed, river_level=river_level)
    rows, metrics = detect(scene)
    risks = village_risk(rows, scene.villages)
    roads = road_report(rows)
    target = risks[0]
    goal = tuple(target["centre"])
    plan = plan_rescue(rows, scene.depot, goal, vehicle)
    safe = plan['path']
    naive = straight_line(scene.depot, goal)
    result = {
        "seed": seed, "river_level_m": river_level, "vehicle": vehicle,
        "synthetic": True,
        "metrics": metrics, "roads": roads, "villages": risks,
        "depot": scene.depot, "target_village": target["village"],
        "safe_route": plan["stats"], "route_mode": plan["mode"],
        "staging": plan["staging"], "boat_metres": plan["boat_metres"],
        "naive_route": route_stats(rows, naive),
        "safe_path": safe, "naive_path": naive,
        "runtime_ms": round((time.perf_counter() - t0) * 1000, 1),
    }
    return scene, rows, result
