# Viva notes — Mini-Courier Planner

Short answers to the questions the viva instructions list. Every command below runs on the project as it is.

## 1. Explain the working of each algorithm

**Merge sort** (`courier/sorting.py`)
- Split the list in half, sort each half, then merge the two sorted halves by repeatedly taking the smaller front item.
- Taking from the left half on ties (`<=`) is what makes it stable.
- Here the sort key is (deadline, priority, id).

**0/1 knapsack DP** (`courier/knapsack.py`)
- `dp[i][c]` = best value using the first i parcels with c kg of space.
- For each parcel, either skip it (`dp[i-1][c]`) or take it (`v + dp[i-1][c-w]`) if it fits, and keep the larger.
- The answer is `dp[n][W]`. To find which parcels were taken, walk back up the table: wherever a cell differs from the cell above it, that parcel was taken.

**Dijkstra** (`courier/graph.py`)
- Every distance starts at ∞, except the source, which is 0.
- Repeatedly take the closest node that is not settled yet (from a min-heap) and settle it.
- For each neighbour, if `dist[u] + w < dist[v]`, update it ("relax") and push it onto the heap.
- Old heap entries are skipped when popped (lazy deletion).
- `prev[]` stores the previous node on each shortest path, so the path can be rebuilt.

**Nearest neighbour** (`courier/tsp.py`)
- Start at the depot, always drive to the closest unvisited stop, and return to the depot at the end.
- **2-opt:** for every pair of legs (a→b, c→d), if a→c plus b→d is shorter, reverse the section b..c. Repeat until nothing improves.

## 2. Trace an algorithm on a given input

| Ask | Command |
|---|---|
| Merge sort on these numbers | `python main.py trace sort --values 12,5,7,3,9` |
| Knapsack with these items | `python main.py trace knapsack --items 2:3,3:4,4:5,5:6 --capacity 5` (weight:value) |
| Dijkstra from node G | `python main.py trace dijkstra --source G` |
| Dijkstra on another map | `python main.py trace dijkstra --data data/medium` |
| Nearest-neighbour tour | `python main.py trace nn` |

Worked example: `trace knapsack --items 2:3,3:4,4:5,5:6 --capacity 5` gives best value 7, choosing items 1 and 2 (weights 2 + 3).

## 3. Modify the code for a different input

| Change | Where |
|---|---|
| Different van size, speed, start time, number of vans | command-line options: `--capacity 50 --speed 40 --start 08:00 --vans 2` |
| Sort by priority first, then deadline | `parcel_sort_key` in `sorting.py`: return `(p.priority, p.deadline, p.parcel_id)` |
| Make the knapsack value weight-based (deliver the most kg) | `Parcel.value` in `models.py`: `return self.weight` |
| One-way roads | `Graph.add_edge` in `graph.py`: remove the second `append` |
| Weights with decimals | multiply weights by 10 when loading (`data_io.py`) and capacity by 10 |
| Your own city | three CSV files; see README §3 |
| Random new city (unseen dataset) | `python main.py generate --points 25 --parcels 60 --seed 99 --out data/unseen`, then `python main.py plan --data data/unseen` |

## 4. Time and space complexity

| Algorithm | Time | Space |
|---|---|---|
| Insertion sort | O(n²) worst, O(n) best | O(1) |
| Merge sort | O(n log n) always | O(n) |
| Quick sort (random pivot) | O(n log n) expected, O(n²) worst | O(log n) stack |
| Heap sort | O(n log n) | O(1) |
| Knapsack DP | O(n·W) (pseudo-polynomial) | O(n·W), or O(W) for the value only |
| Knapsack brute force | O(2ⁿ · n) | O(n) |
| Dijkstra (heap) | O((V+E) log V) | O(V) |
| Dijkstra (array) | O(V²) | O(V) |
| Nearest neighbour | O(k²) | O(k) |
| 2-opt | O(k²) per pass | O(k) |
| TSP brute force | O(k!) | O(k) |

**Why is knapsack "pseudo-polynomial"?** O(n·W) depends on the *value* of W, not on the number of bits needed to store it. Doubling the number of digits in W makes the table exponentially larger.

## 5. Why one algorithm performs differently from another

- **Insertion vs merge sort:** at 2,000 parcels, 120 ms vs 5 ms. n² vs n log n.
- **Quick vs merge sort in Python:** quick sort is about 15% faster here (simple list building, no merge loop), but it has an O(n²) worst case and is not stable.
- **DP vs greedy knapsack:** greedy is 20× faster but can lose value. With items (1, 6), (5, 25), (5, 25) and W = 10, greedy gets 31 and DP gets 50.
- **Heap vs array Dijkstra:** about 80× apart at 4,000 nodes. The heap finds the minimum in log V; the array scans all V nodes.
- **NN vs brute force TSP:** NN is 0–8% worse but takes microseconds; brute force at 9 stops already takes 0.4 s.

## 6. Identify and correct errors

Ways to see the program catch errors:
- Every bad input gives a clear message: unknown destination, zero or decimal weight, bad time, bad priority, duplicate id, negative road.
- `python main.py test` runs 21 checks. Break something to see it fail, for example change `<=` to `<` in `_merge`. The stability test then fails.

Bugs examiners often plant, and how to spot each:

| Bug | Symptom |
|---|---|
| Knapsack inner loop goes up to `capacity` with a single row (`knapsack_value_only`) | the same item gets reused (unbounded knapsack); the value is too high |
| Dijkstra without the `if d > dist[u]: continue` line | still correct, but slower (stale entries are processed) |
| Dijkstra with a negative edge | wrong distances; this is why `add_edge` rejects negative lengths |
| NN missing the final `tour.append(start)` | route length misses the return leg |
| Backtracking compares `table[i][c] != table[i][c-1]` | wrong parcels chosen; the test catches it |

## 7. Likely questions

1. **Why DP for packing, not greedy?** Parcels cannot be split (0/1). Greedy is only optimal for the fractional knapsack.
2. **Why not use DP for the TSP too?** Held–Karp is O(k² 2^k). That is fine for k ≤ 15 but too slow for 50+ stops, and nearest neighbour + 2-opt is within 1% on small cases.
3. **Why not Bellman–Ford or Floyd–Warshall?** Road lengths are never negative, so Dijkstra is enough and faster. Floyd–Warshall is O(V³) over all nodes, even though we need only k sources.
4. **What does the heap store?** (distance, node) pairs. `heapq` is a min-heap, so it always pops the smallest distance.
5. **Is nearest neighbour ever optimal?** Sometimes, but not guaranteed. On metric graphs its tour can be up to O(log k) times the optimum.
6. **Where does most time go?** In repeated knapsack runs (once per trip on all waiting parcels) and Dijkstra runs (once per stop). Zones reduce both.
7. **Why were parcels late in the small dataset?** One van does 3 trips one after another. With `--vans 2`, all parcels are on time.
8. **What do zones do?** They cut the city into pie slices so a trip stays in one area. On 600 parcels they cut distance by 59% and late parcels from 331 to 22.
