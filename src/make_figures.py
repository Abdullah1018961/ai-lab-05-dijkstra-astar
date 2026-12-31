"""Create every image in assets/. Run: python src/make_figures.py"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

import astar_roads as ar
from data_loader import CITIES_CSV, CITY_COORDS_CSV, DATA_DIR
from lab_notebook import (
    printed_hardening_efforts,
    printed_infection_tree,
    printed_trips,
    saved_png,
)

ASSETS = Path(__file__).resolve().parent.parent / "assets"
TEAL, INDIGO, AMBER, RED, SLATE = "#0f766e", "#4f46e5", "#f59e0b", "#ef4444", "#64748b"
LIGHT = "#cbd5e1"

plt.rcParams.update(
    {"font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "savefig.dpi": 150}
)


def route_map(start: str, goal: str) -> None:
    """Three searches for the same trip on the 112-city map."""
    roads = ar.load_roads(DATA_DIR, CITIES_CSV)
    coords = ar.load_coordinates(DATA_DIR, CITY_COORDS_CSV)
    plain = ar.make_haversine(coords)
    k = ar.safe_scale(roads, plain)
    panels = [
        ("Dijkstra (h = 0)", ar.h_zero, TEAL),
        (f"A*, h = {k:.2f} x straight line (admissible)", ar.make_haversine(coords, k), TEAL),
        ("A*, h = straight line (over-estimates here)", plain, RED),
    ]
    fig, axes = plt.subplots(1, 3, figsize=(15, 6.4), sharey=True)
    for ax, (title, h, color) in zip(axes, panels):
        log: list[str] = []
        path, km, expanded = ar.search(roads, start, goal, h, log=log)
        for a, b, _ in ar.road_list(roads):
            ax.plot(
                [coords[a][1], coords[b][1]], [coords[a][0], coords[b][0]],
                color=LIGHT, linewidth=1, zorder=1,
            )
        ax.plot(
            [coords[c][1] for c in path], [coords[c][0] for c in path],
            color=color, linewidth=3.5, zorder=2, label="Route found",
        )
        seen = set(log)
        for name, cities, fill, edge in (
            ("Expanded city", [c for c in coords if c in seen], INDIGO, "white"),
            ("Not expanded", [c for c in coords if c not in seen], "white", SLATE),
        ):
            ax.scatter(
                [coords[c][1] for c in cities], [coords[c][0] for c in cities],
                s=34, color=fill, edgecolor=edge, linewidth=0.8, zorder=3, label=name,
            )
        for city, text_at in ((start, (66.2, 35.2)), (goal, (72.2, 27.6))):
            ax.annotate(
                city, (coords[city][1], coords[city][0]), xytext=text_at,
                fontweight="bold", ha="center", zorder=4,
                arrowprops={"arrowstyle": "-", "color": "black", "linewidth": 0.8},
            )
        ax.set_title(f"{title}\n{km:.0f} km, {expanded} cities expanded", fontsize=11.5)
        ax.set_xlabel("Longitude")
        ax.set_aspect(1.13)  # one degree of longitude is shorter than one of latitude at 30 N
    axes[0].set_ylabel("Latitude")
    axes[0].legend(loc="lower right", frameon=False)
    fig.suptitle(f"{start} to {goal}: same trip, three heuristics", fontsize=14, fontweight="bold")
    fig.tight_layout()
    fig.savefig(ASSETS / "astar_vs_dijkstra_map.png")
    plt.close(fig)


def lab_results() -> None:
    """Three charts drawn from the numbers printed in the submitted notebook."""
    fig, (left, middle, right) = plt.subplots(1, 3, figsize=(15, 4.6))

    efforts = printed_hardening_efforts()
    bars = left.bar(range(1, len(efforts) + 1), efforts, color=INDIGO, width=0.65)
    left.bar_label(bars, padding=2)
    left.set_xlabel("Hardening round")
    left.set_ylabel("Cheapest attack (hours)")
    left.set_title("Task 1: closing one move per round\nbarely slows the attacker", loc="left")

    _, minutes = printed_infection_tree()
    times = sorted(minutes.values())
    middle.step(times, range(1, len(times) + 1), where="post", color=RED, linewidth=2)
    middle.axvline(50, color=SLATE, linestyle="--", linewidth=1)
    middle.text(53, 8, "Database-Server\ninfected, minute 50", color=SLATE)
    middle.set_xlabel("Minutes since the first infection")
    middle.set_ylabel("Infected devices (of 30)")
    middle.set_ylim(0, 32)
    middle.set_title("Task 2: most devices fall\nbetween minute 30 and 60", loc="left")

    trips = printed_trips()
    rows = range(len(trips))
    b1 = right.barh([r - 0.2 for r in rows], [t["dijkstra"] for t in trips], 0.38,
                    color=SLATE, label="Dijkstra")
    b2 = right.barh([r + 0.2 for r in rows], [t["astar"] for t in trips], 0.38,
                    color=TEAL, label="A*")
    right.bar_label(b1, padding=2)
    right.bar_label(b2, padding=2)
    right.set_yticks(list(rows), [t["trip"].replace("->", "to") for t in trips])
    right.invert_yaxis()
    right.set_xlim(0, 36)
    right.set_xlabel("Cities expanded")
    right.legend(frameon=False, loc="lower right")
    right.set_title("Task 3: same distance,\nfewer cities with A*", loc="left")

    fig.tight_layout(w_pad=3)
    fig.savefig(ASSETS / "lab_results.png")
    plt.close(fig)


def main() -> None:
    """Write all images."""
    ASSETS.mkdir(exist_ok=True)
    route_map("Wah Cantt", "Rajanpur")  # the trip with the biggest detour in `main.py compare`
    lab_results()
    (ASSETS / "notebook_lahore_quetta.png").write_bytes(saved_png("Task 3, Part B (3, bonus)"))
    print(f"Images written to {ASSETS}")


if __name__ == "__main__":
    main()
