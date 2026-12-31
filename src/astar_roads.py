"""Task 3: shortest road routes with one search function for Dijkstra and A*."""

import heapq
import itertools
import math
from collections.abc import Callable
from pathlib import Path

from data_loader import read_rows
from graph_tools import INF, Graph, remove_edge

Heuristic = Callable[[str, str], float]
Coordinates = dict[str, tuple[float, float]]


def load_roads(folder: Path, filename: str) -> Graph:
    """Read origin, destination, distance (km). Roads work in both directions."""
    roads: Graph = {}
    for r in read_rows(folder, filename, ("origin", "destination", "distance")):
        a, b, km = r["origin"].strip(), r["destination"].strip(), float(r["distance"])
        roads.setdefault(a, {})[b] = km
        roads.setdefault(b, {})[a] = km
    return roads


def load_coordinates(folder: Path, filename: str) -> Coordinates:
    """Read city, latitude, longitude (degrees)."""
    rows = read_rows(folder, filename, ("city", "latitude", "longitude"))
    return {r["city"].strip(): (float(r["latitude"]), float(r["longitude"])) for r in rows}


def make_haversine(coordinates: Coordinates, scale: float = 1.0) -> Heuristic:
    """Return h(city, goal) = scale x straight-line (great-circle) distance in km."""

    def haversine(city1: str, city2: str) -> float:
        lat1, lon1 = map(math.radians, coordinates[city1])
        lat2, lon2 = map(math.radians, coordinates[city2])
        a = (
            math.sin((lat2 - lat1) / 2) ** 2
            + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
        )
        return scale * 6371 * 2 * math.asin(math.sqrt(min(1, a)))

    return haversine


def h_zero(city: str, goal: str) -> float:
    """h = 0, so the search behaves exactly like Dijkstra."""
    return 0


def search(
    graph: Graph, start: str, goal: str, heuristic: Heuristic, log: list[str] | None = None
) -> tuple[list[str] | None, float | None, int]:
    """Best-first search on f = g + h. Returns (path, distance, number of expanded cities)."""
    counter = itertools.count()
    queue = [(heuristic(start, goal), next(counter), 0, start, [start])]  # f, tie, g, city, path
    best = {start: 0}
    expanded = 0
    while queue:
        _, _, g, city, path = heapq.heappop(queue)
        if g != best.get(city):  # outdated queue entry
            continue
        expanded += 1
        if log is not None:
            log.append(city)
        if city == goal:
            return path, g, expanded
        for nb, km in graph[city].items():
            new_g = g + km
            if new_g < best.get(nb, INF):
                best[nb] = new_g
                f = new_g + heuristic(nb, goal)
                heapq.heappush(queue, (f, next(counter), new_g, nb, path + [nb]))
    return None, None, expanded


def road_list(roads: Graph) -> list[tuple[str, str, float]]:
    """Every road once as (city, city, km)."""
    return [(a, b, km) for a in roads for b, km in roads[a].items() if a < b]


def too_short_roads(roads: Graph, haversine: Heuristic) -> list[tuple[str, str, float, float]]:
    """Admissibility check: roads that are shorter than the straight line, worst first."""
    bad = [(a, b, km, haversine(a, b)) for a, b, km in road_list(roads) if haversine(a, b) > km]
    return sorted(bad, key=lambda r: r[2] / r[3])


def safe_scale(roads: Graph, haversine: Heuristic) -> float:
    """Largest factor k <= 1 for which k x straight line <= road length on every road.

    If that holds on every road it also holds for whole routes (triangle inequality),
    so k x haversine never over-estimates.
    """
    ratios = [km / haversine(a, b) for a, b, km in road_list(roads) if haversine(a, b) > 0]
    return min([1.0] + ratios)


def saving_percent(expanded_dijkstra: int, expanded_astar: int) -> float:
    """How many per cent fewer cities A* expanded."""
    return (expanded_dijkstra - expanded_astar) / expanded_dijkstra * 100


def close_each_road(
    roads: Graph, start: str, goal: str, heuristic: Heuristic
) -> list[tuple[str, str, list[str] | None, float | None]]:
    """Close every road of the best route in turn: (a, b, new route, new distance)."""
    best_path, _, _ = search(roads, start, goal, heuristic)
    results = []
    for a, b in zip(best_path or [], (best_path or [])[1:]):
        closed = remove_edge(roads, a, b, both_ways=True)
        path, km, _ = search(closed, start, goal, heuristic)
        results.append((a, b, path, km))
    return results


def single_road_cities(roads: Graph) -> list[str]:
    """Cities connected by exactly one road (a closure cuts them off)."""
    return [c for c, nb in roads.items() if len(nb) == 1]
