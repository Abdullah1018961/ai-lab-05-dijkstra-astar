"""Command line for Lab 05.

python src/main.py                      illustrative graphs + 112-city road map (offline)
python src/main.py attack [--demo]      Task 1
python src/main.py malware [--demo]     Task 2
python src/main.py roads --start Lahore --goal Quetta [--lab]     Task 3
python src/main.py compare              Dijkstra vs A* on every pair of cities
"""

import argparse
import sys
from pathlib import Path

import astar_roads as ar
import attack_paths as ap
import malware_timeline as mt
from compare_heuristics import compare_all_trips
from data_loader import (
    CITIES_CSV,
    CITY_COORDS_CSV,
    COORDS_CSV,
    DATA_DIR,
    ROADS_CSV,
    MissingDataError,
    format_table,
)
from graph_tools import bfs_path, dijkstra_all, get_path, path_cost
from sample_graphs import LABEL, SAMPLE_ATTACK, SAMPLE_NETWORK


def arrow(path: list[str] | None) -> str:
    """A path as text."""
    return " -> ".join(path) if path else "no route"


def run_attack(folder: Path, demo: bool) -> None:
    """Task 1: cheapest attack paths, BFS comparison, hardening and isolation."""
    print("\n=== Task 1: attack paths (directed graph, hours) ===")
    if demo:
        print(LABEL)
        attack, start, target = SAMPLE_ATTACK, "Outside", "Database"
    else:
        attack, start, target = ap.load_attack_graph(folder), "Internet", "Database-Server"
    print(f"Systems: {len(attack)}  Moves: {sum(len(v) for v in attack.values())}\n")
    order: list[str] = []
    dist, parent = dijkstra_all(attack, start, order=order)
    rows = [[s, dist[s], arrow(get_path(parent, s))] for s in order]
    print(format_table(["System", "Effort", "Cheapest path"], rows))

    if target not in dist:
        print(f"\n{target} cannot be reached from {start}.")
        return
    fewest = bfs_path(attack, start, target)
    print(f"\nBFS path     : {arrow(fewest)} ({path_cost(attack, fewest)} h)")
    print(f"Dijkstra path: {arrow(get_path(parent, target))} ({dist[target]} h)\n")

    rounds = ap.harden(attack, start, target)
    rows = [
        [i, r["effort"], "{} -> {} ({} h)".format(*r["removed"])] for i, r in enumerate(rounds, 1)
    ]
    print(format_table(["Round", "Effort", "Move removed"], rows))
    print(f"{target} is unreachable after {len(rounds)} rounds\n")

    rows = [[s, "unreachable" if e is None else e, lost]
            for s, e, lost in ap.isolation_test(attack, start, target)]
    print(format_table(["Isolated system", f"New effort to {target}", "Others cut off"], rows))


def run_malware(folder: Path, demo: bool) -> None:
    """Task 2: infection timeline, infection tree and containment test."""
    print("\n=== Task 2: malware timeline (undirected graph, minutes) ===")
    if demo:
        print(LABEL)
        net, start, target = SAMPLE_NETWORK, "Guest", "Database"
    else:
        (net, names), start, target = mt.load_network(folder), "N28", "N08"
        print(f"Start: {start} {names[start]}  Target: {target} {names[target]}")
    print(f"Devices: {len(net)}  Links: {sum(len(v) for v in net.values()) // 2}\n")
    dist, parent = dijkstra_all(net, start)
    print("\n".join(mt.tree_lines(mt.infection_tree(dist, parent), dist, start)))
    for minutes in (30, 60, 90):
        print(f"Infected within {minutes} min: {len(mt.infected_within(net, start, minutes))}")
    print()
    rows = [[x, n, "never" if t is None else t]
            for x, n, t in mt.containment_test(net, start, target)]
    print(format_table(["Isolated", "Devices infected", f"{target} infected at"], rows))


