"""Step-by-step traces for the viva ("trace the algorithm on this input").

These repeat the logic of the real algorithms but print every step.
Each function returns the same answer as the real one, and the tests
check that they agree.
"""

import heapq
import math

from .tsp import tour_length


def trace_merge_sort(values, depth=0, log=print):
    pad = "  " * depth
    if len(values) <= 1:
        log(f"{pad}base case {values}")
        return list(values)
    mid = len(values) // 2
    log(f"{pad}split {values} -> {values[:mid]} | {values[mid:]}")
    left = trace_merge_sort(values[:mid], depth + 1, log)
    right = trace_merge_sort(values[mid:], depth + 1, log)
    merged, i, j = [], 0, 0
    while i < len(left) and j < len(right):
        if left[i] <= right[j]:
            merged.append(left[i]); i += 1
        else:
            merged.append(right[j]); j += 1
    merged += left[i:] + right[j:]
    log(f"{pad}merge {left} + {right} -> {merged}")
    return merged


def trace_knapsack(items, capacity, log=print):
    """items: list of (name, weight, value)."""
    n = len(items)
    dp = [[0] * (capacity + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        name, w, v = items[i - 1]
        for c in range(capacity + 1):
            dp[i][c] = dp[i - 1][c]
            if w <= c and v + dp[i - 1][c - w] > dp[i][c]:
                dp[i][c] = v + dp[i - 1][c - w]
        log(f"row {i} ({name}: w={w}, v={v}): {dp[i]}")
    log("")
    head = "        " + "".join(f"{c:>4}" for c in range(capacity + 1))
    log(head)
    log("  none  " + "".join(f"{x:>4}" for x in dp[0]))
    for i, (name, _, _) in enumerate(items, start=1):
        log(f"  {name:<5} " + "".join(f"{x:>4}" for x in dp[i]))
    chosen, c = [], capacity
    log("")
    log("backtrack from dp[n][W]:")
    for i in range(n, 0, -1):
        name, w, _ = items[i - 1]
        if dp[i][c] != dp[i - 1][c]:
            log(f"  dp[{i}][{c}]={dp[i][c]} != dp[{i-1}][{c}]={dp[i-1][c]} -> take {name}, c = {c}-{w} = {c - w}")
            chosen.append(name)
            c -= w
        else:
            log(f"  dp[{i}][{c}] == dp[{i-1}][{c}] -> skip {name}")
    chosen.reverse()
    log(f"best value = {dp[n][capacity]}, chosen = {chosen}")
    return chosen, dp[n][capacity]


def trace_dijkstra(graph, source, log=print):
    dist = {n: math.inf for n in graph.adj}
    prev = {n: None for n in graph.adj}
    dist[source] = 0.0
    heap = [(0.0, source)]
    settled = set()
    step = 0
    while heap:
        d, u = heapq.heappop(heap)
        if u in settled:
            log(f"  pop ({d:g}, {u}) - already settled, skip")
            continue
        settled.add(u)
        step += 1
        log(f"step {step}: settle {u} at distance {d:g}")
        for v, km in graph.adj[u]:
            if v in settled:
                continue
            nd = d + km
            if nd < dist[v]:
                old = "inf" if dist[v] == math.inf else f"{dist[v]:g}"
                log(f"    relax {u}->{v}: {d:g} + {km:g} = {nd:g} < {old}  -> update")
                dist[v], prev[v] = nd, u
                heapq.heappush(heap, (nd, v))
            else:
                log(f"    relax {u}->{v}: {d:g} + {km:g} = {nd:g} >= {dist[v]:g}  -> keep")
    log("")
    log("final distances: " + ", ".join(f"{n}={dist[n]:g}" for n in sorted(dist)))
    return dist, prev


def trace_nearest_neighbour(start, stops, dist, log=print):
    tour, current = [start], start
    unvisited = set(stops) - {start}
    while unvisited:
        options = sorted(unvisited, key=lambda s: (dist[current][s], s))
        listing = ", ".join(f"{s}={dist[current][s]:g}" for s in options)
        nxt = options[0]
        log(f"at {current}: unvisited {listing} -> go to {nxt}")
        tour.append(nxt)
        unvisited.remove(nxt)
        current = nxt
    tour.append(start)
    log(f"all visited, return to {start}")
    log(f"tour = {' -> '.join(tour)}, length = {tour_length(tour, dist):g} km")
    return tour
