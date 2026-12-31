"""Minimum cut against brute force, and against the one-at-a-time removal of the lab."""

import random
from itertools import combinations

import pytest

from attack_paths import harden
from compare_cuts import compare
from graph_tools import dijkstra_all
from lab_notebook import printed_hardening_efforts, saved_text
from min_cut import min_cut, remove_links, total_cost, unit_costs
from sample_graphs import SAMPLE_ATTACK


def reachable(graph, start, target):
    return target in dijkstra_all(graph, start)[0]


def brute_force_cost(graph, start, target, cost):
    """Lowest cost over ALL subsets of links that disconnect the target."""
    links = [(a, b) for a in graph for b in graph[a]]
    return min(
        total_cost(subset, cost)
        for size in range(len(links) + 1)
        for subset in combinations(links, size)
        if not reachable(remove_links(graph, subset), start, target)
    )


def small_random_network(seed):
    """5 systems, up to 9 one-way links, decimal cut costs on every second seed."""
    rng = random.Random(seed)
    names = "ABCDE"
    pairs = [(a, b) for a in names for b in names if a != b]
    graph = {n: {} for n in names}
    for a, b in rng.sample(pairs, 9):
        graph[a][b] = rng.randint(0, 9)
    step = 0.1 if seed % 2 else 1
    return graph, {(a, b): rng.randint(1, 9) * step for a in graph for b in graph[a]}


@pytest.mark.parametrize("seed", range(60))
def test_min_cut_matches_brute_force(seed):
    graph, cost = small_random_network(seed)
    before = {n: dict(nb) for n, nb in graph.items()}
    for prices in (unit_costs(graph), cost):
        cut = min_cut(graph, "A", "E", prices)
        assert total_cost(cut, prices) == pytest.approx(
            brute_force_cost(graph, "A", "E", prices)
        )
        assert not reachable(remove_links(graph, cut), "A", "E")
        one_at_a_time = [r["removed"][:2] for r in harden(graph, "A", "E")]
        assert total_cost(cut, prices) <= total_cost(one_at_a_time, prices) + 1e-9
    assert graph == before  # the input is not changed


def test_brute_force_seeds_are_not_trivial():
    connected = [s for s in range(60) if reachable(small_random_network(s)[0], "A", "E")]
    assert len(connected) >= 40


def test_costs_decide_which_links_are_cut():
    chain = {"A": {"B": 1}, "B": {"C": 1}, "C": {}}
    assert min_cut(chain, "A", "C", {("A", "B"): 5, ("B", "C"): 2}) == [("B", "C")]
    assert min_cut(chain, "A", "C", {("A", "B"): 1, ("B", "C"): 2}) == [("A", "B")]


def test_flow_has_to_be_undone():
    """The first shortest path A-B-E-F blocks both routes unless flow can go back over B-E."""
    graph = {
        "A": {"B": 1, "C": 1}, "B": {"E": 1, "D": 1}, "C": {"G": 1}, "G": {"E": 1},
        "D": {"H": 1}, "H": {"F": 1}, "E": {"F": 1}, "F": {},
    }
    assert len(min_cut(graph, "A", "F", unit_costs(graph))) == 2


def test_links_in_both_directions_and_unreachable_target():
    graph = {"A": {"B": 1}, "B": {"A": 1, "C": 1}, "C": {"B": 1}, "D": {}}
    assert len(min_cut(graph, "A", "C", unit_costs(graph))) == 1
    assert min_cut(graph, "A", "D", unit_costs(graph)) == []
    with pytest.raises(ValueError, match="same system"):
        min_cut(graph, "A", "A", unit_costs(graph))


def test_sample_graph_of_the_lab_demo():
    cut = min_cut(SAMPLE_ATTACK, "Outside", "Database", unit_costs(SAMPLE_ATTACK))
    assert len(cut) == 2 < len(harden(SAMPLE_ATTACK, "Outside", "Database"))


def test_random_comparison_never_beats_the_minimum():
    for r in compare(count=50).values():
        assert r["minimum"] <= r["one"]
        assert 0 < r["equal"] < 50


def test_lab_needed_six_rounds_but_five_moves_were_enough():
    """Both numbers are printed in the notebook (Task 1, Part C)."""
    text = saved_text("Task 1, Part C (3)")
    assert "Moves leading directly into Database-Server : 5" in text
    assert "Reachable after removing them all: False" in text
    assert len(printed_hardening_efforts()) == 6
