# Mini-Courier Planner — Capstone Report

| | |
|---|---|
| **University** | K.R. Mangalam University, Gurugram |
| **Course** | Design & Analysis of Algorithms (ETCCDA302) |
| **Programme** | B.Tech CSE & Specializations |
| **Faculty** | Dr. Shweta Agarwal |
| **Student name** | _________________________ |
| **Roll number** | _________________________ |
| **Language** | Python 3 (standard library; `matplotlib` for charts only) |

**How to run:** see [README.md](README.md). In short:

```bash
pip install -r requirements.txt
python main.py
```

---

## Contents
1. [Phase 1: Courier problem design and planning](#phase-1--courier-problem-design-and-planning-20)
2. [Phase 2: Package prioritisation and box filling](#phase-2--package-prioritisation-and-box-filling-20)
3. [Phase 3: Route maker and graph processing](#phase-3--route-maker-and-graph-processing-20)
4. [Phase 4: Performance testing and optimisation](#phase-4--performance-testing-and-optimisation-20)
5. [Phase 5: Final report and demonstration](#phase-5--final-report-and-demonstration-20)

---

## Phase 1 — Courier problem design and planning (20)

### 1.1 Problem

A courier company has one depot and a list of parcels for customers around the city. Each van can carry only a limited weight. Some parcels are urgent, and some customers are far away. For every trip the planner must answer three questions:

1. **Which parcels matter most right now?** Parcels due soon and high-priority parcels come first.
2. **Which parcels fit in the van?** Load the most valuable set without going over the weight limit.
3. **In what order should the van visit the stops, and by which roads?** Keep the route as short as possible.

These questions match one algorithm family each. The planner joins them into one pipeline.

### 1.2 Data design

**Parcel** (`courier/models.py`)

| Attribute | Type | Example | Why it is needed |
|---|---|---|---|
| `parcel_id` | string | `P05` | unique id |
| `destination` | node id | `A` | where it goes (a node of the graph) |
| `weight` | integer kg | `4` | knapsack weight (DP needs whole numbers) |
| `deadline` | minutes after start | `75` (= 10:15) | sorting key and on-time check |
| `priority` | 1 / 2 / 3 | `1` = HIGH | sorting tie-break and knapsack value |
| `value` | computed | `28` | knapsack value (see below) |

**Parcel value** (what the knapsack maximises):

```
value = priority_weight + 2 × max(0, 10 − hours_until_deadline)
priority_weight: HIGH = 10, MEDIUM = 5, LOW = 2
```

A HIGH parcel due within the hour is worth 30. A LOW parcel due in 10 hours or more is worth 2. So the DP prefers urgent and important parcels, but it still has to balance them against their weight.

**Delivery point / location**: `node_id, name, x, y`. The coordinates (km) are used only to draw the map and to form zones. Distances always come from the roads.

**Graph format**: an undirected weighted graph stored as an **adjacency list** `{node: [(neighbour, km), ...]}`.
- Road networks are sparse (E ≈ 2V here), so an adjacency list needs O(V + E) memory instead of O(V²) for a matrix.
- Dijkstra visits each node's neighbours exactly once, and an adjacency list makes that fast.

**Input files** (CSV, so they can be edited in Excel):

```
data/<name>/locations.csv   node_id,name,x,y        (first row = depot)
data/<name>/roads.csv       from,to,km
data/<name>/parcels.csv     parcel_id,destination,weight_kg,deadline,priority
```

### 1.3 Algorithm selection

| Sub-problem | Chosen algorithm | Why this one | Alternatives compared |
|---|---|---|---|
| Order parcels by urgency | **Merge sort** on key (deadline, priority, id) | O(n log n) in every case and **stable**, so equal keys keep their input order | quick sort, heap sort, insertion sort, Python `sorted()` |
| Choose parcels for one trip | **0/1 knapsack, dynamic programming** | gives the **optimal** load. A parcel cannot be split, so greedy is not safe | greedy by value/weight, brute force 2ⁿ |
| Shortest road between two points | **Dijkstra with a binary heap** | all road lengths are ≥ 0, and O((V+E) log V) suits sparse graphs | Dijkstra with an array, O(V²) |
| Order of stops | **Nearest-neighbour TSP** (approximation) + **2-opt** | TSP is NP-hard. NN runs in O(k²), and 2-opt removes crossings | brute force O(k!) for k ≤ 9 |
| Several vans | **Greedy list scheduling**: the next trip goes to the van that is free first | simple approximation for parallel machines | — |

### 1.4 How the parts work together

```mermaid
flowchart LR
    A[parcels.csv] --> S[1 Merge sort<br/>deadline, priority]
    S --> Q[(waiting queue)]
    Q --> K[2 0/1 knapsack DP<br/>van capacity W]
    K --> L[parcels for this trip]
    M[locations.csv + roads.csv] --> G[road graph<br/>adjacency list]
    L --> D[3 Dijkstra from depot<br/>and every stop]
    G --> D
    D --> X[distance matrix<br/>between stops]
    X --> T[4 Nearest-neighbour TSP<br/>+ 2-opt]
    T --> R[5 expand legs into roads<br/>km, arrival times]
    R --> O[trip plan]
    Q -. remaining parcels .-> K
```

Step by step (`courier/planner.py`):

1. **Sort** all parcels with merge sort: earliest deadline first, then HIGH before LOW.
2. Remove parcels heavier than the van and report them as "too heavy".
3. **While** parcels are waiting:
   1. Run the **knapsack DP** on the waiting parcels with capacity W and load the optimal set.
   2. Collect their destinations, plus the depot, as the stops.
   3. Run **Dijkstra** from each stop. This gives a k × k distance matrix and the real road path for every pair.
   4. Build a tour with **nearest neighbour**, then shorten it with **2-opt**.
   5. Replace each leg with its Dijkstra road path. Add up the km and compute arrival times (speed 30 km/h, 5 min per stop).
   6. Give the trip to the van that is free earliest.
4. Print and save the plan. Draw the route map and the runtime chart.

### 1.5 Complexity summary

| Step | Time | Space |
|---|---|---|
| Merge sort | O(n log n) | O(n) |
| Knapsack DP (one trip) | O(n · W) | O(n · W) for the table (O(W) if only the value is needed) |
| Dijkstra (one source, heap) | O((V + E) log V) | O(V) |
| Distance matrix for k stops | O(k (V + E) log V) | O(k²) |
| Nearest neighbour | O(k²) | O(k) |
| 2-opt (one pass) | O(k²) | O(k) |
| **Whole plan with T trips** | **O(n log n + T·(n·W + k(V+E) log V + k²))** | O(n·W + k² + V) |

Here n is the number of parcels, W the van capacity in kg, V and E the nodes and roads, k the stops on a trip, and T the number of trips.

---

## Phase 2 — Package prioritisation and box filling (20)

Dataset: `data/small`, with 8 delivery points in Gurugram, 15 roads, 12 parcels (77 kg in total) and one 30 kg van.

```bash
python main.py plan --data data/small --capacity 30
```

### 2.1 Sorted parcels (merge sort)

| # | Parcel | To | Kg | Deadline | Priority | Value |
|---|---|---|---|---|---|---|
| 1 | P05 | A | 4 | 10:15 | HIGH | 28 |
| 2 | P01 | B | 8 | 10:30 | HIGH | 28 |
| 3 | P10 | H | 9 | 10:30 | MEDIUM | 23 |
| 4 | P03 | C | 12 | 10:45 | HIGH | 28 |
| 5 | P02 | G | 5 | 11:00 | MEDIUM | 21 |
| 6 | P08 | I | 7 | 11:15 | MEDIUM | 21 |
| 7 | P06 | E | 10 | 11:30 | MEDIUM | 21 |
| 8 | P12 | F | 5 | 11:45 | MEDIUM | 21 |
| 9 | P09 | B | 2 | 12:00 | LOW | 16 |
| 10 | P04 | H | 6 | 12:30 | LOW | 16 |
| 11 | P07 | F | 3 | 13:00 | LOW | 14 |
| 12 | P11 | G | 6 | 14:00 | HIGH | 20 |

P01 and P10 are both due at 10:30. P01 comes first because it is HIGH priority. This is the second part of the sort key.

**Why merge sort:** it is guaranteed O(n log n) and stable. In the benchmark (Phase 4), randomised quick sort was about 15% faster in Python, but its worst case is O(n²) and it is not stable. Insertion sort is O(n²) and becomes unusable beyond a few thousand parcels. The planner lets you choose with `--sort quick|heap|insertion`, and the tests check that all four give the same order.

Merge sort trace (`python main.py trace sort`):

![merge sort trace](screenshots/05_trace_merge_sort.png)

### 2.2 DP table for trip 1

`dp[i][c]` is the best value using the first *i* parcels with *c* kg of space. Columns are shown every 2 kg. The full 13 × 31 table is in `outputs/small/dp_table.txt`.

```
item (w,v)      |   0   2   4   6   8  10  12  14  16  18  20  22  24  26  28  30
---------------------------------------------------------------------------------
0: none         |   0   0   0   0   0   0   0   0   0   0   0   0   0   0   0   0
1: P05 (4,28)   |   0   0  28  28  28  28  28  28  28  28  28  28  28  28  28  28
2: P01 (8,28)   |   0   0  28  28  28  28  56  56  56  56  56  56  56  56  56  56
3: P10 (9,23)   |   0   0  28  28  28  28  56  56  56  56  56  79  79  79  79  79
4: P03 (12,28)  |   0   0  28  28  28  28  56  56  56  56  56  79  84  84  84  84
5: P02 (5,21)   |   0   0  28  28  28  49  56  56  56  77  77  79  84 100 100 105
6: P08 (7,21)   |   0   0  28  28  28  49  56  56  70  77  77  79  98 100 100 105
7: P06 (10,21)  |   0   0  28  28  28  49  56  56  70  77  77  79  98 100 100 105
8: P12 (5,21)   |   0   0  28  28  28  49  56  70  70  77  77  98  98 100 100 119
9: P09 (2,16)   |   0  16  28  44  44  49  65  72  86  86  93  98 114 114 116 119
10: P04 (6,16)  |   0  16  28  44  44  49  65  72  86  86  93 102 114 114 116 130
11: P07 (3,14)  |   0  16  28  44  44  58  65  79  86  86 100 107 114 121 128 130
12: P11 (6,20)  |   0  16  28  44  44  58  65  79  86  86 100 107 114 121 128 134
 Best value dp[n][W] = 134
```

**Backtracking** starts at `dp[12][30] = 134`. If a cell differs from the cell above it, that parcel was taken, so subtract its weight and move up a row. This gives **P05, P01, P02, P12, P09, P11**.

### 2.3 Selected parcels and packing plan

| Trip | Parcels loaded | Load | Value |
|---|---|---|---|
| 1 | P05, P01, P02, P12, P09, P11 | **30 / 30 kg** | 134 |
| 2 | P10, P03, P04, P07 | **30 / 30 kg** | 81 |
| 3 | P08, P06 | 17 / 30 kg | 42 |

Every parcel is loaded exactly once, and no trip exceeds 30 kg (both are checked by the unit tests). The DP left out P10 (9 kg, value 23) and P03 (12 kg, value 28) on trip 1. With 30 kg it was worth more to take several light parcels, such as P11 (6 kg, value 20) and P09 (2 kg, value 16). This is the 0/1 trade-off a greedy "most urgent first" rule cannot see.

**Why not greedy?** The test `test_greedy_never_beats_dp_and_can_lose` uses three items (w=1, v=6), (5, 25), (5, 25) and W = 10. Greedy by ratio takes the ratio-6 item first and ends with 31. DP finds 50. In the benchmark, greedy lost value in 4 of 14 random cases.

Knapsack trace on a textbook example (`python main.py trace knapsack`):

![knapsack trace](screenshots/03_trace_knapsack.png)

---

## Phase 3 — Route maker and graph processing (20)

### 3.1 Graph representation

```
9 nodes, 15 roads (adjacency list)
  HUB  -> A(6 km), B(6.2 km), C(5.5 km), I(8 km), E(12 km)
  A    -> HUB(6 km), G(4 km), F(5 km), B(8.5 km)
  B    -> HUB(6.2 km), A(8.5 km), F(5 km), E(4.5 km)
  C    -> HUB(5.5 km), E(6.5 km), H(5 km), I(4.5 km)
  E    -> HUB(12 km), B(4.5 km), H(5 km), C(6.5 km)
  F    -> A(5 km), B(5 km), G(7 km)
  G    -> A(4 km), F(7 km)
  H    -> E(5 km), C(5 km)
  I    -> HUB(8 km), C(4.5 km)
```

### 3.2 Dijkstra's shortest paths

`python main.py trace dijkstra` prints every *settle* and *relax* step:

![dijkstra trace](screenshots/02_trace_dijkstra.png)

Key observation: there is a direct road HUB–E of **12 km**, but Dijkstra finds **HUB → B → E = 6.2 + 4.5 = 10.7 km** (step 4, "relax B->E: 10.7 < 12 → update"). The old heap entry (12, E) is skipped at the end as stale. This is the "lazy deletion" trick that keeps the heap version simple.

| From HUB to | A | B | C | E | F | G | H | I |
|---|---|---|---|---|---|---|---|---|
| Shortest km | 6 | 6.2 | 5.5 | **10.7** | 11 | 10 | 10.5 | 8 |
| Path | HUB-A | HUB-B | HUB-C | HUB-B-E | HUB-A-F | HUB-A-G | HUB-C-H | HUB-I |

### 3.3 Nearest-neighbour TSP and final route sequence

For each trip, Dijkstra is run from the depot and from each stop. This gives the stop-to-stop distance matrix. Nearest neighbour then always drives to the closest unvisited stop, and 2-opt reverses any section of the tour that makes it shorter.

Trace on all 8 points (`python main.py trace nn`):

![nearest neighbour trace](screenshots/04_trace_nearest_neighbour.png)

**Final routes (small dataset, 30 kg van):**

| Trip | Stop order (TSP) | Roads actually driven (Dijkstra paths) |
|---|---|---|
| 1 | HUB → A → G → F → B → HUB | HUB → A → G → F → B → HUB |
| 2 | HUB → C → H → F → HUB | HUB → C → H → **E → B** → F → **A** → HUB |
| 3 | HUB → I → E → HUB | HUB → I → **C** → E → **B** → HUB |

Bold nodes are pass-through nodes, where Dijkstra's path goes through a point with no delivery.

### 3.4 Route-length calculation

| Trip | Legs (km) | Total |
|---|---|---|
| 1 | HUB→A 6.0 + A→G 4.0 + G→F 7.0 + F→B 5.0 + B→HUB 6.2 | **28.2 km** |
| 2 | HUB→C 5.5 + C→H 5.0 + H→F 14.5 (H-E-B-F = 5 + 4.5 + 5) + F→HUB 11.0 (F-A-HUB) | **36.0 km** |
| 3 | HUB→I 8.0 + I→E 11.0 (I-C-E = 4.5 + 6.5) + E→HUB 10.7 (E-B-HUB) | **29.7 km** |
| | **All trips** | **93.9 km** |

Arrival times use 30 km/h and 5 minutes per stop. For example, trip 1 reaches A at 09:12 (6 km = 12 min) and G at 09:25 (12 min + 5 min stop + 8 min).

![route map](outputs/small/route_map.png)

**Result:** 3 trips, 93.9 km, 9 of 12 parcels on time. P10, P08 and P06 are late because one van has to do all three trips one after another. With **2 vans** (`--vans 2`) all 12 parcels are on time, with the same 93.9 km.

---

## Phase 4 — Performance testing and optimisation (20)

### 4.1 Test datasets

| Dataset | Points | Roads | Parcels | How it was made |
|---|---|---|---|---|
| `data/small` | 8 + depot | 15 | 12 | by hand (easy to trace) |
| `data/medium` | 30 + depot | 62 | 80 | `generate --points 30 --parcels 80 --seed 7` |
| `data/large` | 150 + depot | 281 | 600 | `generate --points 150 --parcels 600 --seed 21` |
| benchmark | up to 4,000 nodes / 20,000 parcels | | | generated inside `benchmark.py` |

The generator places points at random in a 20 × 20 km city. It joins each point to its 3 nearest neighbours (road length = straight distance × 1.25) and adds roads until every point can be reached. A fixed seed means the same data every time.

### 4.2 Correctness test cases (`python main.py test`, 21 tests, all pass)

| Area | Test | What it proves |
|---|---|---|
| Sorting | all 4 sorts = Python `sorted()` on empty, 1 item, duplicates, sorted, reversed and random lists | correct on edge cases |
| Sorting | merge sort keeps equal keys in input order | stability |
| Sorting | input list unchanged | no side effects |
| Knapsack | DP value = brute force on 100 random cases (n ≤ 12, W = 0, 7, 20, 45) | optimal |
| Knapsack | chosen items add up to the DP value and fit W | backtracking is right |
| Knapsack | O(W) single-row DP gives the same value | space optimisation is right |
| Knapsack | greedy ≤ DP, with a case where greedy loses | why DP is needed |
| Knapsack | parcel heavier than the van → nothing chosen | edge case |
| Dijkstra | HUB→E = 10.7 via B (not the 12 km direct road) | known answer |
| Dijkstra | heap version = array version on 3 graphs × 3 sources | two implementations agree |
| Dijkstra | sum of edges on the rebuilt path = distance | path rebuilding |
| Dijkstra | unreachable node = ∞, negative road rejected | edge cases |
| TSP | tour starts and ends at the depot and visits every stop once | valid tour |
| TSP | 2-opt never longer than NN; brute force never longer than 2-opt | improvement + optimum |
| Planner | every parcel planned exactly once, load ≤ W, km = sum of legs | whole pipeline |
| Planner | 12 combinations of capacity × vans × zones, with a 500 kg parcel | settings + "too heavy" |
| Input | unknown destination, zero/decimal weight, bad time, bad priority, duplicate id, negative road | clear error messages |
| Traces | every trace function returns the same result as the real algorithm | the viva traces are trustworthy |

![tests](screenshots/07_unit_tests.png)

### 4.3 Runtime of major steps

Full tables: [outputs/benchmark/benchmark_results.md](outputs/benchmark/benchmark_results.md). Times are the best of 3 runs on a cloud Linux container with Python 3.13. Exact numbers change a little on every run and machine, but the growth patterns stay the same.

**Sorting** (log scale):

![sorting](outputs/benchmark/sorting.png)

| n | merge | quick | heap | insertion |
|---|---|---|---|---|
| 1,000 | 3.2 ms | 2.3 ms | 4.3 ms | 27.8 ms |
| 2,000 | 4.9 ms | 4.6 ms | 7.4 ms | 119.6 ms |
| 20,000 | 69.6 ms | 59.2 ms | 105.9 ms | (too slow) |

Doubling n roughly doubles merge, quick and heap sort (n log n). It **quadruples** insertion sort (n²): 27.8 → 119.6 ms. Heap sort is slowest of the three because sift-down jumps around memory and makes more key calls.

**Knapsack**: time grows linearly with n for a fixed W, and it is about 3.5–4× higher for W = 200 than for W = 50, as O(n·W) predicts. Brute force doubles with every extra parcel.

![knapsack](outputs/benchmark/knapsack.png)
![knapsack vs brute force](outputs/benchmark/knapsack_vs_brute.png)

| n | DP | brute force 2ⁿ | same answer |
|---|---|---|---|
| 10 | 0.03 ms | 0.5 ms | yes |
| 14 | 0.04 ms | 8.8 ms | yes |
| 18 | 0.06 ms | 138 ms | yes |

**Dijkstra: heap vs array**

![dijkstra](outputs/benchmark/dijkstra.png)

| V | heap | array |
|---|---|---|
| 501 | 0.3 ms | 3.3 ms |
| 2,001 | 1.6 ms | 53 ms |
| 4,001 | 3.6 ms | 308 ms |

Doubling V multiplies the array version by about 3–6 (V², plus Python overhead), but the heap version by only about 2. At 4,001 nodes the heap is about 80× faster.

**TSP: how good is the approximation?**

| Stops | NN vs optimal | NN + 2-opt vs optimal | brute force | NN |
|---|---|---|---|---|
| 6 | +2.2% | +0.0% | 0.6 ms | 0.003 ms |
| 8 | +7.2% | +0.0% | 44 ms | 0.006 ms |
| 9 | +7.8% | +0.7% | 382 ms | 0.007 ms |

Brute force grows about 9× from 8 to 9 stops (k!), and 20 stops would take years. NN is within 8% of optimal in microseconds. 2-opt brings it to within 1%. On 50–200 stops, 2-opt shortens NN tours by 10–25%.

![tsp gap](outputs/benchmark/tsp_gap.png)

**Comparison of major steps in the full pipeline** (100 kg van):

![pipeline](outputs/benchmark/pipeline_steps.png)

| Parcels | Trips | sort | knapsack | Dijkstra | NN | 2-opt | total |
|---|---|---|---|---|---|---|---|
| 20 | 2 | 0.03 | 0.17 | 0.23 | 0.02 | 0.03 | 0.6 ms |
| 150 | 13 | 0.30 | 4.3 | 6.2 | 0.19 | 0.52 | 12 ms |
| 1,000 | 85 | 2.4 | 171 | 176 | 2.1 | 5.1 | 368 ms |

**Knapsack and Dijkstra dominate**, and both grow faster than the number of parcels:
- The knapsack runs once per trip on *all* waiting parcels, about O(T · n · W).
- Dijkstra runs once per stop on every trip.

Sorting and TSP are negligible.

### 4.4 Optimisations

**Already built in:**

| Optimisation | Effect |
|---|---|
| Heap Dijkstra instead of array | about 80× faster at 4,000 nodes |
| Lazy deletion in the heap (skip stale entries) | no decrease-key needed; simpler code with the same complexity |
| 2-opt after nearest neighbour | up to 25% shorter routes on large trips |
| Several vans with greedy scheduling | small dataset: late parcels 3 → 0 with 2 vans |
| **Zone batching** (`--zones N`) | see below |

**Zone batching.** Plain knapsack ignores geography. In the large dataset a single trip had stops all over the city (about 115 km per trip), so most parcels were late. With `--zones N`, the city is cut into N pie slices around the depot. Each trip takes the zone of the most urgent waiting parcel and runs the knapsack only on that zone's parcels.

![zones km](outputs/benchmark/zones_km.png)

| Zones | Trips | Total km | Late parcels | Knapsack time |
|---|---|---|---|---|
| off | 49 | 5,700 | 331 / 600 | 61 ms |
| 4 | 51 | 3,197 | 82 | 17 ms |
| 8 | 53 | 2,728 | 47 | 10 ms |
| 12 | 54 | **2,350 (−59%)** | **22** | 8 ms |
| 16 | 57 | 2,412 | 14 | 7 ms |

Zones also make the knapsack about 8× faster, because each DP sees only one zone's parcels (smaller n). The trade-off: with too many zones, trips are less full, so the trip count rises and km goes up again (16 zones). On the tiny `small` dataset zones do **not** help (98.4 km vs 93.9 km), because there are too few parcels per zone to fill the van. On the medium dataset zones cut 635 → 419 km and late parcels 17 → 1.

**Suggested future improvements:**
1. **Cache Dijkstra results.** The depot's shortest-path tree is recomputed every trip. Computing it once, or using all-pairs shortest paths over the delivery points only, would remove most of the Dijkstra time.
2. **Space-optimised DP when only the value is needed.** `knapsack_value_only` uses O(W) memory instead of O(n·W). Keeping one bit per cell ("taken or not") would still allow backtracking with 1/8 of the memory.
3. **Limit the knapsack input.** Running the DP only on the most urgent m parcels (for example m = 3 × the van's typical load) cuts O(T·n·W) to O(T·m·W).
4. **Deadline-aware routing.** NN and 2-opt minimise km and ignore deadlines (P10 was late on trip 2 even though the stop order was short). A TSP with time windows, or a penalty for lateness inside 2-opt, would fix this.
5. **Better clustering.** Use k-means or road-distance clusters instead of pie slices, and the Christofides algorithm (1.5-approximation) or Or-opt moves for routing.
6. **Real travel times.** Use time-dependent road speeds (traffic) instead of a fixed 30 km/h.

---

## Phase 5 — Final report and demonstration (20)

### 5.1 Demonstration screenshots

All screenshots were made from real runs of the program (`screenshots/`).

**Planning the small dataset** (`python main.py plan --data data/small --capacity 30`):

![plan small](screenshots/01_plan_small.png)

**Large dataset with 15 vans and 12 zones**:

![plan large](screenshots/06_plan_large_zones.png)

![large route map](outputs/large/route_map.png)

**Benchmark run**:

![benchmark](screenshots/08_benchmark.png)

### 5.2 Explanation of the result

For the small city, the planner:
- sorted 12 parcels by deadline and priority (merge sort)
- loaded the van in 3 optimal trips of 30, 30 and 17 kg (knapsack DP)
- found shortest roads that sometimes pass through other points, for example HUB → B → E instead of the 12 km direct road (Dijkstra)
- ordered each trip's stops into a short loop (nearest neighbour + 2-opt)

The full plan is 93.9 km. With one van, 3 parcels are late because trip 3 cannot leave until 12:13. A second van removes all lateness.

The same pipeline plans 600 parcels over 150 points in about 60 ms. Zone batching cuts the distance by 59%.

**Why the algorithms behave differently:**
- **Merge vs insertion sort.** Merge sort halves the problem (log n levels of n work each). Insertion sort may shift every earlier element for each new one (n²).
- **DP vs greedy.** DP tries "take" and "skip" for every capacity and reuses sub-answers. Greedy commits to the best ratio and can waste space it cannot undo.
- **Heap vs array Dijkstra.** The heap finds the next closest node in O(log V). The array scans all V nodes each time.
- **NN vs brute force.** NN makes one locally best choice per step (k² work). Brute force tries all k! orders. NN is not always optimal, because a cheap first step can force an expensive last step.

### 5.3 How the submission meets each phase

| Phase | Required evidence | Where |
|---|---|---|
| 1 | Problem clarity, algorithm selection, data design, route-planning logic | §1.1–1.5, `courier/models.py` |
| 2 | Correct parcel sorting, DP table, selected parcel list, packing plan | §2.1–2.3, `outputs/small/dp_table.txt`, `plan.csv` |
| 3 | Graph representation, shortest-path output, final route sequence, route length | §3.1–3.4, `outputs/*/route_map.png`, `plan.json` |
| 4 | Test cases, runtime charts, correctness evidence, optimisation comments, comparison of steps | §4.1–4.4, `tests/`, `outputs/benchmark/` |
| 5 | Result explanation, documentation, screenshots, demonstration | §5, `README.md`, `screenshots/`, `docs/viva-notes.md` |

### 5.4 Conclusion

The Mini-Courier Planner shows how four classic algorithm families solve different parts of one real problem:
- **sorting** decides urgency
- **dynamic programming** packs the van optimally
- **Dijkstra** finds real road distances
- a **TSP approximation** turns them into a short, practical route

The measurements match the theory: n log n vs n², n·W vs 2ⁿ, (V+E) log V vs V², and k² vs k!. They also show where the time goes, in the repeated knapsack and Dijkstra calls. The zone optimisation shows that a simple approximation (clustering) can matter more than exactness in one step. It cut total distance by more than half on the large dataset.

### 5.5 Originality

All algorithms (sorts, knapsack, Dijkstra, nearest neighbour, 2-opt, brute-force checkers and traces) are implemented from scratch in `courier/`. Only the Python standard library is used for the logic. `heapq` provides the binary heap for Dijkstra, and the array version shows the same algorithm without it. The datasets are made by hand (`small`) or by the project's own seeded generator (`medium`, `large`).
