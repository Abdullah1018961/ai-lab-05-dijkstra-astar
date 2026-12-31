"""Dijkstra, BFS and the graph helpers."""

import random
from itertools import permutations

import pytest

from graph_tools import (
    bfs_hops,
    bfs_path,
    dijkstra_all,
    get_path,
    path_cost,
    remove_edge,
    remove_node,
)
from sample_graphs import SAMPLE_ATTACK, SAMPLE_NETWORK


def brute_force(graph, start, goal):
    """Cheapest simple path by trying every order of the other nodes."""
    others = [n for n in graph if n not in (start, goal)]
    best = None
    for size in range(len(others) + 1):
        for middle in permutations(others, size):
            path = [start, *middle, goal]
            if all(b in graph[a] for a, b in zip(path, path[1:])):
                cost = path_cost(graph, path)
                best = cost if best is None else min(best, cost)
    return best


def test_dijkstra_on_the_illustrative_graph():
    dist, parent = dijkstra_all(SAMPLE_ATTACK, "Outside")
    assert dist == {"Outside": 0, "Laptop": 2, "Website": 5, "Files": 5, "Database": 8}
    assert get_path(parent, "Database") == ["Outside", "Laptop", "Files", "Database"]


@pytest.mark.parametrize("seed", range(20))
def test_dijkstra_matches_brute_force(seed):
    rng = random.Random(seed)
    nodes = list("ABCDEF")
    graph = {a: {b: rng.randint(1, 9) for b in nodes if b != a and rng.random() < 0.4}
             for a in nodes}
    dist, parent = dijkstra_all(graph, "A")
    for goal in nodes[1:]:
        assert dist.get(goal) == brute_force(graph, "A", goal)
        if goal in dist:
            assert path_cost(graph, get_path(parent, goal)) == dist[goal]


def test_directed_graph_cannot_go_back():
    dist, parent = dijkstra_all(SAMPLE_ATTACK, "Database")
    assert dist == {"Database": 0}
    assert get_path(parent, "Outside") is None


def test_trace_records_order_and_updates():
    order, updates = [], {}
    dijkstra_all(SAMPLE_ATTACK, "Outside", order=order, updates=updates)
    assert order[:2] == ["Outside", "Laptop"]
    assert updates["Outside"] == [("Website", 5), ("Laptop", 2)]
    assert updates["Laptop"] == [("Files", 5)]  # Website through Laptop costs 8, no update


def test_bfs_takes_fewer_steps_but_costs_more():
    fewest = bfs_path(SAMPLE_ATTACK, "Outside", "Database")
    dist, _ = dijkstra_all(SAMPLE_ATTACK, "Outside")
    assert fewest == ["Outside", "Website", "Database"]
    assert path_cost(SAMPLE_ATTACK, fewest) > dist["Database"]
    assert bfs_path(SAMPLE_ATTACK, "Database", "Outside") is None
    assert bfs_hops(SAMPLE_NETWORK, "Guest")["Sensor"] == 2


def test_helpers_do_not_change_the_original_graph():
    before = {n: dict(nb) for n, nb in SAMPLE_NETWORK.items()}
    assert "WiFi" not in remove_node(SAMPLE_NETWORK, "WiFi")["Guest"]
    closed = remove_edge(SAMPLE_NETWORK, "Guest", "WiFi", both_ways=True)
    assert "WiFi" not in closed["Guest"] and "Guest" not in closed["WiFi"]
    one_way = remove_edge(SAMPLE_NETWORK, "Guest", "WiFi")
    assert "Guest" in one_way["WiFi"]
    assert SAMPLE_NETWORK == before
