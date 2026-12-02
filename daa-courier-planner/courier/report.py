"""Human-readable text output of a plan (also saved to outputs/)."""

from .data_io import minutes_to_clock
from .knapsack import format_table


def _rule(char="="):
    return char * 72


def render_plan(plan, locations, graph, settings, start_min, dataset_name,
                show_graph=False, show_dp=True):
    out = []
    add = out.append
    clk = lambda m: minutes_to_clock(start_min + m)   # noqa: E731

    add(_rule())
    add(f" MINI-COURIER PLANNER  |  dataset: {dataset_name}")
    add(_rule())
    add(f" Parcels: {len(plan.sorted_parcels)}   Delivery points: {len(locations) - 1}"
        f"   Roads: {graph.edge_count()}")
    add(f" Vans: {settings.vans}   Capacity: {settings.capacity_kg} kg each   "
        f"Speed: {settings.speed_kmh:g} km/h   Start: {clk(0)}"
        + (f"   Zones: {settings.zones}" if settings.zones > 1 else ""))

    if show_graph:
        add("")
        add(" ROAD GRAPH")
        add(_rule("-"))
        add(graph.describe())

    add("")
    add(f" STEP 1  Parcels sorted by deadline, then priority  ({settings.sort_algorithm} sort)")
    add(_rule("-"))
    add(f" {'#':>3}  {'Parcel':<7} {'To':<5} {'Kg':>3}  {'Deadline':<8} {'Priority':<8} {'Value':>5}")
    limit = 25
    for i, p in enumerate(plan.sorted_parcels[:limit], start=1):
        add(f" {i:>3}  {p.parcel_id:<7} {p.destination:<5} {p.weight:>3}  "
            f"{clk(p.deadline):<8} {p.priority_name:<8} {p.value:>5}")
    if len(plan.sorted_parcels) > limit:
        add(f"  ... {len(plan.sorted_parcels) - limit} more parcels (see plan.txt / plan.csv)")

    if show_dp and plan.first_dp:
        candidates, table = plan.first_dp
        add("")
        add(f" STEP 2  0/1 knapsack DP table for trip 1 (rows = parcels, cols = capacity kg)")
        add(_rule("-"))
        if len(candidates) <= 15:
            add(format_table(candidates, table, settings.capacity_kg))
        else:
            add(f" Table is {len(candidates) + 1} x {settings.capacity_kg + 1}; "
                f"full table saved to dp_table.txt")
        add(f" Best value dp[n][W] = {table[-1][-1]}")

    for trip in plan.trips:
        add("")
        add(f" TRIP {trip.number}   van {trip.van}, departs {clk(trip.depart_min)}   "
            f"load {trip.load_kg}/{settings.capacity_kg} kg   value {trip.total_value}   "
            f"parcels {len(trip.loaded)}")
        add(_rule("-"))
        add("  Loaded (knapsack): " + ", ".join(p.parcel_id for p in trip.loaded))
        add("  Stop order (TSP):  " + " -> ".join(trip.stop_order))
        add("  Roads driven:      " + " -> ".join(trip.full_path))
        if settings.use_2opt:
            add(f"  Route length:      {trip.route_km:.2f} km "
                f"(nearest-neighbour {trip.route_km_before_2opt:.2f} km, 2-opt saved "
                f"{trip.route_km_before_2opt - trip.route_km:.2f} km)")
        else:
            add(f"  Route length:      {trip.route_km:.2f} km")
        add(f"  {'Stop':<5} {'Name':<22} {'Leg km':>7} {'Arrive':>7}  Parcels")
        for st in trip.stops:
            name = locations[st.node_id].name[:22]
            parcels = ", ".join(
                f"{p.parcel_id}(by {clk(p.deadline)})" for p in st.parcels) or "back at depot"
            flag = "" if st.on_time else "  LATE"
            add(f"  {st.node_id:<5} {name:<22} {st.leg_km:>7.2f} {clk(st.arrival_min):>7}  "
                f"{parcels}{flag}")

    add("")
    add(" SUMMARY")
    add(_rule("-"))
    planned = sum(len(t.loaded) for t in plan.trips)
    add(f"  Trips: {len(plan.trips)}   Parcels planned: {planned}   "
        f"Total distance: {plan.total_km:.2f} km")
    late = plan.late_parcels
    add(f"  On time: {planned - len(late)}   Late: {len(late)}"
        + (f"  ({', '.join(p.parcel_id for p in late[:10])}{' ...' if len(late) > 10 else ''})"
           if late else ""))
    if plan.unshippable:
        add("  Too heavy for the van: " + ", ".join(p.parcel_id for p in plan.unshippable))
    if plan.left_over:
        add(f"  Not planned (trip limit reached): {len(plan.left_over)} parcels")
    add("")
    add("  Runtime of each step (ms):")
    for step, secs in sorted(plan.timings.items()):
        add(f"    {step:<28} {secs * 1000:>9.3f}")
    add(_rule())
    return "\n".join(out)


def plan_rows(plan, start_min):
    """One CSV row per parcel: which trip, stop number and ETA."""
    rows = []
    for trip in plan.trips:
        for n, st in enumerate(trip.stops, start=1):
            for p in st.parcels:
                rows.append({
                    "parcel_id": p.parcel_id, "trip": trip.number, "van": trip.van, "stop_no": n,
                    "destination": p.destination, "weight_kg": p.weight,
                    "priority": p.priority_name,
                    "deadline": minutes_to_clock(start_min + p.deadline),
                    "eta": minutes_to_clock(start_min + st.arrival_min),
                    "on_time": "yes" if st.arrival_min <= p.deadline else "no",
                })
    for p in plan.unshippable:
        rows.append({"parcel_id": p.parcel_id, "trip": "-", "van": "-", "stop_no": "-",
                     "destination": p.destination, "weight_kg": p.weight,
                     "priority": p.priority_name,
                     "deadline": minutes_to_clock(start_min + p.deadline),
                     "eta": "-", "on_time": "too heavy"})
    return rows
