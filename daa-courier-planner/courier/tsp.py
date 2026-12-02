"""Phase 3 - Delivery order: travelling-salesman approximation.

Given road distances between the depot and every stop (from Dijkstra),
find a short tour depot -> all stops -> depot.

    nearest_neighbour_tour : greedy approximation, O(k^2)
    two_opt                : local improvement of a tour, O(k^2) per pass
    brute_force_tour       : exact, O(k!) - only for k <= 9, to measure
                             how far the approximation is from optimal
"""

from itertools import permutations


def tour_length(tour, dist):
    return sum(dist[tour[i]][tour[i + 1]] for i in range(len(tour) - 1))


def nearest_neighbour_tour(start, stops, dist):
    """From the current point always drive to the closest unvisited stop.

    Ties are broken by node id so the result is repeatable.
    """
    tour = [start]
    unvisited = set(stops) - {start}
    current = start
    while unvisited:
        nxt = min(unvisited, key=lambda s: (dist[current][s], s))
        tour.append(nxt)
        unvisited.remove(nxt)
        current = nxt
    tour.append(start)   # return to the depot
    return tour


def two_opt(tour, dist):
    """Repeatedly reverse a section of the tour while that makes it shorter.

    Removes "crossing" legs that nearest-neighbour often leaves behind.
    The depot stays fixed at both ends.
    """
    best = list(tour)
    improved = True
    while improved:
        improved = False
        for i in range(1, len(best) - 2):
            for j in range(i + 1, len(best) - 1):
                a, b = best[i - 1], best[i]
                c, d = best[j], best[j + 1]
                delta = (dist[a][c] + dist[b][d]) - (dist[a][b] + dist[c][d])
                if delta < -1e-9:
                    best[i:j + 1] = reversed(best[i:j + 1])
                    improved = True
    return best


def brute_force_tour(start, stops, dist):
    """Exact optimum by trying every order. k stops -> k! orders."""
    others = [s for s in stops if s != start]
    best_tour, best_len = None, float("inf")
    for perm in permutations(others):
        tour = [start, *perm, start]
        length = tour_length(tour, dist)
        if length < best_len:
            best_tour, best_len = tour, length
    return best_tour or [start, start], (best_len if best_tour else 0.0)
