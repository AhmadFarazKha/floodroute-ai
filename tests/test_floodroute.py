import unittest

from floodroute.scene import make_scene, WIDTH, HEIGHT, Tile
from floodroute.detect import ndwi, mndwi, water_probability, uncertainty, detect, estimate_depth
from floodroute.risk import village_risk, road_report
from floodroute.route import astar, straight_line, route_stats, passable, VEHICLE_LIMITS
from floodroute.staging import plan_rescue, reachable
from floodroute.pipeline import run


def tile(green, nir, swir, elev=1.0, depth=0.0):
    return Tile(0, 0, elev, depth, green, nir, swir)


class TestScene(unittest.TestCase):
    def setUp(self):
        self.scene = make_scene()

    def test_grid_size(self):
        self.assertEqual(len(self.scene.tiles), WIDTH * HEIGHT)

    def test_deterministic(self):
        a, b = make_scene(7), make_scene(7)
        self.assertEqual([t.true_depth for t in a.tiles],
                         [t.true_depth for t in b.tiles])

    def test_some_flooded_some_dry(self):
        flooded = sum(t.flooded for t in self.scene.tiles)
        self.assertTrue(0 < flooded < len(self.scene.tiles))

    def test_villages_present(self):
        self.assertEqual(len(self.scene.villages), 5)

    def test_roads_exist(self):
        self.assertGreater(sum(t.road for t in self.scene.tiles), 50)

    def test_higher_river_more_flood(self):
        low = sum(t.flooded for t in make_scene(river_level=2.6).tiles)
        high = sum(t.flooded for t in make_scene(river_level=4.2).tiles)
        self.assertGreater(high, low)


class TestDetect(unittest.TestCase):
    def test_ndwi_water_positive(self):
        self.assertGreater(ndwi(tile(0.25, 0.05, 0.04)), 0.4)

    def test_ndwi_vegetation_negative(self):
        self.assertLess(ndwi(tile(0.13, 0.35, 0.22)), 0)

    def test_mndwi_water_positive(self):
        self.assertGreater(mndwi(tile(0.25, 0.05, 0.04)), 0.4)

    def test_probability_water_high(self):
        self.assertGreater(water_probability(tile(0.25, 0.05, 0.04)), 0.9)

    def test_probability_dry_low(self):
        self.assertLess(water_probability(tile(0.13, 0.35, 0.22)), 0.2)

    def test_uncertainty_in_range(self):
        for t in make_scene().tiles[::37]:
            self.assertTrue(0.0 <= uncertainty(t) <= 1.0)

    def test_depth_zero_when_dry(self):
        self.assertEqual(estimate_depth(tile(0.13, 0.35, 0.22, elev=5.0), 3.4), 0.0)

    def test_metrics_sane(self):
        _, m = detect(make_scene())
        self.assertTrue(0.8 < m["f1"] <= 1.0)
        self.assertTrue(0.0 < m["precision"] <= 1.0)
        self.assertTrue(0.0 < m["recall"] <= 1.0)
        self.assertLess(m["depth_mae_m"], 0.25)

    def test_confusion_sums(self):
        _, m = detect(make_scene())
        self.assertEqual(m["tp"] + m["fp"] + m["fn"] + m["tn"], WIDTH * HEIGHT)


class TestRiskRoute(unittest.TestCase):
    def setUp(self):
        self.scene, self.rows, self.result = run()

    def test_risk_sorted(self):
        scores = [v["risk_score"] for v in self.result["villages"]]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_top_village_has_exposed_people(self):
        self.assertGreater(self.result["villages"][0]["people_exposed"], 0)

    def test_dry_village_zero_risk(self):
        dry = [v for v in self.result["villages"] if v["people_exposed"] == 0]
        self.assertTrue(all(v["risk_score"] == 0.0 for v in dry))

    def test_road_report(self):
        r = road_report(self.rows)
        self.assertGreater(r["flooded_road_tiles"], 0)
        self.assertLessEqual(r["impassable_truck_tiles"], r["flooded_road_tiles"])

    def test_safe_route_respects_truck_limit(self):
        self.assertLessEqual(self.result["safe_route"]["max_depth_m"],
                             VEHICLE_LIMITS["truck"] + 0.001)

    def test_safe_route_shallower_than_naive(self):
        self.assertLess(self.result["safe_route"]["max_depth_m"],
                        self.result["naive_route"]["max_depth_m"])

    def test_staging_mode_when_deep(self):
        self.assertIn(self.result["route_mode"], ("direct", "staging+boat"))

    def test_boat_reaches_further(self):
        goal = tuple(self.result["villages"][0]["centre"])
        boat = plan_rescue(self.rows, self.scene.depot, goal, "boat")
        self.assertEqual(boat["mode"], "direct")

    def test_reachable_contains_depot(self):
        self.assertIn(self.scene.depot, reachable(self.rows, self.scene.depot, "truck"))

    def test_straight_line_endpoints(self):
        p = straight_line((60, 4), (10, 10))
        self.assertEqual(p[0], (60, 4))
        self.assertEqual(p[-1], (10, 10))

    def test_route_stats_distance(self):
        s = route_stats(self.rows, [(0, 0), (1, 0), (2, 0)])
        self.assertEqual(s["distance_m"], 50)

    def test_passable_limits(self):
        row = {"est_depth": 0.5}
        self.assertFalse(passable(row, "car"))
        self.assertTrue(passable(row, "truck"))
        self.assertTrue(passable(row, "boat"))

    def test_astar_adjacent(self):
        path = astar(self.rows, (60, 4), (58, 6), "truck")
        self.assertIsNotNone(path)
        for a, b in zip(path, path[1:]):
            self.assertEqual(abs(a[0] - b[0]) + abs(a[1] - b[1]), 1)

    def test_pipeline_synthetic_label(self):
        self.assertTrue(self.result["synthetic"])

    def test_runtime_fast(self):
        self.assertLess(self.result["runtime_ms"], 5000)


if __name__ == "__main__":
    unittest.main()
