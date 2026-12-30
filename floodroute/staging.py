"""Staging-point logic: when the village itself is under deep water, the
truck route ends at the closest reachable dry tile and boats cover the
last stretch. Returning 'no route' would abandon the village; returning
a route through 2 m of water would drown the truck. This is the honest
middle: drive as close as safely possible, then switch vehicle.
"""
from collections import deque

from .route import astar, passable, route_stats
from .scene import WIDTH, HEIGHT, TILE_M


def reachable(rows, start, vehicle):
    grid = {(r["x"], r["y"]): r for r in rows}
    seen, queue = {start}, deque([start])
    while queue:
        x, y = queue.popleft()
        for nb in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if nb in seen or not (0 <= nb[0] < WIDTH and 0 <= nb[1] < HEIGHT):
                continue
            if passable(grid[nb], vehicle):
                seen.add(nb)
                queue.append(nb)
    return seen


def plan_rescue(rows, depot, goal, vehicle="truck"):
    direct = astar(rows, depot, goal, vehicle)
    if direct:
        return {"mode": "direct", "staging": goal, "path": direct,
                "stats": route_stats(rows, direct), "boat_metres": 0}
    reach = reachable(rows, depot, vehicle)
    staging = min(reach, key=lambda p: (abs(p[0] - goal[0]) + abs(p[1] - goal[1]), p))
    path = astar(rows, depot, staging, vehicle)
    boat_tiles = abs(staging[0] - goal[0]) + abs(staging[1] - goal[1])
    return {"mode": "staging+boat", "staging": staging, "path": path,
            "stats": route_stats(rows, path),
            "boat_metres": round(boat_tiles * TILE_M)}
