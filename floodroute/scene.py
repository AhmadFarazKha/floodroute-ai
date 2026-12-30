"""Synthetic drone-survey scene generation (seeded, clearly labelled).

A river runs along the west edge. Elevation rises to the east with noise;
where the river level exceeds elevation the tile is truly flooded, with a
true depth. Each tile also gets simulated spectral bands (green, NIR, SWIR)
so the detector must work from sensor-like signals, never from the truth.
Roads are two crossing polylines; villages are population clusters.
"""
import math
import random
from dataclasses import dataclass, field

WIDTH, HEIGHT = 64, 42
TILE_M = 25.0  # each tile is 25 m x 25 m


@dataclass
class Tile:
    x: int
    y: int
    elevation: float
    true_depth: float
    green: float
    nir: float
    swir: float
    road: bool = False
    village: str = ""
    population: int = 0

    @property
    def flooded(self):
        return self.true_depth > 0.05


@dataclass
class Scene:
    tiles: list
    river_level: float
    villages: dict = field(default_factory=dict)
    depot: tuple = (60, 4)

    def at(self, x, y):
        return self.tiles[y * WIDTH + x]


VILLAGES = {  # name: (cx, cy, radius, population)
    "Riverside": (10, 10, 3, 840),
    "Lowbridge": (18, 30, 3, 620),
    "Milltown": (30, 18, 4, 1150),
    "Hillcrest": (48, 32, 3, 430),
    "Depot Town": (58, 6, 3, 510),
}


def make_scene(seed=42, river_level=3.4):
    rng = random.Random(seed)
    tiles = []
    for y in range(HEIGHT):
        for x in range(WIDTH):
            # Elevation: low near river (west), rising east, gentle valley.
            elev = 0.6 + 0.11 * x + 1.1 * math.exp(-((y - 21) / 9.0) ** 2) * -1.0
            elev += rng.gauss(0, 0.28)
            elev = max(0.1, elev)
            depth = max(0.0, river_level - elev)
            if depth <= 0.05:
                depth = 0.0
            # Simulated bands: water absorbs NIR/SWIR strongly, reflects green.
            if depth > 0:
                strength = min(1.0, depth / 1.5)
                green = 0.16 + 0.10 * strength + rng.gauss(0, 0.02)
                nir = 0.30 - 0.24 * strength + rng.gauss(0, 0.025)
                swir = 0.26 - 0.21 * strength + rng.gauss(0, 0.025)
            elif rng.random() < 0.035:
                # Wet soil / shadow: dark in NIR, the classic false alarm.
                green = 0.15 + rng.gauss(0, 0.02)
                nir = 0.17 + rng.gauss(0, 0.03)
                swir = 0.13 + rng.gauss(0, 0.03)
            else:
                green = 0.13 + rng.gauss(0, 0.02)
                nir = 0.34 + rng.gauss(0, 0.035)   # vegetation
                swir = 0.22 + rng.gauss(0, 0.03)
            tiles.append(Tile(x, y, round(elev, 3), round(depth, 3),
                              round(max(0.01, green), 4),
                              round(max(0.01, nir), 4),
                              round(max(0.01, swir), 4)))
    scene = Scene(tiles, river_level)
    # Roads: east-west highway at y=21 (with a dip), north-south at x=30.
    for x in range(WIDTH):
        scene.at(x, 21).road = True
        scene.at(x, 22).road = x % 3 == 0
    for y in range(HEIGHT):
        scene.at(30, y).road = True
    for name, (cx, cy, r, pop) in VILLAGES.items():
        members = []
        for t in tiles:
            if (t.x - cx) ** 2 + (t.y - cy) ** 2 <= r * r:
                t.village = name
                members.append(t)
        per = pop // max(1, len(members))
        for t in members:
            t.population = per
        scene.villages[name] = {"centre": (cx, cy), "population": pop,
                                "tiles": len(members)}
    return scene
