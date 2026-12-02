"""Mini-Courier Planner.

Plans courier delivery trips by combining four algorithm families:

    sorting      -> sorting.py   (merge, quick, heap, insertion sort)
    dynamic prog -> knapsack.py  (0/1 knapsack with DP table)
    graphs       -> graph.py     (Dijkstra, heap and array versions)
    approximation-> tsp.py       (nearest-neighbour TSP, 2-opt, brute force)

planner.py joins them into one pipeline and benchmark.py measures them.
"""

__version__ = "1.0.0"
