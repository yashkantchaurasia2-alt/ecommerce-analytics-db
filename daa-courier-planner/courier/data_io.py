"""Reading, validating and generating datasets.

A dataset is a folder with three CSV files:

    locations.csv  node_id,name,x,y              (x, y in km; first row = depot)
    roads.csv      from,to,km                    (two-way roads)
    parcels.csv    parcel_id,destination,weight_kg,deadline,priority
                   deadline = clock time "HH:MM"; priority = HIGH/MEDIUM/LOW or 1/2/3
"""

import csv
import math
import os
import random

from .graph import Graph
from .models import Location, Parcel, PRIORITY_NAMES

PRIORITY_CODES = {"HIGH": 1, "MEDIUM": 2, "LOW": 3, "1": 1, "2": 2, "3": 3}


class DataError(ValueError):
    """Raised with a clear, human-readable message for bad input files."""


def clock_to_minutes(text):
    """'13:30' -> 810 minutes after midnight."""
    try:
        hh, mm = text.strip().split(":")
        hh, mm = int(hh), int(mm)
    except ValueError:
        raise DataError(f"Bad time '{text}', expected HH:MM") from None
    if not (0 <= hh < 48 and 0 <= mm < 60):
        raise DataError(f"Bad time '{text}'")
    return hh * 60 + mm


