"""Read numbers back from the saved outputs of the submitted notebook.

The five lab CSV files are not in the repository, so the figures and some tests use the
text that the notebook printed when it was run with those files.
"""

import base64
import json
import re
from pathlib import Path

from graph_tools import Graph

NOTEBOOK = Path(__file__).resolve().parent.parent / "notebooks" / "lab05_dijkstra_astar.ipynb"


def find_cell(title: str) -> dict:
    """The code cell whose first line contains title, e.g. 'Task 1, Part A (3)'."""
    cells = json.loads(NOTEBOOK.read_text(encoding="utf-8"))["cells"]
    for cell in cells:
        source = "".join(cell["source"])
        if cell["cell_type"] == "code" and title in source.split("\n")[0]:
            return cell
    raise KeyError(f"No code cell titled {title!r}")


def saved_text(title: str) -> str:
    """Everything the cell printed."""
    return "".join("".join(o.get("text", [])) for o in find_cell(title)["outputs"])


def saved_png(title: str) -> bytes:
    """The figure the cell displayed."""
    for output in find_cell(title)["outputs"]:
        if "image/png" in output.get("data", {}):
            return base64.b64decode("".join(output["data"]["image/png"]))
    raise KeyError(f"No image in cell {title!r}")


def printed_attack_moves() -> Graph:
    """The moves on the three cheapest attack paths, as printed in Task 1, Part A (3)."""
    graph: Graph = {}
    pattern = r"^ +(\S+) -> (\S+): (\d+) h,"
    for a, b, hours in re.findall(pattern, saved_text("Task 1, Part A (3)"), re.MULTILINE):
        graph.setdefault(a, {})[b] = int(hours)
        graph.setdefault(b, {})
    return graph


def printed_hardening_efforts() -> list[int]:
    """Effort of the cheapest path in every hardening round, Task 1, Part C (1)."""
    line = re.search(r"Efforts per round: \[(.*)\]", saved_text("Task 1, Part C (1)"))
    return [int(x) for x in line.group(1).split(",")]


def printed_infection_tree() -> tuple[Graph, dict[str, int]]:
    """The infection tree printed in Task 2, Part C (1).

    Returns the tree as an undirected graph (weight = difference of the two infection
    minutes) and the printed minute of every device.
    """
    graph: Graph = {}
    minutes: dict[str, int] = {}
    branch: list[str] = []  # devices from the root down to the current line
    pattern = r"^( *)(N\d\d) \S+ \(minute (\d+)\)$"
    lines = re.findall(pattern, saved_text("Task 2, Part C (1)"), re.MULTILINE)
    for indent, device, minute in lines:
        level = len(indent) // 4
        minutes[device] = int(minute)
        graph[device] = {}
        branch = branch[:level] + [device]
        if level > 0:
            above = branch[level - 1]
            graph[above][device] = graph[device][above] = minutes[device] - minutes[above]
    return graph, minutes


def printed_quetta_distances() -> dict[str, float]:
    """City -> straight-line km to Quetta, printed in Task 3, Part A (1)."""
    rows = re.findall(
        r"^([A-Z][A-Za-z ]*?) *\| ([\d.]+) *$", saved_text("Task 3, Part A (1)"), re.MULTILINE
    )
    return {city: float(km) for city, km in rows}


def printed_trips() -> list[dict]:
    """The five Dijkstra / A* trips printed in Task 3, Part B (2)."""
    trips = []
    for line in saved_text("Task 3, Part B (2)").split("\n"):
        cells = [c.strip() for c in line.split("|")]
        if len(cells) == 6 and cells[2].isdigit():
            trips.append(
                {
                    "trip": cells[0],
                    "km": int(cells[2]),
                    "dijkstra": int(cells[3]),
                    "astar": int(cells[4]),
                    "saving": float(cells[5]),
                }
            )
    return trips
