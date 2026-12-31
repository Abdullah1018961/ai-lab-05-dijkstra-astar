"""Task 3: A* on the 112-city road file."""

import pytest

from astar_roads import (
    close_each_road,
    h_zero,
    load_coordinates,
    load_roads,
    make_haversine,
    road_list,
    safe_scale,
    saving_percent,
    search,
    single_road_cities,
    too_short_roads,
)
from compare_heuristics import compare_all_trips
from data_loader import CITIES_CSV, CITY_COORDS_CSV, DATA_DIR
from graph_tools import dijkstra_all, path_cost

ROADS = load_roads(DATA_DIR, CITIES_CSV)
COORDS = load_coordinates(DATA_DIR, CITY_COORDS_CSV)
PLAIN = make_haversine(COORDS)
K = safe_scale(ROADS, PLAIN)
SAFE = make_haversine(COORDS, K)


def test_road_file_is_complete():
    assert len(ROADS) == 112
    assert len(road_list(ROADS)) == 155
    assert set(ROADS) == set(COORDS)


def test_haversine_basics():
    assert PLAIN("Lahore", "Lahore") == 0
    assert PLAIN("Lahore", "Quetta") == pytest.approx(PLAIN("Quetta", "Lahore"))
    one_degree = make_haversine({"A": (0, 0), "B": (0, 1)})
    assert one_degree("A", "B") == pytest.approx(111.19, abs=0.01)


def test_plain_haversine_is_not_admissible_on_this_file():
    bad = too_short_roads(ROADS, PLAIN)
    assert len(bad) == 37
    assert bad[0][:3] == ("Hub", "Uthal", 50)
    assert K == pytest.approx(0.563, abs=0.001)


def test_scaled_haversine_never_exceeds_a_road_or_a_shortest_route():
    assert all(SAFE(a, b) <= km + 1e-9 for a, b, km in road_list(ROADS))
    dist, _ = dijkstra_all(ROADS, "Quetta")
    assert all(SAFE(city, "Quetta") <= km + 1e-9 for city, km in dist.items())


def test_every_trip_against_dijkstra():
    stats = compare_all_trips(ROADS, {"safe": SAFE, "plain": PLAIN})
    assert stats["safe"]["trips"] == 112 * 111
    assert stats["safe"]["wrong"] == 0
    assert stats["safe"]["expanded"] < stats["Dijkstra"]["expanded"]
    assert stats["plain"]["wrong"] == 341
    assert stats["plain"]["worst"] == (75, "Wah Cantt", "Rajanpur")


def test_search_with_h_zero_equals_dijkstra_all():
    dist, _ = dijkstra_all(ROADS, "Lahore")
    for goal, km in dist.items():
        path, found, _ = search(ROADS, "Lahore", goal, h_zero)
        assert found == km == path_cost(ROADS, path)


def test_search_edge_cases():
    assert search(ROADS, "Lahore", "Lahore", SAFE) == (["Lahore"], 0, 1)
    island = {"A": {"B": 1}, "B": {"A": 1}, "C": {}}
    assert search(island, "A", "C", h_zero) == (None, None, 2)


def test_closed_roads():
    best = search(ROADS, "Lahore", "Quetta", SAFE)[1]
    results = close_each_road(ROADS, "Lahore", "Quetta", SAFE)
    assert len(results) == 7
    assert all(km >= best for _, _, _, km in results)
    skardu = close_each_road(ROADS, "Gilgit", "Skardu", SAFE)
    assert skardu == [("Gilgit", "Skardu", None, None)]
    assert "Skardu" in single_road_cities(ROADS)


def test_safe_scale_is_one_when_no_road_is_too_short():
    coords = {"A": (0, 0), "B": (0, 1)}
    assert safe_scale({"A": {"B": 200}, "B": {"A": 200}}, make_haversine(coords)) == 1
    assert saving_percent(20, 10) == 50
