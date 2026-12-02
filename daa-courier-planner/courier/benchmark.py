"""Phase 4 - Performance testing.

Times every major step on growing inputs, checks the fast algorithms
against slow exact ones, and writes charts + a Markdown summary.
"""

import os
import random
import statistics
import time

from . import knapsack as ks
from .data_io import generate_city, generate_parcels
from .models import Parcel
from .graph import Graph, dijkstra, dijkstra_array, shortest_paths_between
from .planner import PlanSettings, plan_deliveries
from .sorting import SORTS, parcel_sort_key
from .tsp import brute_force_tour, nearest_neighbour_tour, tour_length, two_opt
from .visualize import plot_bars, plot_lines


def best_time(fn, *args, repeat=3, **kwargs):
    """Smallest of `repeat` runs, in milliseconds (least affected by noise)."""
    best = float("inf")
    for _ in range(repeat):
        t0 = time.perf_counter()
        fn(*args, **kwargs)
        best = min(best, time.perf_counter() - t0)
    return best * 1000


def _city_graph(n_points, seed):
    locations, roads = generate_city(n_points, seed=seed)
    g = Graph()
    for n in locations:
        g.add_node(n)
    for a, b, km in roads:
        g.add_edge(a, b, km)
    return locations, g


def bench_sorting(quick):
    sizes = [100, 500, 1000, 2000, 5000] if quick else [100, 500, 1000, 2000, 5000, 10000, 20000]
    parcels_all = generate_parcels(max(sizes), ["X"], seed=7)[0]
    series = {name: [] for name in ["merge", "quick", "heap", "insertion", "python sorted()"]}
    rows = []
    for n in sizes:
        data = parcels_all[:n]
        row = {"n": n}
        for name, fn in SORTS.items():
            if name == "insertion" and n > 2000:
                row[name] = None
                continue
            ms = best_time(fn, data, key=parcel_sort_key)
            series[name].append((n, ms))
            row[name] = ms
        ms = best_time(sorted, data, key=parcel_sort_key)
        series["python sorted()"].append((n, ms))
        row["python sorted()"] = ms
        rows.append(row)
    return series, rows


def bench_knapsack(quick):
    rng = random.Random(3)
    sizes = [10, 25, 50, 100, 200] if quick else [10, 25, 50, 100, 200, 400, 800]
    caps = [50, 200]
    series, rows = {}, []
    pool = generate_parcels(max(sizes), ["X"], seed=11)[0]
    for cap in caps:
        series[f"DP, W={cap} kg"] = []
        for n in sizes:
            items = pool[:n]
            ms = best_time(ks.knapsack_dp, items, cap)
            series[f"DP, W={cap} kg"].append((n, ms))
            _, dp_val, _ = ks.knapsack_dp(items, cap)
            _, g_val = ks.knapsack_greedy(items, cap)
            rows.append({"n": n, "W": cap, "dp_ms": ms,
                         "greedy_ms": best_time(ks.knapsack_greedy, items, cap),
                         "dp_value": dp_val, "greedy_value": g_val})

    # Correctness and exponential cost: DP vs brute force on small n.
    brute = []
    for n in ([8, 10, 12, 14, 16] if quick else [8, 10, 12, 14, 16, 18]):
        items = [Parcel(f"B{i}", "X", rng.randint(1, 15), rng.randrange(60, 600, 15),
                               rng.choice([1, 2, 3])) for i in range(n)]
        _, dp_val, _ = ks.knapsack_dp(items, 40)
        _, bf_val = ks.knapsack_brute_force(items, 40)
        brute.append({"n": n, "dp_ms": best_time(ks.knapsack_dp, items, 40),
                      "brute_ms": best_time(ks.knapsack_brute_force, items, 40, repeat=1),
                      "match": dp_val == bf_val})
    return series, rows, brute


