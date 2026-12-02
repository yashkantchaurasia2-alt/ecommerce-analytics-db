#!/usr/bin/env python3
"""Mini-Courier Planner - command line entry point.

Run with no arguments for a menu, or use a command:

    python main.py plan --data data/small --capacity 30
    python main.py generate --points 40 --parcels 120 --out data/my_city
    python main.py trace dijkstra --data data/small
    python main.py benchmark --quick
    python main.py test

`python main.py <command> -h` lists every option.
"""

import argparse
import csv
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from courier import benchmark, knapsack as ks                      # noqa: E402
from courier.data_io import (DataError, clock_to_minutes, generate_city,  # noqa: E402
                             generate_parcels, load_dataset, write_dataset)
from courier.graph import shortest_paths_between                    # noqa: E402
from courier.planner import PlanSettings, plan_deliveries           # noqa: E402
from courier.report import plan_rows, render_plan                   # noqa: E402
from courier.sorting import SORTS                                   # noqa: E402
from courier.trace import (trace_dijkstra, trace_knapsack,          # noqa: E402
                           trace_merge_sort, trace_nearest_neighbour)
from courier.visualize import HAVE_MPL, plot_bars, plot_routes      # noqa: E402


def resolve(path):
    """Accept paths relative to the current folder or to this project."""
    if os.path.exists(path):
        return path
    alt = os.path.join(HERE, path)
    return alt if os.path.exists(alt) else path