def load_road_data(folder: Path, lab: bool) -> tuple[ar.Graph, ar.Coordinates]:
    """The lab road files with --lab, otherwise the 112-city file in data/."""
    roads_file, coords_file = (ROADS_CSV, COORDS_CSV) if lab else (CITIES_CSV, CITY_COORDS_CSV)
    return ar.load_roads(folder, roads_file), ar.load_coordinates(folder, coords_file)


def run_roads(folder: Path, lab: bool, start: str, goal: str) -> None:
    """Task 3: Dijkstra against A* on one trip, with the admissibility check first."""
    print("\n=== Task 3: road routes with A* (km) ===")
    roads, coords = load_road_data(folder, lab)
    for city in (start, goal):
        if city not in roads:
            raise ValueError(f"Unknown city: {city}. Known cities: {', '.join(sorted(roads))}")
    plain = ar.make_haversine(coords)
    bad = ar.too_short_roads(roads, plain)
    k = ar.safe_scale(roads, plain)
    print(f"Cities: {len(roads)}  Roads: {len(ar.road_list(roads))}")
    print(f"Roads shorter than the straight line: {len(bad)}  ->  safe factor k = {k:.3f}\n")
    trials = [("Dijkstra (h = 0)", ar.h_zero)]
    if k < 1:
        trials.append(("A* (h = k x haversine, admissible)", ar.make_haversine(coords, k)))
        trials.append(("A* (h = haversine, NOT admissible here)", plain))
    else:
        trials.append(("A* (h = haversine, admissible)", plain))
        trials.append(("A* (h = 2 x haversine, NOT admissible)", ar.make_haversine(coords, 2)))
    rows = []
    for name, h in trials:
        path, km, n = ar.search(roads, start, goal, h)
        rows.append([name, "-" if km is None else f"{km:.0f}", n, arrow(path)])
    print(format_table(["Search", "km", "Expanded", f"Route {start} -> {goal}"], rows))


def run_compare(folder: Path) -> None:
    """Every ordered pair of cities in the 112-city file."""
    roads, coords = load_road_data(folder, lab=False)
    plain = ar.make_haversine(coords)
    k = ar.safe_scale(roads, plain)
    safe_name = f"A*, h = {k:.3f} x haversine"
    stats = compare_all_trips(
        roads, {safe_name: ar.make_haversine(coords, k), "A*, h = haversine": plain}
    )
    rows = []
    for name, s in stats.items():
        extra, a, b = s["worst"]
        worst = f"+{extra:.0f} km ({a} -> {b})" if s["wrong"] else "-"
        rows.append([name, s["trips"], f"{s['expanded']:.1f}", s["wrong"], worst])
    headers = ["Search", "Trips", "Avg. cities expanded", "Not shortest", "Worst detour"]
    print(format_table(headers, rows))


def main(argv: list[str] | None = None) -> int:
    """Parse the arguments and run one task."""
    parser = argparse.ArgumentParser(description="Lab 05: Dijkstra and A*")
    parser.add_argument("--data-dir", type=Path, default=DATA_DIR, help="folder with the CSVs")
    sub = parser.add_subparsers(dest="task")
    for task in ("attack", "malware"):
        p = sub.add_parser(task)
        p.add_argument("--demo", action="store_true", help="use the small illustrative graph")
    p = sub.add_parser("roads")
    p.add_argument("--lab", action="store_true", help="use the lab road and coordinate files")
    p.add_argument("--start", default="Lahore")
    p.add_argument("--goal", default="Quetta")
    sub.add_parser("compare")
    args = parser.parse_args(argv)
    try:
        if args.task == "attack":
            run_attack(args.data_dir, args.demo)
        elif args.task == "malware":
            run_malware(args.data_dir, args.demo)
        elif args.task == "roads":
            run_roads(args.data_dir, args.lab, args.start, args.goal)
        elif args.task == "compare":
            run_compare(args.data_dir)
        else:
            run_attack(args.data_dir, demo=True)
            run_malware(args.data_dir, demo=True)
            run_roads(args.data_dir, False, "Lahore", "Quetta")
    except (MissingDataError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
