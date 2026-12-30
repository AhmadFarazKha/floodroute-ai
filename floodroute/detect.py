"""Water detection from spectral indices + depth/uncertainty estimation.

NDWI  = (green - NIR)  / (green + NIR)    (McFeeters 1996)
MNDWI = (green - SWIR) / (green + SWIR)   (Xu 2006)
The two indices are fused into a water probability; disagreement between
them becomes the uncertainty signal used for honest abstention.
"""
import math


def ndwi(t):
    return (t.green - t.nir) / (t.green + t.nir)


def mndwi(t):
    return (t.green - t.swir) / (t.green + t.swir)


def _logistic(z):
    return 1.0 / (1.0 + math.exp(-z))


def water_probability(t):
    return _logistic(6.0 * ndwi(t) + 5.0 * mndwi(t) - 0.4)


def uncertainty(t):
    """High when the two indices disagree or probability is near 0.5."""
    p = water_probability(t)
    disagree = abs(ndwi(t) - mndwi(t))
    borderline = 1.0 - abs(p - 0.5) * 2.0
    return round(min(1.0, 0.55 * disagree + 0.45 * borderline), 4)


def estimate_depth(t, river_level):
    """Depth from probability scaled by how far below river level we are."""
    p = water_probability(t)
    if p < 0.5:
        return 0.0
    headroom = max(0.0, river_level - t.elevation)
    return round(headroom * (0.55 + 0.45 * p), 3)


def detect(scene, threshold=0.35):
    """Return per-tile dicts + segmentation metrics against synthetic truth."""
    rows, tp, fp, fn, tn = [], 0, 0, 0, 0
    depth_err, depth_n = 0.0, 0
    for t in scene.tiles:
        p = water_probability(t)
        pred = p >= threshold
        est = estimate_depth(t, scene.river_level)
        if pred and t.flooded:
            tp += 1
        elif pred:
            fp += 1
        elif t.flooded:
            fn += 1
        else:
            tn += 1
        if t.flooded:
            depth_err += abs(est - t.true_depth)
            depth_n += 1
        rows.append({"x": t.x, "y": t.y, "p_water": round(p, 4),
                     "pred_flooded": pred, "est_depth": est,
                     "uncertainty": uncertainty(t), "road": t.road,
                     "village": t.village, "population": t.population})
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    iou = tp / (tp + fp + fn) if tp + fp + fn else 0.0
    metrics = {"tp": tp, "fp": fp, "fn": fn, "tn": tn,
               "precision": round(precision, 4), "recall": round(recall, 4),
               "f1": round(f1, 4), "iou": round(iou, 4),
               "depth_mae_m": round(depth_err / depth_n, 3) if depth_n else 0.0,
               "flooded_tiles_true": tp + fn,
               "flooded_area_km2": round((tp + fn) * 625 / 1e6, 3)}
    return rows, metrics
