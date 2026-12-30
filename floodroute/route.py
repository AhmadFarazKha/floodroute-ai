"""Rescue routing: A* over the tile grid with flood-depth cost.

A route that is shortest on a dry map can drive a rescue truck into deep
water. Cost therefore mixes distance with estimated depth, and tiles
deeper than the vehicle limit are impassable. Uncertainty adds a safety
margin so the planner prefers tiles the detector is sure about.
"""
import heapq

from .scene import WIDTH, HEIGHT, TILE_M

VEHICLE_LIMITS = {"foot": 0.4, "car": 0.3, "truck": 0.6, "boat": 99.0}


def passable(row, vehicle):
    return row["est_depth"] <= VEHICLE_LIMITS[vehicle]


def _cost(row, vehicle):
    depth_penalty = 14.0 * row["est_depth"] ** 2
    uncertainty_penalty = 1.5 * row["uncertainty"] if row["est_depth"] > 0 else 0.0
    road_bonus = 0.55 if row["road"] else 1.0
    return (1.0 + depth_penalty + uncertainty_penalty) * road_bonus


def astar(rows, start, goal, vehicle="truck"):
    grid = {(r["x"], r["y"]): r for r in rows}
    open_heap = [(0.0, start)]
    came, gscore = {start: None}, {start: 0.0}
    while open_heap:
        _, cur = heapq.heappop(open_heap)
        if cur == goal:
            break
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nb = (cur[0] + dx, cur[1] + dy)
            if not (0 <= nb[0] < WIDTH and 0 <= nb[1] < HEIGHT):
                continue
            row = grid[nb]
            if nb != goal and not passable(row, vehicle):
                continue
            ng = gscore[cur] + _cost(row, vehicle)
            if nb not in gscore or ng < gscore[nb]:
                gscore[nb] = ng
                came[nb] = cur
                h = abs(nb[0] - goal[0]) + abs(nb[1] - goal[1])
                heapq.heappush(open_heap, (ng + h, nb))
    if goal not in came:
        return None
    path, cur = [], goal
    while cur is not None:
        path.append(cur)
        cur = came[cur]
    return list(reversed(path))


def straight_line(start, goal):
    """Naive dry-map route: step toward the goal, ignore water."""
    path, (x, y) = [start], start
    while (x, y) != goal:
        if x != goal[0]:
            x += 1 if goal[0] > x else -1
        elif y != goal[1]:
            y += 1 if goal[1] > y else -1
        path.append((x, y))
    return path


def route_stats(rows, path):
    grid = {(r["x"], r["y"]): r for r in rows}
    depths = [grid[p]["est_depth"] for p in path]
    flooded = [d for d in depths if d > 0.05]
    return {"tiles": len(path),
            "distance_m": round((len(path) - 1) * TILE_M),
            "max_depth_m": round(max(depths) if depths else 0.0, 3),
            "flooded_metres": round(len(flooded) * TILE_M),
            "mean_depth_m": round(sum(depths) / len(depths), 3) if depths else 0.0}
