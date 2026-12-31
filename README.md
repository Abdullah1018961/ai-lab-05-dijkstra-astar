# Lab 05: Dijkstra and A* Search

Shortest paths by hand in Python, used for three problems: the cheapest attack on a network, the spread of malware over time, and road routes in Pakistan.

[![CI](https://github.com/Abdullah1018961/ai-lab-05-dijkstra-astar/actions/workflows/ci.yml/badge.svg)](https://github.com/Abdullah1018961/ai-lab-05-dijkstra-astar/actions/workflows/ci.yml)
![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-4f46e5)
[![License: MIT](https://img.shields.io/badge/license-MIT-0f766e)](LICENSE)

![Three maps of Pakistan showing the route from Wah Cantt to Rajanpur found by Dijkstra, A* with a safe heuristic, and A* with a heuristic that over-estimates](assets/astar_vs_dijkstra_map.png)

A* with a safe heuristic finds the same 675 km route as Dijkstra and looks at fewer cities. With a heuristic that over-estimates, it looks at even fewer cities but returns a route that is 75 km too long.

## Results

### From the lab notebook

These numbers are printed in the saved outputs of [the submitted notebook](notebooks/lab05_dijkstra_astar.ipynb).

| Task | Question | Answer |
|---|---|---|
| 1. Attack paths (18 systems, 35 moves) | Cheapest attack on the Database-Server | 25 h in 4 steps (BFS path: 3 steps, 29 h) |
| | Moves to remove, one per round, until it is unreachable | 6 rounds: 25, 26, 27, 29, 30, 30 h |
| | Best single system to isolate | Employee-Laptop, only 25 h to 27 h |
| 2. Malware spread (30 devices, 35 links) | Database-Server infected | minute 50 |
| | Infected after 30 / 60 / 90 minutes | 4 / 27 / 29 devices |
| | Best device to isolate before the spread | WiFi-AP: 1 device infected instead of 30 |
| 3. Roads (27 cities, 43 roads) | Lahore to Quetta | 915 km, 21 cities expanded by Dijkstra, 10 by A* |
| | Average saving of A* over five trips | 45.9 % fewer cities, same distances |
| | With 2 x haversine (not admissible) | 3 of 5 trips no longer shortest |

![Charts of the notebook results: hardening rounds, infection timeline, and cities expanded by Dijkstra and A*](assets/lab_results.png)

The map from the notebook, Lahore to Quetta on the lab data (blue = expanded, red = route):

![Notebook map: Dijkstra expands 21 cities and A* expands 10 for the same 915 km route](assets/notebook_lahore_quetta.png)

### Measured with this code on 112 cities

`python src/main.py compare` runs every ordered pair of cities in [`pakistan-cities-dataset.csv`](data/pakistan-cities-dataset.csv), 12,432 trips.

| Search | Average cities expanded | Trips not shortest | Worst detour |
|---|---:|---:|---|
| Dijkstra | 57.0 | 0 | none |
| A*, h = 0.563 x haversine | 42.1 | 0 | none |
| A*, h = haversine | 28.8 | 341 (2.7 %) | +75 km, Wah Cantt to Rajanpur |

**Why 0.563?** In the lab data every road was at least as long as the straight line, so haversine was admissible. In this larger file 37 of the 155 roads are *shorter* than the straight line (Hub to Uthal: 50 km by road, about 89 km straight), so plain haversine can over-estimate. Multiplying it by the smallest road / straight-line ratio makes it safe again. The coordinates are approximate, so roads close to the limit could change side, but 16 of the 37 are too short by more than 13 km, about twice the largest coordinate error found (6.3 km).

## How it works

**Dijkstra** always settles the cheapest node that is left, then relaxes its neighbours:

```math
d(v) = \min\big(d(v),\; d(u) + w(u, v)\big)
```

**A\*** uses the same queue, ordered by $f(n) = g(n) + h(n)$: the cost so far plus an estimate of the rest. With $h = 0$ it is Dijkstra. If $h$ never over-estimates (it is *admissible*), the route is still the shortest. Here $h$ is the great-circle distance to the goal:

```math
h(n) = 2R \arcsin\sqrt{\sin^2\tfrac{\Delta\varphi}{2} + \cos\varphi_1 \cos\varphi_2 \sin^2\tfrac{\Delta\lambda}{2}}, \quad R = 6371 \text{ km}
```

```mermaid
flowchart LR
    A[Pop lowest f from heap] --> B{Outdated entry?}
    B -- yes --> A
    B -- no --> C{Goal?}
    C -- yes --> D[Return path]
    C -- no --> E[For each neighbour:<br/>new g = g + road]
    E --> F{Better than best g?}
    F -- yes --> G[Push new g + h]
    F -- no --> A
    G --> A
```

| Task | Graph | Weight | Method |
|---|---|---|---|
| Attack paths | directed, a move does not work backwards | effort in hours | Dijkstra to every node, then remove moves or systems and run again |
| Malware spread | undirected, links work both ways | minutes | Dijkstra gives the infection time, the parent links give the infection tree |
| Road routes | undirected | km | one `search()` function, the heuristic decides between Dijkstra and A* |

The heap, the relaxation step and the path rebuilding are plain Python (`heapq`), no graph library.

## Quick start

```bash
git clone https://github.com/Abdullah1018961/ai-lab-05-dijkstra-astar.git
cd ai-lab-05-dijkstra-astar
pip install -r requirements.txt

python src/main.py                                      # demo of all three tasks, works offline
python src/main.py roads --start Karachi --goal Lahore  # any two of the 112 cities
python src/main.py compare                              # the 12,432-trip table above
python src/make_figures.py                              # redraw the images
```

**Lab data not included.** The five `lab05_*.csv` files of the lab are not in this repository. Without them, `attack --demo` and `malware --demo` use a small graph with made-up numbers, clearly labelled in the output. [`data/README.md`](data/README.md) lists the exact file names and columns; with the files in `data/`, `attack`, `malware` and `roads --lab` run on the real lab data.

## Project structure

```text
src/
  graph_tools.py         Dijkstra, BFS, path rebuilding, graph copies
  attack_paths.py        Task 1: hardening rounds, isolation test
  malware_timeline.py    Task 2: infection times, tree, containment test
  astar_roads.py         Task 3: haversine, search(), admissibility check
  compare_heuristics.py  every trip with Dijkstra and A*
  data_loader.py         CSV reading with clear errors, text tables
  sample_graphs.py       small illustrative graphs for the demo
  lab_notebook.py        reads the printed results from the notebook
  make_figures.py        images in assets/
  main.py                command line
tests/                   pytest suite
data/                    road file, coordinates, description of the lab files
notebooks/               submitted notebook with its saved outputs
report/                  submitted report as PDF
```

The algorithms in `src/` are the notebook code split into modules. New in this repository are the safe heuristic factor and the comparison over all trips.

## Tests

```bash
pip install pytest ruff
ruff check .
pytest -q
```

52 tests pass and 3 are skipped until the lab files are in `data/`. They compare Dijkstra with a brute-force search on 20 random graphs, compare A* with Dijkstra on all 12,432 trips, and recompute lab results (25, 26 and 28 hours, all 30 infection minutes, the 45.9 % saving) from the values printed in the notebook.

## What I learned

- **Fewest steps is not cheapest.** BFS chose a 3-step attack that costs 4 hours more.
- **Direction matters.** Adding every attack move backwards made four systems look 2 hours easier to reach than they are.
- **Fixing one weakness hardly slows an attacker.** Six rounds of hardening raised the effort by 5 hours in total, because another route was always almost as cheap.
- **Isolate the bridge, not the target's neighbour.** Isolating the Build-Server delays the Database-Server infection by only 4 minutes. Isolating the WiFi-AP early stops the spread.
- **Check the heuristic against the data.** A formula that was admissible on the lab roads is not admissible on the larger road file.

**Limitations.** Weights are fixed: no traffic, no defender reacting during an attack. The road distances in the 112-city file are approximate, so its routes are for comparing the algorithms, not for travel. Dijkstra and A* need non-negative weights.

The full written answers are in [the report](report/lab05_dijkstra_astar_report.pdf).

---

**Abdullah Haider** · 2025(S)-CYS-69 · Section B<br>
CYS-241L Artificial Intelligence · Instructor: Hafiz Muhammad Mubashar Imran<br>
Department of Cyber Security, University of Engineering and Technology (UET), Lahore<br>
[All labs](https://github.com/Abdullah1018961/AI_ML_LAB_CYS_69)