def minutes_to_clock(minutes):
    minutes = int(round(minutes))
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def _read_csv(path, required):
    if not os.path.exists(path):
        raise DataError(f"Missing file: {path}")
    with open(path, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    if rows:
        missing = [c for c in required if c not in rows[0]]
        if missing:
            raise DataError(f"{os.path.basename(path)} is missing column(s): {', '.join(missing)}")
    return rows


def load_dataset(folder, start_clock="09:00"):
    """Load and validate a dataset folder.

    Returns (locations, graph, parcels, depot_id).  Parcel deadlines are
    converted to minutes after `start_clock`.
    """
    start = clock_to_minutes(start_clock)

    loc_rows = _read_csv(os.path.join(folder, "locations.csv"), ["node_id", "name", "x", "y"])
    if not loc_rows:
        raise DataError("locations.csv has no rows")
    locations = {}
    for row in loc_rows:
        node = row["node_id"].strip()
        if node in locations:
            raise DataError(f"Duplicate location id {node}")
        locations[node] = Location(node, row["name"].strip(), float(row["x"]), float(row["y"]))
    depot = loc_rows[0]["node_id"].strip()

    graph = Graph()
    for node in locations:
        graph.add_node(node)
    for row in _read_csv(os.path.join(folder, "roads.csv"), ["from", "to", "km"]):
        u, v = row["from"].strip(), row["to"].strip()
        for n in (u, v):
            if n not in locations:
                raise DataError(f"roads.csv uses unknown location '{n}'")
        km = float(row["km"])
        if km < 0:
            raise DataError(f"Road {u}-{v} has negative length")
        graph.add_edge(u, v, km)

    parcels, seen = [], set()
    rows = _read_csv(os.path.join(folder, "parcels.csv"),
                     ["parcel_id", "destination", "weight_kg", "deadline", "priority"])
    for row in rows:
        pid = row["parcel_id"].strip()
        if pid in seen:
            raise DataError(f"Duplicate parcel id {pid}")
        seen.add(pid)
        dest = row["destination"].strip()
        if dest not in locations:
            raise DataError(f"Parcel {pid}: unknown destination '{dest}'")
        if dest == depot:
            raise DataError(f"Parcel {pid}: destination is the depot")
        try:
            weight = int(row["weight_kg"])
        except ValueError:
            raise DataError(f"Parcel {pid}: weight must be a whole number of kg") from None
        if weight <= 0:
            raise DataError(f"Parcel {pid}: weight must be positive")
        prio = PRIORITY_CODES.get(row["priority"].strip().upper())
        if prio is None:
            raise DataError(f"Parcel {pid}: priority must be HIGH, MEDIUM or LOW")
        deadline = clock_to_minutes(row["deadline"]) - start
        parcels.append(Parcel(pid, dest, weight, deadline, prio))
    if not parcels:
        raise DataError("parcels.csv has no rows")
    return locations, graph, parcels, depot


# --------------------------------------------------------------------------
# Random dataset generator (for larger tests and benchmarks)
# --------------------------------------------------------------------------
def generate_city(n_points, seed=42, size_km=20.0, k_nearest=3):
    """Random city: depot + n_points delivery points joined by roads.

    Each point is joined to its k nearest neighbours, then extra roads are
    added until the graph is connected.  Road length = straight-line
    distance x 1.25 (roads are not straight).
    """
    rng = random.Random(seed)
    locations = {"D": Location("D", "Depot", size_km / 2, size_km / 2)}
    for i in range(1, n_points + 1):
        node = f"C{i}"
        locations[node] = Location(node, f"Customer {i}",
                                   round(rng.uniform(0, size_km), 2),
                                   round(rng.uniform(0, size_km), 2))
    ids = list(locations)

    def euclid(a, b):
        la, lb = locations[a], locations[b]
        return math.hypot(la.x - lb.x, la.y - lb.y)

    def road_km(a, b):
        return round(max(0.1, euclid(a, b) * 1.25), 2)

    edges = set()
    for a in ids:
        nearest = sorted((b for b in ids if b != a), key=lambda b: euclid(a, b))[:k_nearest]
        for b in nearest:
            edges.add(tuple(sorted((a, b))))

    # Join components until everything is reachable from the depot.
    graph = _graph_from_edges(ids, edges, road_km)
    while True:
        reached = _reachable(graph, "D")
        if len(reached) == len(ids):
            break
        outside = [n for n in ids if n not in reached]
        a, b = min(((x, y) for x in reached for y in outside), key=lambda e: euclid(*e))
        edges.add(tuple(sorted((a, b))))
        graph.add_edge(a, b, road_km(a, b))

    roads = [(a, b, road_km(a, b)) for a, b in sorted(edges)]
    return locations, roads


def _graph_from_edges(ids, edges, road_km):
    g = Graph()
    for n in ids:
        g.add_node(n)
    for a, b in edges:
        g.add_edge(a, b, road_km(a, b))
    return g


def _reachable(graph, start):
    seen, stack = {start}, [start]
    while stack:
        u = stack.pop()
        for v, _ in graph.adj[u]:
            if v not in seen:
                seen.add(v)
                stack.append(v)
    return seen


def generate_parcels(n_parcels, destinations, seed=42, start_clock="09:00"):
    """Random parcels: weights 1-25 kg, deadlines 2-12 h after the start time."""
    rng = random.Random(seed + 1)
    start = clock_to_minutes(start_clock)
    parcels = []
    for i in range(1, n_parcels + 1):
        deadline = rng.randrange(120, 720, 15)
        parcels.append(Parcel(
            parcel_id=f"P{i:04d}",
            destination=rng.choice(destinations),
            weight=rng.choice([1, 1, 2, 2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 25]),
            deadline=deadline,
            priority=rng.choices([1, 2, 3], weights=[2, 5, 3])[0],
        ))
    return parcels, start


def write_dataset(folder, locations, roads, parcels, start_clock="09:00"):
    os.makedirs(folder, exist_ok=True)
    start = clock_to_minutes(start_clock)
    with open(os.path.join(folder, "locations.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["node_id", "name", "x", "y"])
        for loc in locations.values():
            w.writerow([loc.node_id, loc.name, loc.x, loc.y])
    with open(os.path.join(folder, "roads.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["from", "to", "km"])
        w.writerows(roads)
    with open(os.path.join(folder, "parcels.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["parcel_id", "destination", "weight_kg", "deadline", "priority"])
        for p in parcels:
            w.writerow([p.parcel_id, p.destination, p.weight,
                        minutes_to_clock(start + p.deadline), PRIORITY_NAMES[p.priority]])