def bench_dijkstra(quick):
    sizes = [50, 100, 250, 500, 1000] if quick else [50, 100, 250, 500, 1000, 2000, 4000]
    series = {"heap  O((V+E) log V)": [], "array O(V^2)": []}
    rows = []
    for v in sizes:
        _, g = _city_graph(v, seed=v)
        h = best_time(dijkstra, g, "D")
        a = best_time(dijkstra_array, g, "D")
        same = dijkstra(g, "D")[0] == dijkstra_array(g, "D")[0]
        series["heap  O((V+E) log V)"].append((v + 1, h))
        series["array O(V^2)"].append((v + 1, a))
        rows.append({"V": v + 1, "E": g.edge_count(), "heap_ms": h, "array_ms": a, "same": same})
    return series, rows


def bench_tsp(quick):
    exact_rows = []
    for k in [4, 5, 6, 7, 8] if quick else [4, 5, 6, 7, 8, 9]:
        gaps_nn, gaps_2opt, t_bf, t_nn = [], [], [], []
        for seed in range(5):
            _, g = _city_graph(k + 10, seed=100 + seed * 7 + k)
            stops = [f"C{i}" for i in range(1, k + 1)]
            dist, _ = shortest_paths_between(g, ["D"] + stops)
            _, opt = brute_force_tour("D", ["D"] + stops, dist)
            nn = nearest_neighbour_tour("D", ["D"] + stops, dist)
            imp = two_opt(nn, dist)
            gaps_nn.append((tour_length(nn, dist) / opt - 1) * 100)
            gaps_2opt.append((tour_length(imp, dist) / opt - 1) * 100)
            t_bf.append(best_time(brute_force_tour, "D", ["D"] + stops, dist, repeat=1))
            t_nn.append(best_time(nearest_neighbour_tour, "D", ["D"] + stops, dist))
        exact_rows.append({"k": k, "nn_gap": statistics.mean(gaps_nn),
                           "two_opt_gap": statistics.mean(gaps_2opt),
                           "brute_ms": statistics.mean(t_bf), "nn_ms": statistics.mean(t_nn)})

    big_rows = []
    series = {"nearest neighbour": [], "nearest neighbour + 2-opt": []}
    for k in [10, 25, 50, 100] if quick else [10, 25, 50, 100, 200]:
        _, g = _city_graph(k, seed=500 + k)
        stops = ["D"] + [f"C{i}" for i in range(1, k + 1)]
        dist, _ = shortest_paths_between(g, stops)
        nn_ms = best_time(nearest_neighbour_tour, "D", stops, dist)
        nn = nearest_neighbour_tour("D", stops, dist)
        opt_ms = best_time(two_opt, nn, dist, repeat=1)
        imp = two_opt(nn, dist)
        series["nearest neighbour"].append((k, nn_ms))
        series["nearest neighbour + 2-opt"].append((k, nn_ms + opt_ms))
        big_rows.append({"k": k, "nn_km": tour_length(nn, dist), "two_opt_km": tour_length(imp, dist),
                         "nn_ms": nn_ms, "two_opt_ms": opt_ms})
    return exact_rows, series, big_rows


def bench_pipeline(quick):
    configs = [(10, 20), (25, 60), (50, 150), (100, 400)] if quick else \
              [(10, 20), (25, 60), (50, 150), (100, 400), (200, 1000)]
    rows = []
    step_series = {}
    for points, n_parcels in configs:
        _, g = _city_graph(points, seed=points)
        parcels, _ = generate_parcels(n_parcels, [f"C{i}" for i in range(1, points + 1)], seed=points)
        t0 = time.perf_counter()
        plan = plan_deliveries(g, parcels, "D", PlanSettings(capacity_kg=100))
        total = (time.perf_counter() - t0) * 1000
        rows.append({"points": points, "parcels": n_parcels, "trips": len(plan.trips),
                     "km": plan.total_km, "total_ms": total,
                     **{k: v * 1000 for k, v in plan.timings.items()}})
        for step, secs in plan.timings.items():
            step_series.setdefault(step, []).append((n_parcels, secs * 1000))
    return rows, step_series


