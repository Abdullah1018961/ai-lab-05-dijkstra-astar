"""Dijkstra, BFS and small graph helpers. A graph is {node: {neighbour: weight}}."""

import heapq
import itertools
from collections import deque

INF = float("inf")
Graph = dict[str, dict[str, float]]


def copy_graph(g: Graph) -> Graph:
    """Independent copy of a graph (the inner dictionaries are copied too)."""
    return {n: dict(nb) for n, nb in g.items()}


def remove_node(g: Graph, x: str) -> Graph:
    """Copy of the graph without node x and without every edge into or out of x."""
    return {n: {m: w for m, w in nb.items() if m != x} for n, nb in g.items() if n != x}


def remove_edge(g: Graph, a: str, b: str, both_ways: bool = False) -> Graph:
    """Copy of the graph without the edge a -> b (and b -> a if both_ways)."""
    h = copy_graph(g)
    h[a].pop(b, None)
    if both_ways:
        h[b].pop(a, None)
    return h


def get_path(parent: dict[str, str | None], target: str) -> list[str] | None:
    """Rebuild the path from the parent dictionary (None if target was not reached)."""
    if target not in parent:
        return None
    path = []
    node: str | None = target
    while node is not None:
        path.append(node)
        node = parent[node]
    return path[::-1]


def path_cost(g: Graph, path: list[str]) -> float:
    """Total weight of a path given as a list of nodes."""
    return sum(g[a][b] for a, b in zip(path, path[1:]))


def dijkstra_all(
    graph: Graph,
    start: str,
    order: list[str] | None = None,
    updates: dict[str, list[tuple[str, float]]] | None = None,
) -> tuple[dict[str, float], dict[str, str | None]]:
    """Dijkstra from start to every reachable node.

    Returns dist (minimum cost) and parent (previous node on the cheapest path).
    order and updates are only used to record a trace of the run.
    """
    dist: dict[str, float] = {start: 0}
    parent: dict[str, str | None] = {start: None}
    counter = itertools.count()  # tie-breaker: equal costs leave in insertion order
    queue = [(0, next(counter), start)]  # cost first, so the heap is ordered by cost
    visited = set()
    while queue:
        cost, _, node = heapq.heappop(queue)
        if node in visited:  # old, more expensive copy of a node
            continue
        visited.add(node)
        if order is not None:
            order.append(node)
        for nb, w in graph[node].items():
            if nb in visited:
                continue
            new_cost = cost + w
            if new_cost < dist.get(nb, INF):  # relaxation step
                dist[nb] = new_cost
                parent[nb] = node
                heapq.heappush(queue, (new_cost, next(counter), nb))
                if updates is not None:
                    updates.setdefault(node, []).append((nb, new_cost))
    return dist, parent


def bfs_path(graph: Graph, start: str, goal: str) -> list[str] | None:
    """BFS: the path with the fewest steps, ignoring the weights."""
    queue = deque([[start]])
    seen = {start}
    while queue:
        path = queue.popleft()
        if path[-1] == goal:
            return path
        for nb in graph[path[-1]]:
            if nb not in seen:
                seen.add(nb)
                queue.append(path + [nb])
    return None


def bfs_hops(graph: Graph, start: str) -> dict[str, int]:
    """Number of hops from start to every reachable node."""
    hops = {start: 0}
    queue = deque([start])
    while queue:
        n = queue.popleft()
        for nb in graph[n]:
            if nb not in hops:
                hops[nb] = hops[n] + 1
                queue.append(nb)
    return hops
