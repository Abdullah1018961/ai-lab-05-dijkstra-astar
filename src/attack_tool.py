"""Attack-path tool: load a network from a CSV, show the cheapest attack and what to cut.

python src/attack_tool.py data/example_network.csv --start Internet --target Database

CSV columns: from, to, effort_hours, technique (needed), attack_id, cut_cost (optional).
"""

import argparse
import csv
import math
import sys
import textwrap
from dataclasses import dataclass, field
from pathlib import Path

from attack_paths import harden
from attack_techniques import describe, find_attack_id, is_attack_id
from data_loader import DATA_DIR, format_table
from graph_tools import Graph, dijkstra_all, get_path
from min_cut import Link, min_cut, remove_links, total_cost, unit_costs

EXAMPLE_CSV = DATA_DIR / "example_network.csv"
EXAMPLE_LABEL = "ILLUSTRATIVE NETWORK: invented for this demo, not the lab data, not a real office"
REQUIRED = ("from", "to", "effort_hours", "technique")


@dataclass
class Network:
    """Everything read from the CSV. Links are one-way."""

    graph: Graph = field(default_factory=dict)  # graph[from][to] = effort in hours
    technique: dict[Link, str] = field(default_factory=dict)
    attack_id: dict[Link, str | None] = field(default_factory=dict)
    cut_cost: dict[Link, float] | None = None  # None when the CSV has no cut_cost column


def read_number(text: str, column: str, line: int) -> float:
    """Text to a number of 0 or more, with the line number in the error message."""
    try:
        value = float(text)
    except ValueError:
        raise ValueError(f"line {line}: {column} must be a number, found {text!r}") from None
    if not math.isfinite(value) or value < 0:
        raise ValueError(f"line {line}: {column} must not be negative or infinite, found {text}")
    return value


def load_network(path: Path) -> Network:
    """Read and check the CSV file."""
    if not path.is_file():
        raise ValueError(f"file not found: {path}")
    net = Network()
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        columns = reader.fieldnames or []
        absent = [c for c in REQUIRED if c not in columns]
        if absent:
            raise ValueError(
                f"{path} has no column(s): {', '.join(absent)}\n"
                f"Needed: {', '.join(REQUIRED)}. Optional: attack_id, cut_cost."
            )
        if "cut_cost" in columns:
            net.cut_cost = {}
        for row in reader:
            line = reader.line_num
            # a short row gives None for the columns at the end
            cell = {c: (row[c] or "").strip() for c in columns}
            a, b = cell["from"], cell["to"]
            if not a or not b or a == b:
                raise ValueError(f"line {line}: from and to must be two different systems")
            if (a, b) in net.technique:
                raise ValueError(f"line {line}: {a} -> {b} is listed twice, keep one row")
            net.graph.setdefault(a, {})[b] = read_number(cell["effort_hours"], "effort_hours", line)
            net.graph.setdefault(b, {})
            net.technique[(a, b)] = cell["technique"]
            given_id = cell.get("attack_id", "")
            if given_id and not is_attack_id(given_id):
                raise ValueError(f"line {line}: attack_id must look like T1566 or T1021.001")
            net.attack_id[(a, b)] = given_id or find_attack_id(cell["technique"])
            if net.cut_cost is not None:
                price = read_number(cell["cut_cost"], "cut_cost", line)
                if price == 0:
                    raise ValueError(f"line {line}: cut_cost must be above 0")
                net.cut_cost[(a, b)] = price
    if not net.graph:
        raise ValueError(f"{path} has no links")
    return net


def check_systems(net: Network, start: str, target: str) -> None:
    """Stop with a clear message if there is no attack to analyse."""
    for name in (start, target):
        if name not in net.graph:
            raise ValueError(f"unknown system: {name}. Known: {', '.join(sorted(net.graph))}")
    if start == target:
        raise ValueError("start and target are the same system")
    if target not in dijkstra_all(net.graph, start)[0]:
        raise ValueError(f"{target} cannot be reached from {start}, so there is nothing to cut")


def compare_cuts(net: Network, start: str, target: str) -> list[tuple[str, list[Link]]]:
    """(method, links it cuts) for the lab method and for the minimum cut."""
    one_at_a_time = [r["removed"][:2] for r in harden(net.graph, start, target)]
    results = [
        ("One at a time (lab)", one_at_a_time),
        ("Minimum cut, fewest links", min_cut(net.graph, start, target, unit_costs(net.graph))),
    ]
    if net.cut_cost is not None:
        cheapest = min_cut(net.graph, start, target, net.cut_cost)
        results.append(("Minimum cut, lowest cut_cost", cheapest))
    return results


def print_report(net: Network, start: str, target: str) -> None:
    """Cheapest attack, comparison of the methods, links to cut."""
    n_links = len(net.technique)
    print(f"Systems: {len(net.graph)}  Links: {n_links}\n")

    dist, parent = dijkstra_all(net.graph, start)
    path = get_path(parent, target)
    print(f"Cheapest attack {start} -> {target}: {dist[target]:g} hours, {len(path) - 1} steps")
    rows = []
    for i, (a, b) in enumerate(zip(path, path[1:]), 1):
        link = (a, b)
        hours = f"{net.graph[a][b]:g}"
        rows.append([i, f"{a} -> {b}", hours, net.technique[link], describe(net.attack_id[link])])
    print(format_table(["Step", "Link", "Hours", "Technique", "MITRE ATT&CK"], rows))

    results = compare_cuts(net, start, target)
    print(f"\nWays to cut {target} off from {start}")
    rows = []
    for method, links in results:
        price = "-" if net.cut_cost is None else f"{total_cost(links, net.cut_cost):g}"
        rows.append([method, len(links), price])
    print(format_table(["Method", "Links", "Total cut_cost"], rows))
    for method, links in results:
        text = f"{method}: " + ", ".join(f"{a} -> {b}" for a, b in links)
        print(textwrap.fill(text, 100, subsequent_indent="    ", break_on_hyphens=False))

    links = results[-1][1]  # the lowest cut_cost when the file has it, otherwise fewest links
    print(f"\nRecommended: cut these {len(links)} link(s)")
    rows = []
    for a, b in links:
        price = "1 link" if net.cut_cost is None else f"{net.cut_cost[(a, b)]:g}"
        technique = net.technique[(a, b)]
        rows.append([f"{a} -> {b}", price, technique, describe(net.attack_id[(a, b)])])
    print(format_table(["Link", "Cost", "Stops", "MITRE ATT&CK"], rows))
    still = target in dijkstra_all(remove_links(net.graph, links), start)[0]
    print(f"Check: {target} reachable after the cut? {'YES' if still else 'no'}")
    print(
        "\nNo cheaper set exists for these costs (another set may cost the same).\n"
        "Attacks that are not in the file are not covered.\n"
        "The ATT&CK IDs are a judgement, see src/attack_techniques.py."
    )


def main(argv: list[str] | None = None) -> int:
    """Parse the arguments, load the file, print the report."""
    parser = argparse.ArgumentParser(description="Cheapest attack path and links to cut")
    parser.add_argument("csv_file", type=Path, nargs="?", default=EXAMPLE_CSV)
    parser.add_argument("--start", default="Internet", help="system the attacker starts from")
    parser.add_argument("--target", default="Database", help="system to protect")
    args = parser.parse_args(argv)
    try:
        net = load_network(args.csv_file)
        check_systems(net, args.start, args.target)
    except (ValueError, OSError, csv.Error) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2
    if args.csv_file.name == EXAMPLE_CSV.name:
        print(EXAMPLE_LABEL)
    print_report(net, args.start, args.target)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
