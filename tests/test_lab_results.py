"""Check the code against the numbers printed in the submitted notebook."""

import pytest

from astar_roads import (
    h_zero,
    load_coordinates,
    load_roads,
    make_haversine,
    saving_percent,
    search,
    too_short_roads,
)
from attack_paths import harden, load_attack_graph
from data_loader import (
    ATTACK_CSV,
    CITY_COORDS_CSV,
    COORDS_CSV,
    DATA_DIR,
    NAMES_CSV,
    ROADS_CSV,
    TIMES_CSV,
)
from graph_tools import dijkstra_all, get_path
from lab_notebook import (
    printed_attack_moves,
    printed_hardening_efforts,
    printed_infection_tree,
    printed_quetta_distances,
    printed_trips,
)
from malware_timeline import (
    containment_test,
    count_descendants,
    infected_within,
    infection_tree,
    load_network,
)


def needs(*files):
    """Skip a test when the lab CSV files have not been added to data/."""
    absent = [f for f in files if not (DATA_DIR / f).exists()]
    return pytest.mark.skipif(bool(absent), reason=f"lab file not in data/: {', '.join(absent)}")


# ----- These run without the lab files: they start from text the notebook printed. -----


def test_attack_efforts_from_printed_moves():
    dist, parent = dijkstra_all(printed_attack_moves(), "Internet")
    assert dist["Database-Server"] == 25
    assert dist["Domain-Controller"] == 26
    assert dist["Log-Server"] == 28
    assert len(get_path(parent, "Database-Server")) - 1 == 4


def test_malware_timeline_from_printed_tree():
    net, minutes = printed_infection_tree()
    dist, parent = dijkstra_all(net, "N28")
    assert len(net) == 30
    assert dist == minutes
    assert dist["N08"] == 50 and dist["N30"] == 124
    assert [len(infected_within(net, "N28", m)) for m in (30, 40, 60, 90)] == [4, 12, 27, 29]
    children = infection_tree(dist, parent)
    top_five = [count_descendants(children, n) for n in ("N28", "N27", "N15", "N04", "N03")]
    assert top_five == [29, 28, 26, 22, 10]


def test_saving_column_of_the_five_trips():
    trips = printed_trips()
    savings = [saving_percent(t["dijkstra"], t["astar"]) for t in trips]
    assert [round(s, 1) for s in savings] == [t["saving"] for t in trips]
    assert sum(savings) / 5 == pytest.approx(45.9, abs=0.05)


def test_own_coordinates_agree_with_the_lab_distances():
    h = make_haversine(load_coordinates(DATA_DIR, CITY_COORDS_CSV))
    printed = printed_quetta_distances()
    assert len(printed) == 27
    assert max(abs(h(city, "Quetta") - km) for city, km in printed.items()) < 6.5


# ----- These run only when the five lab files are in data/. -----


@needs(ATTACK_CSV)
def test_task1_full():
    attack = load_attack_graph(DATA_DIR)
    assert (len(attack), sum(len(v) for v in attack.values())) == (18, 35)
    assert dijkstra_all(attack, "Internet")[0]["Database-Server"] == 25
    rounds = harden(attack, "Internet", "Database-Server")
    assert [r["effort"] for r in rounds] == printed_hardening_efforts()


@needs(TIMES_CSV, NAMES_CSV)
def test_task2_full():
    net, _ = load_network(DATA_DIR)
    assert (len(net), sum(len(v) for v in net.values()) // 2) == (30, 35)
    assert dijkstra_all(net, "N28")[0] == printed_infection_tree()[1]
    assert containment_test(net, "N28", "N08")[:3] == [
        ("N27", 1, None), ("N15", 3, None), ("N04", 7, None),
    ]


@needs(ROADS_CSV, COORDS_CSV)
def test_task3_full():
    roads = load_roads(DATA_DIR, ROADS_CSV)
    h = make_haversine(load_coordinates(DATA_DIR, COORDS_CSV))
    assert too_short_roads(roads, h) == []
    for t in printed_trips():
        start, goal = t["trip"].split(" -> ")
        _, km, n = search(roads, start, goal, h)
        assert (km, n) == (t["km"], t["astar"])
        assert search(roads, start, goal, h_zero)[1:] == (t["km"], t["dijkstra"])
