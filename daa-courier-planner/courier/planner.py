"""The integrated pipeline: sort -> knapsack -> Dijkstra -> TSP.

    parcels --(1) merge sort by deadline/priority--> ordered queue
            --(2) 0/1 knapsack DP, van capacity --> parcels for this trip
            --(3) Dijkstra from depot and each stop --> road distance matrix
            --(4) nearest-neighbour TSP + 2-opt --> stop order
            --(5) expand legs into road paths, compute km and arrival times
    repeat (2)-(5) on the parcels left over until all are planned.

With several vans, each new trip goes to the van that is free earliest
(greedy list scheduling), so vans work in parallel.

Optional optimisation (zones > 1): the city is cut into equal pie slices
around the depot.  Each trip takes the zone of the most urgent parcel still
waiting and runs the knapsack only on that zone's parcels, so a van's stops
are close together instead of spread over the whole city.
"""

import math
import time
from dataclasses import dataclass, field

from . import knapsack as ks
from .graph import dijkstra, dijkstra_array, shortest_paths_between
from .models import Stop, Trip
from .sorting import prioritise
from .tsp import nearest_neighbour_tour, tour_length, two_opt


@dataclass
class PlanSettings:
    capacity_kg: int = 50       # van capacity
    speed_kmh: float = 30.0     # average city speed
    service_min: float = 5.0    # time to hand over parcels at a stop
    reload_min: float = 15.0    # time at the depot between trips
    max_trips: int = 0          # 0 = keep going until every parcel is planned
    vans: int = 1               # vans working in parallel
    zones: int = 0              # >1: split the city into pie-slice zones around the depot
    sort_algorithm: str = "merge"
    use_2opt: bool = True
    heap_dijkstra: bool = True


@dataclass
class Plan:
    sorted_parcels: list
    trips: list
    unshippable: list                         # heavier than the van
    left_over: list                           # not planned (max_trips reached)
    timings: dict = field(default_factory=dict)   # step -> seconds
    first_dp: tuple = None                    # (candidates, table) of trip 1

    @property
    def total_km(self):
        return sum(t.route_km for t in self.trips)

    @property
    def late_parcels(self):
        return [p for t in self.trips for s in t.stops if not s.on_time
                for p in s.parcels if s.arrival_min > p.deadline]


def _timed(timings, name, fn, *args, **kwargs):
    t0 = time.perf_counter()
    result = fn(*args, **kwargs)
    timings[name] = timings.get(name, 0.0) + time.perf_counter() - t0
    return result


def zone_map(locations, depot, zones):
    """node -> zone number, by the angle of the node around the depot."""
    d = locations[depot]
    width = 2 * math.pi / zones
    return {n: int(((math.atan2(l.y - d.y, l.x - d.x) + math.pi) % (2 * math.pi)) // width)
            for n, l in locations.items()}


def plan_deliveries(graph, parcels, depot, settings=None, locations=None):
    s = settings or PlanSettings()
    timings = {}
    zone_of = zone_map(locations, depot, s.zones) if s.zones > 1 and locations else None

    # (1) Prioritise: earliest deadline first, then HIGH priority first.
    queue = _timed(timings, "1. sort parcels", prioritise, parcels, s.sort_algorithm)

    unshippable = [p for p in queue if p.weight > s.capacity_kg]
    queue = [p for p in queue if p.weight <= s.capacity_kg]

    trips, first_dp = [], None
    van_free_at = [0.0] * max(1, s.vans)     # minute each van is back at the depot
    while queue and (s.max_trips == 0 or len(trips) < s.max_trips):
        # (2) Fill the van optimally.
        if zone_of:
            zone = zone_of[queue[0].destination]      # zone of the most urgent parcel
            candidates = [p for p in queue if zone_of[p.destination] == zone]
        else:
            candidates = queue
        chosen, value, table = _timed(timings, "2. knapsack DP", ks.knapsack_dp,
                                      candidates, s.capacity_kg)
        if first_dp is None:
            first_dp = (list(candidates), table)
        chosen_ids = {p.parcel_id for p in chosen}
        queue = [p for p in queue if p.parcel_id not in chosen_ids]

        van = min(range(len(van_free_at)), key=van_free_at.__getitem__)
        trip = _build_route(graph, depot, chosen, value, len(trips) + 1,
                            van_free_at[van], s, timings)
        trip.van = van + 1
        trips.append(trip)
        van_free_at[van] = trip.stops[-1].arrival_min + s.reload_min

    return Plan(sorted_parcels=list(prioritise(parcels, s.sort_algorithm)),
                trips=trips, unshippable=unshippable, left_over=queue,
                timings=timings, first_dp=first_dp)


def _build_route(graph, depot, chosen, value, number, start_clock, s, timings):
    by_stop = {}
    for p in chosen:
        by_stop.setdefault(p.destination, []).append(p)
    points = [depot] + sorted(by_stop)

    # (3) Road distances between every pair of points (k Dijkstra runs).
    algo = dijkstra if s.heap_dijkstra else dijkstra_array
    dist, paths = _timed(timings, "3. dijkstra", shortest_paths_between, graph, points, algo)

    # (4) Visiting order.
    tour = _timed(timings, "4. nearest-neighbour TSP", nearest_neighbour_tour,
                  depot, points, dist)
    before = tour_length(tour, dist)
    if s.use_2opt:
        tour = _timed(timings, "5. 2-opt improvement", two_opt, tour, dist)

    # (5) Expand to real roads and compute arrival times.
    full_path = [depot]
    stops, clock = [], start_clock
    for a, b in zip(tour, tour[1:]):
        full_path.extend(paths[(a, b)][1:])
        leg = dist[a][b]
        clock += leg / s.speed_kmh * 60
        drop = by_stop.get(b, []) if b != depot else []
        on_time = all(clock <= p.deadline for p in drop)
        stops.append(Stop(b, drop, clock, leg, on_time))
        if drop:
            clock += s.service_min

    return Trip(number=number, van=1, depart_min=start_clock, loaded=chosen, load_kg=sum(p.weight for p in chosen),
                total_value=value, stop_order=tour, full_path=full_path, stops=stops,
                route_km=tour_length(tour, dist), route_km_before_2opt=before)
