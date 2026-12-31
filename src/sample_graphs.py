"""Small ILLUSTRATIVE graphs for the demo and the tests.

These numbers are made up so that every step can be checked by hand.
They are NOT the lab dataset and none of the lab results come from them.
"""

from graph_tools import Graph

LABEL = "ILLUSTRATIVE GRAPH: made-up numbers for the demo, not the lab data"

# One-way attack moves, effort in hours.
SAMPLE_ATTACK: Graph = {
    "Outside": {"Website": 5, "Laptop": 2},
    "Website": {"Database": 4},
    "Laptop": {"Files": 3, "Website": 6},
    "Files": {"Database": 3},
    "Database": {},
}


def _both_ways(links: list[tuple[str, str, float]]) -> Graph:
    """Build an undirected graph from a list of links."""
    g: Graph = {}
    for a, b, w in links:
        g.setdefault(a, {})[b] = w
        g.setdefault(b, {})[a] = w
    return g


# Two-way network links, minutes for the malware to cross.
SAMPLE_NETWORK: Graph = _both_ways(
    [
        ("Guest", "WiFi", 10),
        ("WiFi", "Switch", 20),
        ("Switch", "PC-1", 5),
        ("Switch", "PC-2", 8),
        ("PC-1", "Database", 6),
        ("PC-2", "Database", 9),
        ("WiFi", "Sensor", 60),
    ]
)
