"""Correctness tests for every algorithm.  Run:  python main.py test"""

import math
import os
import random
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from courier import knapsack as ks                                     # noqa: E402
from courier.data_io import DataError, generate_city, load_dataset    # noqa: E402
from courier.graph import (Graph, build_path, dijkstra, dijkstra_array,  # noqa: E402
                           shortest_paths_between)
from courier.models import Parcel                                      # noqa: E402
from courier.planner import PlanSettings, plan_deliveries              # noqa: E402
from courier.sorting import SORTS, merge_sort, prioritise              # noqa: E402
from courier.trace import (trace_dijkstra, trace_knapsack,             # noqa: E402
                           trace_merge_sort, trace_nearest_neighbour)
from courier.tsp import (brute_force_tour, nearest_neighbour_tour,     # noqa: E402
                         tour_length, two_opt)

SMALL = os.path.join(ROOT, "data", "small")
quiet = lambda *a, **k: None   # noqa: E731


def random_parcels(n, seed):
    rng = random.Random(seed)
    return [Parcel(f"P{i}", "X", rng.randint(1, 15), rng.randrange(60, 600, 15),
                   rng.choice([1, 2, 3])) for i in range(n)]


def city_graph(n, seed):
    locations, roads = generate_city(n, seed=seed)
    g = Graph()
    for node in locations:
        g.add_node(node)
    for a, b, km in roads:
        g.add_edge(a, b, km)
    return g


class TestSorting(unittest.TestCase):
    def test_all_sorts_match_python_sorted(self):
        rng = random.Random(1)
        cases = [[], [5], [2, 1], [3, 3, 3], list(range(50)), list(range(50, 0, -1))]
        cases += [[rng.randint(-100, 100) for _ in range(n)] for n in (10, 101, 500)]
        for data in cases:
            for name, fn in SORTS.items():
                with self.subTest(sort=name, n=len(data)):
                    self.assertEqual(fn(data), sorted(data))

    def test_input_is_not_modified(self):
        data = [4, 1, 3, 2]
        for fn in SORTS.values():
            fn(data)
        self.assertEqual(data, [4, 1, 3, 2])

    def test_merge_sort_is_stable(self):
        pairs = [("a", 2), ("b", 1), ("c", 2), ("d", 1)]
        self.assertEqual(merge_sort(pairs, key=lambda p: p[1]),
                         [("b", 1), ("d", 1), ("a", 2), ("c", 2)])

    def test_prioritise_orders_by_deadline_then_priority(self):
        ps = [Parcel("A", "X", 1, 120, 3), Parcel("B", "X", 1, 60, 3),
              Parcel("C", "X", 1, 120, 1)]
        for algo in SORTS:
            self.assertEqual([p.parcel_id for p in prioritise(ps, algo)], ["B", "C", "A"])


class TestKnapsack(unittest.TestCase):
    def test_dp_equals_brute_force(self):
        for seed in range(25):
            items = random_parcels(random.Random(seed).randint(0, 12), seed)
            for cap in (0, 7, 20, 45):
                with self.subTest(seed=seed, cap=cap):
                    chosen, value, _ = ks.knapsack_dp(items, cap)
                    _, best = ks.knapsack_brute_force(items, cap)
                    self.assertEqual(value, best)
                    self.assertEqual(sum(p.value for p in chosen), value)
                    self.assertLessEqual(sum(p.weight for p in chosen), cap)
                    self.assertEqual(ks.knapsack_value_only(items, cap), value)

    def test_greedy_never_beats_dp_and_can_lose(self):
        for seed in range(20):
            items = random_parcels(15, seed)
            self.assertLessEqual(ks.knapsack_greedy(items, 30)[1], ks.knapsack_dp(items, 30)[1])
        # Classic counter-example: best ratio first wastes capacity.
        class Item:
            def __init__(self, w, v):
                self.weight, self.value = w, v
        items = [Item(1, 6), Item(5, 25), Item(5, 25)]   # ratios 6, 5, 5
        self.assertEqual(ks.knapsack_greedy(items, 10)[1], 31)
        self.assertEqual(ks.knapsack_dp(items, 10)[1], 50)

    def test_nothing_fits(self):
        chosen, value, _ = ks.knapsack_dp([Parcel("H", "X", 99, 60, 1)], 10)
        self.assertEqual((chosen, value), ([], 0))

    def test_trace_matches(self):
        items = [("i1", 1, 1), ("i2", 3, 4), ("i3", 4, 5), ("i4", 5, 7)]
        chosen, value = trace_knapsack(items, 7, log=quiet)
        self.assertEqual(value, 9)
        self.assertEqual(chosen, ["i2", "i3"])