# --------------------------------------------------------------------------
# plan
# --------------------------------------------------------------------------
def cmd_plan(args):
    folder = resolve(args.data)
    name = os.path.basename(os.path.normpath(folder))
    locations, graph, parcels, depot = load_dataset(folder, args.start)
    settings = PlanSettings(capacity_kg=args.capacity, speed_kmh=args.speed,
                            service_min=args.service, max_trips=args.trips, vans=args.vans, zones=args.zones,
                            sort_algorithm=args.sort, use_2opt=not args.no_2opt,
                            heap_dijkstra=not args.array_dijkstra)
    plan = plan_deliveries(graph, parcels, depot, settings, locations)
    start_min = clock_to_minutes(args.start)

    text = render_plan(plan, locations, graph, settings, start_min, name,
                       show_graph=args.show_graph or len(locations) <= 15)
    print(text)

    out = args.out or os.path.join(HERE, "outputs", name)
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "plan.txt"), "w", encoding="utf-8") as fh:
        fh.write(text + "\n")
    rows = plan_rows(plan, start_min)
    with open(os.path.join(out, "plan.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]) if rows else ["parcel_id"])
        w.writeheader()
        w.writerows(rows)
    if plan.first_dp:
        cands, table = plan.first_dp
        with open(os.path.join(out, "dp_table.txt"), "w", encoding="utf-8") as fh:
            fh.write(ks.format_table(cands, table, settings.capacity_kg,
                                     max_cols=settings.capacity_kg + 1) + "\n")
    summary = {
        "dataset": name, "capacity_kg": settings.capacity_kg, "trips": [
            {"trip": t.number, "van": t.van, "parcels": [p.parcel_id for p in t.loaded], "load_kg": t.load_kg,
             "value": t.total_value, "stop_order": t.stop_order, "road_path": t.full_path,
             "km": round(t.route_km, 2), "km_nearest_neighbour": round(t.route_km_before_2opt, 2)}
            for t in plan.trips],
        "total_km": round(plan.total_km, 2),
        "late": [p.parcel_id for p in plan.late_parcels],
        "too_heavy": [p.parcel_id for p in plan.unshippable],
        "timings_ms": {k: round(v * 1000, 4) for k, v in plan.timings.items()},
    }
    with open(os.path.join(out, "plan.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)

    if HAVE_MPL and not args.no_charts:
        plot_routes(plan, locations, graph, depot, os.path.join(out, "route_map.png"),
                    f"Delivery routes - {name} ({plan.total_km:.1f} km)")
        plot_bars({k.split(". ", 1)[1]: v * 1000 for k, v in sorted(plan.timings.items())},
                  "time (ms)", f"Runtime of each step - {name}",
                  os.path.join(out, "step_runtime.png"))
    print(f"\nSaved: plan.txt, plan.csv, plan.json, dp_table.txt"
          f"{', route_map.png, step_runtime.png' if HAVE_MPL and not args.no_charts else ''}"
          f"  ->  {os.path.relpath(out)}")
    return 0


# --------------------------------------------------------------------------
# generate
# --------------------------------------------------------------------------
def cmd_generate(args):
    locations, roads = generate_city(args.points, seed=args.seed)
    dests = [n for n in locations if n != "D"]
    parcels, _ = generate_parcels(args.parcels, dests, seed=args.seed, start_clock=args.start)
    write_dataset(args.out, locations, roads, parcels, start_clock=args.start)
    print(f"Wrote {args.points} delivery points, {len(roads)} roads and "
          f"{args.parcels} parcels to {args.out}")
    print(f"Plan it with:  python main.py plan --data {args.out}")
    return 0


# --------------------------------------------------------------------------
# trace
# --------------------------------------------------------------------------
def cmd_trace(args):
    if args.algorithm == "sort":
        values = [int(x) for x in args.values.split(",")] if args.values else [38, 27, 43, 3, 9, 82, 10]
        print(f"Merge sort trace on {values}\n")
        print(f"\nresult: {trace_merge_sort(values)}")
        return 0

    if args.algorithm == "knapsack":
        if args.items:
            items = []
            for i, chunk in enumerate(args.items.split(","), start=1):
                w, v = chunk.split(":")
                items.append((f"i{i}", int(w), int(v)))
        else:
            items = [("i1", 1, 1), ("i2", 3, 4), ("i3", 4, 5), ("i4", 5, 7)]
        cap = args.capacity or 7
        print(f"0/1 knapsack trace, capacity {cap}, items (name, weight, value) {items}\n")
        trace_knapsack(items, cap)
        return 0

    folder = resolve(args.data)
    locations, graph, parcels, depot = load_dataset(folder)
    source = args.source or depot
    if args.algorithm == "dijkstra":
        print(graph.describe())
        print(f"\nDijkstra trace from {source}\n")
        trace_dijkstra(graph, source)
        return 0

    # nn: tour over every delivery point that has a parcel
    stops = [depot] + sorted({p.destination for p in parcels})
    dist, _ = shortest_paths_between(graph, stops)
    print("Road distance matrix (km, from Dijkstra):")
    print("      " + "".join(f"{b:>7}" for b in stops))
    for a in stops:
        print(f"{a:<6}" + "".join(f"{dist[a][b]:>7.1f}" for b in stops))
    print("\nNearest-neighbour trace\n")
    trace_nearest_neighbour(depot, stops, dist)
    return 0


# --------------------------------------------------------------------------
# benchmark / test
# --------------------------------------------------------------------------
def cmd_benchmark(args):
    out = args.out or os.path.join(HERE, "outputs", "benchmark")
    path = benchmark.run_all(out, quick=args.quick)
    print(f"Open {os.path.relpath(path)} to see the tables and charts.")
    return 0


def cmd_test(_args):
    suite = unittest.defaultTestLoader.discover(os.path.join(HERE, "tests"), top_level_dir=HERE)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return 0 if result.wasSuccessful() else 1


# --------------------------------------------------------------------------
# menu (no arguments)
# --------------------------------------------------------------------------
def ask(prompt, default):
    value = input(f"{prompt} [{default}]: ").strip()
    return value or str(default)


def menu(parser):
    while True:
        print("\n=== Mini-Courier Planner ===")
        print(" 1  Plan the SMALL sample  (8 points, 12 parcels)")
        print(" 2  Plan the MEDIUM sample (30 points, 80 parcels)")
        print(" 3  Plan the LARGE sample  (150 points, 600 parcels)")
        print(" 4  Plan my own dataset folder")
        print(" 5  Generate a random dataset")
        print(" 6  Trace an algorithm step by step")
        print(" 7  Run the benchmark (quick)")
        print(" 8  Run the tests")
        print(" 0  Exit")
        try:
            choice = input("Choose: ").strip()
        except EOFError:
            return 0
        try:
            if choice == "0":
                return 0
            if choice in {"1", "2", "3", "4"}:
                data = {"1": "data/small", "2": "data/medium", "3": "data/large"}.get(choice)
                if data is None:
                    data = ask("Folder with locations.csv, roads.csv, parcels.csv", "data/small")
                cap = ask("Van capacity in kg", 30 if choice == "1" else 100)
                vans = ask("Number of vans", {"1": 1, "2": 3, "3": 15}.get(choice, 1))
                argv = ["plan", "--data", data, "--capacity", cap, "--vans", vans]
            elif choice == "5":
                argv = ["generate", "--points", ask("Delivery points", 20),
                        "--parcels", ask("Parcels", 50), "--seed", ask("Random seed", 1),
                        "--out", ask("Output folder", "data/custom")]
            elif choice == "6":
                algo = ask("Algorithm: sort / knapsack / dijkstra / nn", "dijkstra")
                argv = ["trace", algo]
            elif choice == "7":
                argv = ["benchmark", "--quick"]
            elif choice == "8":
                argv = ["test"]
            else:
                print("Please type a number from the menu.")
                continue
            args = parser.parse_args(argv)
            args.func(args)
        except (DataError, ValueError, KeyError) as exc:
            print(f"Error: {exc}")
        input("\nPress Enter to return to the menu...")


def build_parser():
    p = argparse.ArgumentParser(description="Mini-Courier Planner: sorting + knapsack DP + "
                                            "Dijkstra + nearest-neighbour TSP")
    sub = p.add_subparsers(dest="command")

    pl = sub.add_parser("plan", help="plan delivery trips for a dataset")
    pl.add_argument("--data", default="data/small", help="dataset folder (default data/small)")
    pl.add_argument("--capacity", type=int, default=30, help="van capacity in kg (default 30)")
    pl.add_argument("--vans", type=int, default=1, help="vans working in parallel (default 1)")
    pl.add_argument("--zones", type=int, default=0,
                    help="optimisation: batch trips by N zones around the depot (default off)")
    pl.add_argument("--speed", type=float, default=30.0, help="average speed km/h (default 30)")
    pl.add_argument("--service", type=float, default=5.0, help="minutes per stop (default 5)")
    pl.add_argument("--start", default="09:00", help="trip start time HH:MM (default 09:00)")
    pl.add_argument("--trips", type=int, default=0, help="max trips, 0 = all (default 0)")
    pl.add_argument("--sort", choices=sorted(SORTS), default="merge", help="sorting algorithm")
    pl.add_argument("--no-2opt", action="store_true", help="skip the 2-opt improvement")
    pl.add_argument("--array-dijkstra", action="store_true", help="use the O(V^2) Dijkstra")
    pl.add_argument("--show-graph", action="store_true", help="print the adjacency list")
    pl.add_argument("--no-charts", action="store_true", help="do not draw PNG charts")
    pl.add_argument("--out", help="output folder (default outputs/<dataset>)")
    pl.set_defaults(func=cmd_plan)

    g = sub.add_parser("generate", help="create a random dataset")
    g.add_argument("--points", type=int, default=20, help="delivery points (default 20)")
    g.add_argument("--parcels", type=int, default=50, help="parcels (default 50)")
    g.add_argument("--seed", type=int, default=1, help="random seed (default 1)")
    g.add_argument("--start", default="09:00")
    g.add_argument("--out", default="data/custom")
    g.set_defaults(func=cmd_generate)

    t = sub.add_parser("trace", help="print every step of one algorithm")
    t.add_argument("algorithm", choices=["sort", "knapsack", "dijkstra", "nn"])
    t.add_argument("--values", help="sort: comma list, e.g. 5,2,9,1")
    t.add_argument("--items", help="knapsack: weight:value list, e.g. 2:3,3:4,4:5")
    t.add_argument("--capacity", type=int, help="knapsack capacity (default 7)")
    t.add_argument("--data", default="data/small", help="dijkstra/nn dataset")
    t.add_argument("--source", help="dijkstra start node (default depot)")
    t.set_defaults(func=cmd_trace)

    b = sub.add_parser("benchmark", help="time every step on growing inputs, draw charts")
    b.add_argument("--quick", action="store_true", help="smaller sizes (~10 s)")
    b.add_argument("--out", help="output folder (default outputs/benchmark)")
    b.set_defaults(func=cmd_benchmark)

    ts = sub.add_parser("test", help="run the unit tests")
    ts.set_defaults(func=cmd_test)
    return p


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command is None:
        return menu(parser)
    try:
        return args.func(args)
    except DataError as exc:
        print(f"Input error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
