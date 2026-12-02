"""Charts: route maps and runtime comparisons (matplotlib).

matplotlib is optional: if it is not installed the planner still works and
just skips the pictures.
"""

try:
    import matplotlib
    matplotlib.use("Agg")           # draw to files, no window needed
    import matplotlib.pyplot as plt
    HAVE_MPL = True
except ImportError:                 # pragma: no cover
    HAVE_MPL = False

TRIP_COLOURS = ["#2a6fdb", "#e0533d", "#2e9e5b", "#9b51e0", "#d98e04", "#14a3b8",
                "#c2185b", "#5d4037", "#607d8b", "#7cb342"]


def plot_routes(plan, locations, graph, depot, path, title):
    if not HAVE_MPL:
        return False
    fig, ax = plt.subplots(figsize=(8, 8))
    # All roads in light grey.
    drawn = set()
    for u, nbrs in graph.adj.items():
        for v, _ in nbrs:
            key = tuple(sorted((u, v)))
            if key in drawn:
                continue
            drawn.add(key)
            ax.plot([locations[u].x, locations[v].x], [locations[u].y, locations[v].y],
                    color="#d0d4da", lw=1, zorder=1)

    many = len(locations) > 40
    for i, trip in enumerate(plan.trips):
        colour = TRIP_COLOURS[i % len(TRIP_COLOURS)]
        xs = [locations[n].x for n in trip.full_path]
        ys = [locations[n].y for n in trip.full_path]
        ax.plot(xs, ys, color=colour, lw=2.2, alpha=0.85, zorder=2,
                label=f"Trip {trip.number}: {trip.route_km:.1f} km")
        for order, node in enumerate(trip.stop_order[1:-1], start=1):
            loc = locations[node]
            ax.scatter(loc.x, loc.y, s=60, color=colour, zorder=3, edgecolor="white")
            if not many:
                ax.annotate(f"{node} (#{order})", (loc.x, loc.y), xytext=(5, 5),
                            textcoords="offset points", fontsize=8)

    stops = {n for t in plan.trips for n in t.stop_order}
    others = [l for n, l in locations.items() if n not in stops]
    if others:
        ax.scatter([l.x for l in others], [l.y for l in others], s=14, color="#9aa1ab", zorder=2)
    d = locations[depot]
    ax.scatter(d.x, d.y, s=220, marker="s", color="black", zorder=4, label="Depot")
    ax.set_title(title)
    ax.set_xlabel("x (km)")
    ax.set_ylabel("y (km)")
    ax.set_aspect("equal", adjustable="datalim")
    ax.grid(alpha=0.25)
    ax.legend(loc="best", fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)
    return True


def plot_lines(series, xlabel, ylabel, title, path, logy=False):
    """series: {label: [(x, y), ...]}"""
    if not HAVE_MPL:
        return False
    fig, ax = plt.subplots(figsize=(8, 5))
    for i, (label, pts) in enumerate(series.items()):
        if not pts:
            continue
        xs, ys = zip(*pts)
        ax.plot(xs, ys, marker="o", lw=2, label=label, color=TRIP_COLOURS[i % len(TRIP_COLOURS)])
    if logy:
        ax.set_yscale("log")
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)
    return True


def plot_bars(values, ylabel, title, path):
    """values: {label: number}"""
    if not HAVE_MPL:
        return False
    fig, ax = plt.subplots(figsize=(8, 4.5))
    labels = list(values)
    nums = [values[k] for k in labels]
    bars = ax.bar(labels, nums, color=TRIP_COLOURS[: len(labels)])
    for b, n in zip(bars, nums):
        ax.annotate(f"{n:.2f}", (b.get_x() + b.get_width() / 2, b.get_height()),
                    ha="center", va="bottom", fontsize=8)
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    plt.setp(ax.get_xticklabels(), rotation=15, ha="right")
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)
    return True
