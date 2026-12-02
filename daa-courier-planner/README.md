# Mini-Courier Planner

**DAA Capstone Assignment (ETCCDA302).** Given a list of parcels and a city map of delivery points, this Python program decides:

1. **which parcels are most urgent** (sorting: merge sort, compared with quick, heap and insertion sort)
2. **which parcels go in the van on each trip** (0/1 knapsack, dynamic programming)
3. **the shortest road between any two stops** (Dijkstra's algorithm, heap and array versions)
4. **the order in which to visit the stops** (nearest-neighbour TSP approximation, improved with 2-opt)

It also **times each step** on small and large inputs and draws runtime charts.

📄 **Full report:** [REPORT.md](REPORT.md) (Phases 1–5, with screenshots and charts) · 🎤 **Viva prep:** [docs/viva-notes.md](docs/viva-notes.md) · 📝 **Word version:** [docs/Capstone_Report_Mini_Courier_Planner.docx](docs/Capstone_Report_Mini_Courier_Planner.docx)

![route map](outputs/small/route_map.png)

---

## 1. Setup (one time)

You need **Python 3.8 or newer**. The planner itself uses only the standard library; `matplotlib` is only needed for the PNG charts.

```bash
cd daa-courier-planner
pip install -r requirements.txt
```

If `matplotlib` is not installed, everything still runs; the program just skips the PNG charts.

## 2. Run it

The easiest way is the menu:

```bash
python main.py
```

```
=== Mini-Courier Planner ===
 1  Plan the SMALL sample  (8 points, 12 parcels)
 2  Plan the MEDIUM sample (30 points, 80 parcels)
 3  Plan the LARGE sample  (150 points, 600 parcels)
 4  Plan my own dataset folder
 5  Generate a random dataset
 6  Trace an algorithm step by step
 7  Run the benchmark (quick)
 8  Run the tests
 0  Exit
```

Or run the commands directly:

| What | Command |
|---|---|
| Plan the small sample | `python main.py plan --data data/small --capacity 30` |
| Same, with 2 vans | `python main.py plan --data data/small --capacity 30 --vans 2` |
| Medium sample | `python main.py plan --data data/medium --capacity 100 --vans 3 --zones 4` |
| Large sample | `python main.py plan --data data/large --capacity 100 --vans 15 --zones 12` |
| Make a new random city | `python main.py generate --points 40 --parcels 120 --seed 5 --out data/my_city` |
| Plan it | `python main.py plan --data data/my_city --capacity 60` |
| Trace Dijkstra on the small map | `python main.py trace dijkstra` |
| Trace Dijkstra from another node | `python main.py trace dijkstra --source G` |
| Trace knapsack on your own items | `python main.py trace knapsack --items 2:3,3:4,4:5,5:6 --capacity 5` |
| Trace merge sort on your numbers | `python main.py trace sort --values 9,4,7,1,8` |
| Trace nearest-neighbour tour | `python main.py trace nn` |
| Run all unit tests | `python main.py test` |
| Full benchmark + charts (about 20 s) | `python main.py benchmark` |
| Quick benchmark (about 10 s) | `python main.py benchmark --quick` |

`python main.py plan -h` lists every option:

| Option | Meaning | Default |
|---|---|---|
| `--data` | dataset folder | `data/small` |
| `--capacity` | van capacity in kg | 30 |
| `--vans` | vans working at the same time | 1 |
| `--zones` | split the city into N zones so each trip stays in one area (optimisation) | off |
| `--speed` | average speed in km/h | 30 |
| `--service` | minutes spent at each stop | 5 |
| `--start` | start time `HH:MM` | 09:00 |
| `--trips` | stop after N trips (0 = plan everything) | 0 |
| `--sort` | `merge`, `quick`, `heap` or `insertion` | merge |
| `--no-2opt` | skip the 2-opt improvement | |
| `--array-dijkstra` | use the O(V²) Dijkstra | |
| `--out` | output folder | `outputs/<dataset>` |

### What you get

Each `plan` run prints the full plan and saves these files to `outputs/<dataset>/`:

| File | Contents |
|---|---|
| `plan.txt` | everything printed on screen |
| `plan.csv` | one row per parcel: trip, van, stop number, ETA, on time or late |
| `plan.json` | trips, loaded parcels, stop order, road path, km, step runtimes |
| `dp_table.txt` | the complete knapsack DP table for trip 1 |
| `route_map.png` | map of every trip |
| `step_runtime.png` | how long each algorithm step took |

## 3. Use your own data

Create a folder with three CSV files (see `data/small/` for an example):

**`locations.csv`**: the first row is the depot. `x` and `y` are in km and are used only for drawing the map and for zones.
```
node_id,name,x,y
HUB,Courier Hub (Depot),10,10
A,Sector 14 Market,6,13
```

**`roads.csv`**: two-way roads with their length in km.
```
from,to,km
HUB,A,6.0
```

**`parcels.csv`**: `weight_kg` is a whole number. `deadline` is a clock time. `priority` is HIGH, MEDIUM or LOW.
```
parcel_id,destination,weight_kg,deadline,priority
P01,A,8,10:30,HIGH
```

Then run `python main.py plan --data path/to/folder --capacity 40`. Bad input gives a clear message, for example `Input error: Parcel P07: unknown destination 'Z'`.

## 4. Folder guide

```
daa-courier-planner/
├── main.py                 command line + menu
├── courier/
│   ├── models.py           Parcel, Location, Trip; parcel value formula
│   ├── sorting.py          merge / quick / heap / insertion sort        (Phase 2)
│   ├── knapsack.py         0/1 knapsack DP, greedy, brute force          (Phase 2)
│   ├── graph.py            adjacency list, Dijkstra (heap + array)       (Phase 3)
│   ├── tsp.py              nearest neighbour, 2-opt, brute force         (Phase 3)
│   ├── planner.py          the full pipeline, vans and zones             (Phases 2-3)
│   ├── benchmark.py        timing on growing inputs + charts             (Phase 4)
│   ├── trace.py            step-by-step traces for the viva
│   ├── report.py           text and CSV output
│   ├── visualize.py        route map and charts
│   └── data_io.py          CSV loading, validation, random generator
├── data/                   small (hand-made), medium, large (generated)
├── tests/                  21 unit tests
├── outputs/                saved plans + benchmark charts and tables
├── screenshots/            terminal screenshots of real runs
├── docs/viva-notes.md      likely viva questions with answers
└── REPORT.md               the capstone report (Phases 1-5)
```

## 5. Headline results

| | Result |
|---|---|
| Correctness | 21 unit tests pass. DP matches brute force on 100 random cases; heap Dijkstra matches array Dijkstra on every node |
| Sorting 20,000 parcels | merge 70 ms, quick 59 ms, heap 106 ms (insertion already takes 120 ms at 2,000) |
| Dijkstra, 4,001 nodes | heap about 4 ms vs array about 300 ms (roughly 80× faster) |
| Nearest-neighbour TSP | 1–8% longer than the true optimum; with 2-opt 0–0.7% |
| Zone optimisation (600 parcels) | total distance 5,700 → 2,350 km (−59%), late parcels 331 → 22 |

Exact numbers vary a little from machine to machine. See [outputs/benchmark/benchmark_results.md](outputs/benchmark/benchmark_results.md).
