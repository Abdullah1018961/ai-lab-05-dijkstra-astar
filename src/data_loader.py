"""Reading the CSV files and printing simple text tables."""

import csv
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

ATTACK_CSV = "lab05_task1_attack_graph.csv"
TIMES_CSV = "lab05_task2_network_times.csv"
NAMES_CSV = "lab05_task2_device_names.csv"
ROADS_CSV = "lab05_task3_pakistan_roads.csv"
COORDS_CSV = "lab05_task3_city_coordinates.csv"

CITIES_CSV = "pakistan-cities-dataset.csv"
CITY_COORDS_CSV = "city_coordinates.csv"


class MissingDataError(FileNotFoundError):
    """A CSV file the task needs is not in the data folder."""


def read_rows(folder: Path, filename: str, columns: tuple[str, ...]) -> list[dict[str, str]]:
    """Read a CSV file as a list of dictionaries and check its columns."""
    path = Path(folder) / filename
    if not path.exists():
        raise MissingDataError(
            f"Missing input file: {path}\n"
            f"Expected columns: {', '.join(columns)}\n"
            "The lab CSV files are not part of the repository, see data/README.md.\n"
            "Without them: 'attack --demo', 'malware --demo' and 'roads' still work."
        )
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        absent = [c for c in columns if c not in (reader.fieldnames or [])]
        if absent:
            raise ValueError(f"{path} has no column(s): {', '.join(absent)}")
        return list(reader)


def format_table(headers: list[str], rows: list[list]) -> str:
    """Return a simple text table."""
    text_rows = [[str(c) for c in r] for r in rows]
    widths = [max([len(h)] + [len(r[i]) for r in text_rows]) for i, h in enumerate(headers)]
    lines = [" | ".join(h.ljust(w) for h, w in zip(headers, widths))]
    lines.append("-+-".join("-" * w for w in widths))
    lines += [" | ".join(c.ljust(w) for c, w in zip(r, widths)) for r in text_rows]
    return "\n".join(line.rstrip() for line in lines)
