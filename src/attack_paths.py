"""Task 1: cheapest attack paths in a directed graph (weights = effort in hours)."""

from pathlib import Path

from data_loader import ATTACK_CSV, read_rows
from graph_tools import Graph, copy_graph, dijkstra_all, get_path, remove_node


def load_attack_graph(folder: Path) -> Graph:
    """Read the attack moves. Each row is a one-way move from -> to."""
    attack: Graph = {}
    for r in read_rows(folder, ATTACK_CSV, ("from", "to", "effort_hours", "technique")):
        a, b = r["from"].strip(), r["to"].strip()
        attack.setdefault(a, {})[b] = int(r["effort_hours"])
        attack.setdefault(b, {})  # destination-only systems get an empty dictionary
    return attack


def add_reverse_moves(attack: Graph) -> Graph:
    """The mistake experiment: pretend that every move also works backwards."""
    wrong = copy_graph(attack)
    for a in attack:
        for b, w in attack[a].items():
            if a not in wrong[b] or w < wrong[b][a]:
                wrong[b][a] = w
    return wrong


def harden(attack: Graph, start: str, target: str) -> list[dict]:
    """Remove the most expensive move of the cheapest path until target is unreachable.

    On a tie the move closer to the start is removed. Returns one dictionary per round.
    """
    g = copy_graph(attack)
    rounds = []
    while True:
        dist, parent = dijkstra_all(g, start)
        path = get_path(parent, target)
        if path is None or len(path) < 2:
            return rounds
        moves = [(a, b, g[a][b]) for a, b in zip(path, path[1:])]
        idx = max(range(len(moves)), key=lambda i: (moves[i][2], -i))
        rounds.append({"path": path, "effort": dist[target], "removed": moves[idx]})
        a, b, _ = moves[idx]
        del g[a][b]


def isolation_test(attack: Graph, start: str, target: str) -> list[tuple[str, float | None, int]]:
    """Remove each system in turn: (system, new effort or None, other systems lost)."""
    reach0 = set(dijkstra_all(attack, start)[0])
    results = []
    for s in attack:
        if s in (start, target):
            continue
        dist, _ = dijkstra_all(remove_node(attack, s), start)
        lost = len((reach0 - {s}) - set(dist))
        results.append((s, dist.get(target), lost))
    results.sort(key=lambda r: (r[1] is None, r[1] or 0, r[0]))
    return results


def moves_into(attack: Graph, target: str) -> list[tuple[str, float]]:
    """All systems with a direct move into target, with the effort of that move."""
    return [(a, nb[target]) for a, nb in attack.items() if target in nb]
