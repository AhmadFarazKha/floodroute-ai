"""Village risk ranking with honest abstention.

Risk = people exposed x mean depth, discounted when the detector is
unsure. Villages whose mean uncertainty is high are not ranked as safe;
they go on a 'send the drone back for a closer look' list instead.
"""

ABSTAIN_UNCERTAINTY = 0.42


def village_risk(rows, villages):
    out = []
    for name, info in villages.items():
        tiles = [r for r in rows if r["village"] == name]
        flooded = [r for r in tiles if r["pred_flooded"]]
        exposed = sum(r["population"] for r in flooded)
        mean_depth = (sum(r["est_depth"] for r in flooded) / len(flooded)
                      if flooded else 0.0)
        mean_unc = sum(r["uncertainty"] for r in tiles) / len(tiles)
        score = exposed * (0.4 + mean_depth) * (1.0 - 0.5 * mean_unc)
        out.append({"village": name, "population": info["population"],
                    "centre": info["centre"],
                    "flooded_tiles": len(flooded), "tiles": len(tiles),
                    "people_exposed": exposed,
                    "mean_depth_m": round(mean_depth, 3),
                    "mean_uncertainty": round(mean_unc, 3),
                    "risk_score": round(score, 1),
                    "needs_recheck": mean_unc >= ABSTAIN_UNCERTAINTY})
    out.sort(key=lambda v: -v["risk_score"])
    for i, v in enumerate(out, 1):
        v["priority"] = i
    return out


def road_report(rows):
    roads = [r for r in rows if r["road"]]
    flooded = [r for r in roads if r["pred_flooded"]]
    deep = [r for r in flooded if r["est_depth"] > 0.6]
    return {"road_tiles": len(roads), "flooded_road_tiles": len(flooded),
            "impassable_truck_tiles": len(deep),
            "flooded_road_km": round(len(flooded) * 25 / 1000, 2)}
