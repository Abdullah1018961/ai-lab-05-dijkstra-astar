"""Minimum cut by hand: the cheapest set of links that separates target from start.

Edmonds-Karp: push flow along shortest paths (BFS) until no path is left. The maximum
flow then equals the cost of the minimum cut (max-flow min-cut theorem).
"""

from collections import deque

from graph_tools import Graph, copy_graph

Link = tuple[str, str]
EPS = 1e-9  # room smaller than this is only rounding error of decimal costs


def unit_costs(graph: Graph) -> dict[Link, float]:
    """Every link costs 1, so the cheapest cut is the one with the fewest links."""
    return {(a, b): 1 for a in graph for b in graph[a]}


def bfs_parents(residual: Graph, start: str) -> dict[str, str | None]:
    """BFS over links that still have room. Returns the parent of every system reached."""
    parent: dict[str, str | None] = {start: None}
    queue = deque([start])
    while queue:
        node = queue.popleft()
        for nb, room in residual[node].items():
            if room > EPS and nb not in parent:
                parent[nb] = node
                queue.append(nb)
    return parent


def min_cut(graph: Graph, start: str, target: str, cost: dict[Link, float]) -> list[Link]:
    """Links to cut so that target cannot be reached and the total cost is the lowest.

    cost[(a, b)] is the price (above 0) of cutting a -> b. The effort in graph is not used.
    """
    if start == target:
        raise ValueError("start and target are the same system")
    # residual[a][b] = how much more flow fits from a to b. The room is the cut cost.
    residual: Graph = {n: {} for n in graph}
    for a in graph:
        for b in graph[a]:
            residual[a][b] = residual[a].get(b, 0) + cost[(a, b)]
            residual[b].setdefault(a, 0)  # backward link, lets later paths undo flow

    while True:
        parent = bfs_parents(residual, start)
        if target not in parent:
            break
        steps = []  # links of the path, from target back to start
        node = target
        while parent[node] is not None:
            steps.append((parent[node], node))
            node = parent[node]
        push = min(residual[a][b] for a, b in steps)  # the narrowest link limits the flow
        for a, b in steps:
            residual[a][b] -= push
            residual[b][a] += push

    # parent now holds the attacker's side: cut every link that leaves it.
    return [(a, b) for a in graph for b in graph[a] if a in parent and b not in parent]


def remove_links(graph: Graph, links: list[Link]) -> Graph:
    """Copy of the graph without the given links."""
    g = copy_graph(graph)
    for a, b in links:
        del g[a][b]
    return g


def total_cost(links: list[Link], cost: dict[Link, float]) -> float:
    """Price of cutting all the links."""
    return sum(cost[link] for link in links)
