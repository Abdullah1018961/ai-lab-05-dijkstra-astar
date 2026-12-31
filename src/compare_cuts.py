"""One-at-a-time removal against the minimum cut on 1,000 random networks.

Run: python src/compare_cuts.py
One example network could be a lucky case, so this repeats the comparison.
"""

import random

from attack_paths import harden
from data_loader import format_table
from graph_tools import Graph, dijkstra_all
from min_cut import Link, min_cut, total_cost, unit_costs

NETWORKS = 1000
SYSTEMS = "ABCDEFGHIJ"  # the attack goes from A to J
LINK_CHANCE = 0.25


def random_network(rng: random.Random) -> tuple[Graph, dict[Link, float]]:
    """Random one-way links with effort 1 to 12 and cut cost 1 to 9."""
    graph: Graph = {n: {} for n in SYSTEMS}
    cost: dict[Link, float] = {}
    for a in SYSTEMS:
        for b in SYSTEMS:
            if a != b and rng.random() < LINK_CHANCE:
                graph[a][b] = rng.randint(1, 12)
                cost[(a, b)] = rng.randint(1, 9)
    return graph, cost


def compare(count: int = NETWORKS, seed: int = 69) -> dict[str, dict[str, float]]:
    """Totals of both methods, once counting links and once adding up cut costs."""
    rng = random.Random(seed)
    result = {k: {"one": 0, "minimum": 0, "equal": 0} for k in ("links", "cut_cost")}
    done = 0
    while done < count:
        graph, cost = random_network(rng)
        if "J" not in dijkstra_all(graph, "A")[0]:
            continue  # nothing to cut in this one
        done += 1
        one = [r["removed"][:2] for r in harden(graph, "A", "J")]
        for name, prices in (("links", unit_costs(graph)), ("cut_cost", cost)):
            a = total_cost(one, prices)
            b = total_cost(min_cut(graph, "A", "J", prices), prices)
            result[name]["one"] += a
            result[name]["minimum"] += b
            result[name]["equal"] += a == b
    return result


def main() -> None:
    """Print averages per network."""
    rows = []
    for name, r in compare().items():
        one, minimum = r["one"] / NETWORKS, r["minimum"] / NETWORKS
        rows.append([name, f"{one:.2f}", f"{minimum:.2f}", f"{r['equal'] / NETWORKS:.1%}"])
    print(f"{NETWORKS} random networks, {len(SYSTEMS)} systems each, averages per network")
    headers = ["Counted in", "One at a time", "Minimum cut", "One at a time was also minimal"]
    print(format_table(headers, rows))


if __name__ == "__main__":
    main()