class TestGraph(unittest.TestCase):
    def setUp(self):
        _, self.g, _, self.depot = load_dataset(SMALL)

    def test_known_shortest_paths(self):
        dist, prev = dijkstra(self.g, "HUB")
        # Direct road HUB-E is 12 km but HUB-B-E is 6.2 + 4.5 = 10.7 km.
        self.assertAlmostEqual(dist["E"], 10.7)
        self.assertEqual(build_path(prev, "HUB", "E"), ["HUB", "B", "E"])
        self.assertAlmostEqual(dist["H"], 10.5)          # HUB-C-H
        self.assertAlmostEqual(dist["G"], 10.0)          # HUB-A-G

    def test_heap_and_array_agree(self):
        for n in (5, 30, 120):
            g = city_graph(n, seed=n)
            for src in ("D", "C1", f"C{n}"):
                d1, _ = dijkstra(g, src)
                d2, _ = dijkstra_array(g, src)
                for node in d1:
                    self.assertAlmostEqual(d1[node], d2[node])

    def test_path_length_equals_distance(self):
        g = city_graph(60, seed=4)
        dist, prev = dijkstra(g, "D")
        weights = {(u, v): km for u in g.adj for v, km in g.adj[u]}
        for target in g.adj:
            path = build_path(prev, "D", target)
            self.assertAlmostEqual(sum(weights[(a, b)] for a, b in zip(path, path[1:])),
                                   dist[target])

    def test_unreachable_and_negative(self):
        g = Graph()
        g.add_edge("A", "B", 1)
        g.add_node("Z")
        dist, prev = dijkstra(g, "A")
        self.assertEqual(dist["Z"], math.inf)
        self.assertEqual(build_path(prev, "A", "Z"), [])
        with self.assertRaises(ValueError):
            g.add_edge("A", "Z", -2)

    def test_trace_matches(self):
        self.assertEqual(trace_dijkstra(self.g, "HUB", log=quiet)[0], dijkstra(self.g, "HUB")[0])


class TestTSP(unittest.TestCase):
    def _dist(self, n, seed):
        g = city_graph(n + 5, seed=seed)
        pts = ["D"] + [f"C{i}" for i in range(1, n + 1)]
        return pts, shortest_paths_between(g, pts)[0]

    def test_tour_is_valid(self):
        pts, dist = self._dist(12, 3)
        for tour in (nearest_neighbour_tour("D", pts, dist),
                     two_opt(nearest_neighbour_tour("D", pts, dist), dist)):
            self.assertEqual(tour[0], "D")
            self.assertEqual(tour[-1], "D")
            self.assertEqual(sorted(tour[1:-1]), sorted(pts[1:]))

    def test_two_opt_never_worse_and_brute_is_optimal(self):
        for seed in range(10):
            pts, dist = self._dist(7, seed)
            nn = nearest_neighbour_tour("D", pts, dist)
            imp = two_opt(nn, dist)
            _, best = brute_force_tour("D", pts, dist)
            self.assertLessEqual(tour_length(imp, dist), tour_length(nn, dist) + 1e-9)
            self.assertLessEqual(best, tour_length(imp, dist) + 1e-9)

    def test_trace_matches(self):
        pts, dist = self._dist(6, 2)
        self.assertEqual(trace_nearest_neighbour("D", pts, dist, log=quiet),
                         nearest_neighbour_tour("D", pts, dist))
        self.assertEqual(trace_merge_sort([5, 2, 9, 1, 5], log=quiet), [1, 2, 5, 5, 9])


