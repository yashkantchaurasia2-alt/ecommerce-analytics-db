"""Phase 2 - Box filling: 0/1 knapsack by dynamic programming.

Problem: the van carries at most W kg.  Each parcel i has weight w[i] and
value v[i] (from priority and deadline).  Choose a subset with total weight
<= W and the largest total value.  A parcel is either loaded or not (0/1).

Recurrence (dp[i][c] = best value using the first i parcels, capacity c):

    dp[0][c] = 0
    dp[i][c] = dp[i-1][c]                                  if w[i] > c
    dp[i][c] = max(dp[i-1][c], v[i] + dp[i-1][c - w[i]])   otherwise

Time O(n * W), space O(n * W) for the full table (needed to recover WHICH
parcels were chosen).  `knapsack_value_only` uses a single row, O(W) space.
"""

from itertools import combinations


def knapsack_dp(parcels, capacity):
    """Optimal 0/1 knapsack.

    Returns (chosen_parcels, best_value, table).  `table` is the full DP
    table so it can be printed as evidence for the report.
    """
    n = len(parcels)
    table = [[0] * (capacity + 1) for _ in range(n + 1)]

    for i in range(1, n + 1):
        w = parcels[i - 1].weight
        v = parcels[i - 1].value
        prev = table[i - 1]
        row = table[i]
        for c in range(capacity + 1):
            skip = prev[c]
            if w <= c:
                take = v + prev[c - w]
                row[c] = take if take > skip else skip
            else:
                row[c] = skip

    # Walk back from dp[n][W]: if the value changed from the row above,
    # parcel i was taken, so subtract its weight and continue.
    chosen = []
    c = capacity
    for i in range(n, 0, -1):
        if table[i][c] != table[i - 1][c]:
            chosen.append(parcels[i - 1])
            c -= parcels[i - 1].weight
    chosen.reverse()   # keep the input (deadline) order
    return chosen, table[n][capacity], table


def knapsack_value_only(parcels, capacity):
    """Space-optimised DP: one row, iterate capacity downwards. O(W) space."""
    best = [0] * (capacity + 1)
    for p in parcels:
        for c in range(capacity, p.weight - 1, -1):
            candidate = best[c - p.weight] + p.value
            if candidate > best[c]:
                best[c] = candidate
    return best[capacity]


def knapsack_greedy(parcels, capacity):
    """Greedy by value/weight ratio. O(n log n), fast but NOT always optimal.

    Used only to show why DP is needed for the 0/1 problem.
    """
    order = sorted(parcels, key=lambda p: p.value / p.weight, reverse=True)
    chosen, load, value = [], 0, 0
    for p in order:
        if load + p.weight <= capacity:
            chosen.append(p)
            load += p.weight
            value += p.value
    return chosen, value


def knapsack_brute_force(parcels, capacity):
    """Try all 2^n subsets. Only for checking DP on small inputs (n <= 20)."""
    best_value, best_set = 0, []
    for r in range(len(parcels) + 1):
        for subset in combinations(parcels, r):
            if sum(p.weight for p in subset) <= capacity:
                value = sum(p.value for p in subset)
                if value > best_value:
                    best_value, best_set = value, list(subset)
    return best_set, best_value


def format_table(parcels, table, capacity, max_cols=16):
    """Render the DP table as text (columns sampled if capacity is large)."""
    if capacity + 1 <= max_cols:
        cols = list(range(capacity + 1))
    else:
        step = max(1, capacity // (max_cols - 1))
        cols = list(range(0, capacity + 1, step))
        if cols[-1] != capacity:
            cols.append(capacity)
    head = "item (w,v)      | " + " ".join(f"{c:>3}" for c in cols)
    lines = [head, "-" * len(head)]
    lines.append(f"{'0: none':<15} | " + " ".join(f"{table[0][c]:>3}" for c in cols))
    for i, p in enumerate(parcels, start=1):
        label = f"{i}: {p.parcel_id} ({p.weight},{p.value})"
        lines.append(f"{label:<15} | " + " ".join(f"{table[i][c]:>3}" for c in cols))
    return "\n".join(lines)