def bench_zones():
    """Optimisation: zone batching vs plain knapsack on the whole city."""
    locations, g = _city_graph(150, seed=21)
    parcels, _ = generate_parcels(600, [f"C{i}" for i in range(1, 151)], seed=21)
    rows = []
    for zones in (0, 4, 8, 12, 16):
        settings = PlanSettings(capacity_kg=100, vans=15, zones=zones)
        t0 = time.perf_counter()
        plan = plan_deliveries(g, parcels, "D", settings, locations)
        ms = (time.perf_counter() - t0) * 1000
        rows.append({"zones": zones, "trips": len(plan.trips), "km": plan.total_km,
                     "late": len(plan.late_parcels), "ms": ms,
                     "dp_ms": plan.timings["2. knapsack DP"] * 1000})
    return rows


def _fmt(x, digits=3):
    return "-" if x is None else f"{x:.{digits}f}"


def run_all(out_dir, quick=False, log=print):
    os.makedirs(out_dir, exist_ok=True)
    md = ["# Benchmark results", "",
          "All times are in milliseconds (best of 3 runs unless noted), measured with "
          "`time.perf_counter()`. Generated by `python main.py benchmark"
          + (" --quick" if quick else "") + "`.", ""]

    log("[1/6] sorting ...")
    series, rows = bench_sorting(quick)
    plot_lines(series, "number of parcels (n)", "time (ms, log scale)",
               "Sorting parcels by deadline + priority", os.path.join(out_dir, "sorting.png"), logy=True)
    md += ["## 1. Sorting parcels", "", "![sorting](sorting.png)", "",
           "| n | merge | quick | heap | insertion | python sorted() |", "|---|---|---|---|---|---|"]
    md += [f"| {r['n']} | {_fmt(r['merge'])} | {_fmt(r['quick'])} | {_fmt(r['heap'])} | "
           f"{_fmt(r['insertion'])} | {_fmt(r['python sorted()'])} |" for r in rows]
    md += ["", "Insertion sort is skipped above n = 2000 because it is O(n²).", ""]

    log("[2/6] knapsack ...")
    series, rows, brute = bench_knapsack(quick)
    plot_lines(series, "number of parcels (n)", "time (ms)",
               "0/1 knapsack DP: time grows with n x W", os.path.join(out_dir, "knapsack.png"))
    md += ["## 2. Knapsack (box filling)", "", "![knapsack](knapsack.png)", "",
           "| n | W (kg) | DP ms | greedy ms | DP value | greedy value | greedy loses |",
           "|---|---|---|---|---|---|---|"]
    md += [f"| {r['n']} | {r['W']} | {_fmt(r['dp_ms'])} | {_fmt(r['greedy_ms'])} | {r['dp_value']} | "
           f"{r['greedy_value']} | {r['dp_value'] - r['greedy_value']} |" for r in rows]
    md += ["", "DP checked against brute force (all 2ⁿ subsets, W = 40):", "",
           "| n | DP ms | brute force ms | same answer |", "|---|---|---|---|"]
    md += [f"| {r['n']} | {_fmt(r['dp_ms'])} | {_fmt(r['brute_ms'], 1)} | {'yes' if r['match'] else 'NO'} |"
           for r in brute]
    plot_lines({"DP O(nW)": [(r["n"], r["dp_ms"]) for r in brute],
                "brute force O(2^n)": [(r["n"], r["brute_ms"]) for r in brute]},
               "number of parcels (n)", "time (ms, log scale)", "Knapsack: DP vs brute force",
               os.path.join(out_dir, "knapsack_vs_brute.png"), logy=True)
    md += ["", "![knapsack vs brute force](knapsack_vs_brute.png)", ""]

    log("[3/6] dijkstra ...")
    series, rows = bench_dijkstra(quick)
    plot_lines(series, "number of nodes (V)", "time (ms)",
               "Dijkstra: binary heap vs array", os.path.join(out_dir, "dijkstra.png"))
    md += ["## 3. Dijkstra (one source)", "", "![dijkstra](dijkstra.png)", "",
           "| V | E | heap ms | array ms | same distances |", "|---|---|---|---|---|"]
    md += [f"| {r['V']} | {r['E']} | {_fmt(r['heap_ms'])} | {_fmt(r['array_ms'])} | "
           f"{'yes' if r['same'] else 'NO'} |" for r in rows]
    md += [""]

    log("[4/6] TSP ...")
    exact_rows, series, big_rows = bench_tsp(quick)
    plot_lines(series, "number of stops (k)", "time (ms)", "Route ordering time",
               os.path.join(out_dir, "tsp_time.png"))
    md += ["## 4. Route ordering (TSP)", "",
           "Approximation quality against the exact optimum (brute force, average of 5 random cities):", "",
           "| stops k | nearest-neighbour gap | NN + 2-opt gap | brute force ms | NN ms |",
           "|---|---|---|---|---|"]
    md += [f"| {r['k']} | {r['nn_gap']:.1f}% | {r['two_opt_gap']:.1f}% | {_fmt(r['brute_ms'], 2)} | "
           f"{_fmt(r['nn_ms'])} |" for r in exact_rows]
    md += ["", "Larger routes (brute force impossible):", "", "![tsp](tsp_time.png)", "",
           "| stops k | NN km | NN + 2-opt km | saved | NN ms | 2-opt ms |", "|---|---|---|---|---|---|"]
    md += [f"| {r['k']} | {r['nn_km']:.1f} | {r['two_opt_km']:.1f} | "
           f"{(1 - r['two_opt_km'] / r['nn_km']) * 100:.1f}% | {_fmt(r['nn_ms'])} | {_fmt(r['two_opt_ms'])} |"
           for r in big_rows]
    plot_bars({f"k={r['k']}": r["nn_gap"] for r in exact_rows}, "% longer than optimal",
              "Nearest-neighbour tour vs optimal", os.path.join(out_dir, "tsp_gap.png"))
    md += ["", "![tsp gap](tsp_gap.png)", ""]

    log("[5/6] full pipeline ...")
    rows, step_series = bench_pipeline(quick)
    plot_lines(step_series, "number of parcels", "time (ms, log scale)",
               "Full planner: time spent in each step", os.path.join(out_dir, "pipeline_steps.png"),
               logy=True)
    steps = sorted(step_series)
    md += ["## 5. Full pipeline (van capacity 100 kg)", "", "![pipeline](pipeline_steps.png)", "",
           "| points | parcels | trips | km | " + " | ".join(steps) + " | total ms |",
           "|" + "---|" * (len(steps) + 5)]
    md += [f"| {r['points']} | {r['parcels']} | {r['trips']} | {r['km']:.1f} | "
           + " | ".join(_fmt(r.get(s)) for s in steps) + f" | {_fmt(r['total_ms'])} |" for r in rows]
    md += [""]

    log("[6/6] zone optimisation ...")
    rows = bench_zones()
    plot_bars({("off" if r["zones"] == 0 else f"{r['zones']} zones"): r["km"] for r in rows},
              "total km driven", "Zone batching: 150 points, 600 parcels, 15 vans",
              os.path.join(out_dir, "zones_km.png"))
    plot_bars({("off" if r["zones"] == 0 else f"{r['zones']} zones"): r["late"] for r in rows},
              "late parcels", "Zone batching: late parcels", os.path.join(out_dir, "zones_late.png"))
    md += ["## 6. Optimisation: zone batching (150 points, 600 parcels, 15 vans x 100 kg)", "",
           "| zones | trips | total km | late parcels | knapsack ms | total ms |", "|---|---|---|---|---|---|"]
    md += [f"| {'off' if r['zones'] == 0 else r['zones']} | {r['trips']} | {r['km']:.1f} | {r['late']} | "
           f"{_fmt(r['dp_ms'], 1)} | {_fmt(r['ms'], 1)} |" for r in rows]
    md += ["", "![zones km](zones_km.png)", "", "![zones late](zones_late.png)", ""]

    with open(os.path.join(out_dir, "benchmark_results.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(md))
    log(f"Charts and tables written to {out_dir}")
    return os.path.join(out_dir, "benchmark_results.md")
