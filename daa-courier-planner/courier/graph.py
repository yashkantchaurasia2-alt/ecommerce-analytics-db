"""Phase 3 - Route maker: road graph and Dijkstra's shortest paths.

The city is an undirected weighted graph:
    node  = depot or a customer delivery point
    edge  = a road, weight = length in km (must be >= 0 for Dijkstra)

It is stored as an adjacency list {node: [(neighbour, km), ...]}, which uses
O(V + E) memory and suits sparse road networks.

Two Dijkstra versions are provided so their runtimes can be compared:
    dijkstra       - binary heap (heapq):  O((V + E) log V)
    dijkstra_array - linear scan for min:  O(V^2)
"""

import heapq
import math


class Graph:
    def __init__(self):
        self.adj = {}

    def add_node(self, node):
        self.adj.setdefault(node, [])

    def add_edge(self, u, v, km):
        if km < 0:
            raise ValueError(f"Road {u}-{v} has negative length {km}")
        self.add_node(u)
        self.add_node(v)
        self.adj[u].append((v, km))
        self.adj[v].append((u, km))   # roads are two-way

    @property
    def nodes(self):
        return list(self.adj)

    def edge_count(self):
        return sum(len(n) for n in self.adj.values()) // 2

    def describe(self):
        lines = [f"{len(self.adj)} nodes, {self.edge_count()} roads (adjacency list)"]
        for node, nbrs in self.adj.items():
            joined = ", ".join(f"{v}({km:g} km)" for v, km in nbrs)
            lines.append(f"  {node:<4} -> {joined}")
        return "\n".join(lines)


def dijkstra(graph, source):
    """Shortest distance from `source` to every node, using a min-heap.

    Returns (dist, prev).  prev[v] is the node before v on the shortest
    path, so the path itself can be rebuilt with `build_path`.
    """
    if source not in graph.adj:
        raise KeyError(f"Unknown node {source}")
    dist = {node: math.inf for node in graph.adj}
    prev = {node: None for node in graph.adj}
    dist[source] = 0.0
    heap = [(0.0, source)]
    while heap:
        d, u = heapq.heappop(heap)
        if d > dist[u]:
            continue            # stale entry: u was already settled cheaper
        for v, km in graph.adj[u]:
            nd = d + km
            if nd < dist[v]:    # relax edge u-v
                dist[v] = nd
                prev[v] = u
                heapq.heappush(heap, (nd, v))
    return dist, prev


def dijkstra_array(graph, source):
    """Same result as `dijkstra`, but picks the next node by a linear scan."""
    dist = {node: math.inf for node in graph.adj}
    prev = {node: None for node in graph.adj}
    dist[source] = 0.0
    unvisited = set(graph.adj)
    while unvisited:
        u = min(unvisited, key=dist.__getitem__)   # O(V) scan
        if dist[u] == math.inf:
            break               # remaining nodes are unreachable
        unvisited.remove(u)
        for v, km in graph.adj[u]:
            if v in unvisited and dist[u] + km < dist[v]:
                dist[v] = dist[u] + km
                prev[v] = u
    return dist, prev


def build_path(prev, source, target):
    """Rebuild source -> target from the `prev` map. [] if unreachable."""
    path = []
    node = target
    while node is not None:
        path.append(node)
        if node == source:
            return path[::-1]
        node = prev[node]
    return []


def shortest_paths_between(graph, points, algorithm=dijkstra):
    """Run Dijkstra once from every point of interest.

    Returns (dist_matrix, paths) where dist_matrix[a][b] is the road
    distance between delivery points a and b and paths[(a, b)] is the node
    list.  Cost: k runs of Dijkstra for k points.
    """
    dist_matrix, paths = {}, {}
    for a in points:
        dist, prev = algorithm(graph, a)
        dist_matrix[a] = {}
        for b in points:
            if dist[b] == math.inf:
                raise ValueError(f"Delivery point {b} cannot be reached from {a}")
            dist_matrix[a][b] = dist[b]
            paths[(a, b)] = build_path(prev, a, b)
    return dist_matrix, paths