class TestPlanner(unittest.TestCase):
    def check_plan(self, plan, parcels, cap):
        planned = [p.parcel_id for t in plan.trips for p in t.loaded]
        self.assertEqual(len(planned), len(set(planned)), "a parcel was loaded twice")
        self.assertEqual(set(planned) | {p.parcel_id for p in plan.unshippable + plan.left_over},
                         {p.parcel_id for p in parcels})
        for t in plan.trips:
            self.assertLessEqual(t.load_kg, cap)
            self.assertAlmostEqual(t.route_km, sum(s.leg_km for s in t.stops))
            self.assertEqual(t.full_path[0], t.full_path[-1])
            dests = {p.destination for p in t.loaded}
            self.assertEqual(set(t.stop_order[1:-1]), dests)

    def test_small_dataset(self):
        _, g, parcels, depot = load_dataset(SMALL)
        plan = plan_deliveries(g, parcels, depot, PlanSettings(capacity_kg=30))
        self.check_plan(plan, parcels, 30)
        self.assertEqual(len(plan.trips), 3)

    def test_many_settings(self):
        locations, g, parcels, depot = load_dataset(SMALL)
        heavy = parcels + [Parcel("BIG", "A", 500, 120, 1)]
        for cap in (12, 25, 80):
            for vans in (1, 3):
                for zones in (0, 4):
                    s = PlanSettings(capacity_kg=cap, vans=vans, zones=zones,
                                     use_2opt=zones == 0, heap_dijkstra=vans == 1)
                    plan = plan_deliveries(g, heavy, depot, s, locations)
                    with self.subTest(cap=cap, vans=vans, zones=zones):
                        self.check_plan(plan, heavy, cap)
                        self.assertEqual([p.parcel_id for p in plan.unshippable], ["BIG"])

    def test_trip_limit(self):
        _, g, parcels, depot = load_dataset(SMALL)
        plan = plan_deliveries(g, parcels, depot, PlanSettings(capacity_kg=30, max_trips=1))
        self.assertEqual(len(plan.trips), 1)
        self.assertTrue(plan.left_over)
        self.check_plan(plan, parcels, 30)


class TestDataValidation(unittest.TestCase):
    def write(self, parcels_csv, roads_csv="from,to,km\nD,A,2\n"):
        folder = tempfile.mkdtemp()
        with open(os.path.join(folder, "locations.csv"), "w") as fh:
            fh.write("node_id,name,x,y\nD,Depot,0,0\nA,Alpha,1,1\n")
        with open(os.path.join(folder, "roads.csv"), "w") as fh:
            fh.write(roads_csv)
        with open(os.path.join(folder, "parcels.csv"), "w") as fh:
            fh.write("parcel_id,destination,weight_kg,deadline,priority\n" + parcels_csv)
        return folder

    def test_valid_file_loads(self):
        _, _, parcels, depot = load_dataset(self.write("P1,A,3,10:00,high\n"))
        self.assertEqual(depot, "D")
        self.assertEqual(parcels[0].deadline, 60)
        self.assertEqual(parcels[0].priority, 1)

    def test_bad_rows_are_rejected(self):
        bad = ["P1,Q,3,10:00,HIGH\n", "P1,A,0,10:00,HIGH\n", "P1,A,2.5,10:00,HIGH\n",
               "P1,A,3,25:99,HIGH\n", "P1,A,3,10:00,URGENT\n", "P1,D,3,10:00,HIGH\n",
               "P1,A,3,10:00,HIGH\nP1,A,3,10:00,HIGH\n", ""]
        for rows in bad:
            with self.subTest(rows=rows):
                with self.assertRaises(DataError):
                    load_dataset(self.write(rows))
        with self.assertRaises(DataError):
            load_dataset(self.write("P1,A,3,10:00,HIGH\n", "from,to,km\nD,A,-1\n"))


if __name__ == "__main__":
    unittest.main()
