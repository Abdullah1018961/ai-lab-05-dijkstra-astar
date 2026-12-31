"""Run Dijkstra and A* on every trip of the 112-city road file and compare them."""

from itertools import permutations

from astar_roads import Graph, Heuristic, h_zero, search


def compare_all_trips(roads: Graph, heuristics: dict[str, Heuristic]) -> dict[str, dict]:
    """For each heuristic: average expanded cities, wrong trips and the worst detour.

    Dijkstra (h = 0) gives the true shortest distance of every ordered pair of cities.
    """
    trips = list(permutations(roads, 2))
    stats = {
        name: {"trips": len(trips), "expanded": 0, "wrong": 0, "worst": (0, "", "")}
        for name in ["Dijkstra", *heuristics]
    }
    for start, goal in trips:
        _, true_km, n = search(roads, start, goal, h_zero)
        stats["Dijkstra"]["expanded"] += n
        for name, h in heuristics.items():
            _, km, n = search(roads, start, goal, h)
            stats[name]["expanded"] += n
            if km is not None and km > true_km + 1e-6:
                stats[name]["wrong"] += 1
                stats[name]["worst"] = max(stats[name]["worst"], (km - true_km, start, goal))
    for s in stats.values():
        s["expanded"] /= len(trips)
    return stats
