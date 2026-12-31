"""The attack tool: CSV loading, error messages, ATT&CK labels and the printed report."""

import re

import pytest

from attack_techniques import LAB_TECHNIQUES, TECHNIQUE_NAMES, describe, is_attack_id
from attack_tool import EXAMPLE_CSV, compare_cuts, load_network, main
from graph_tools import dijkstra_all
from lab_notebook import saved_text
from min_cut import remove_links, total_cost

HEADER = "from,to,effort_hours,technique,attack_id,cut_cost\n"


def write(folder, text):
    path = folder / "net.csv"
    path.write_text(text, encoding="utf-8")
    return path


def test_example_network_results(capsys):
    assert main([str(EXAMPLE_CSV), "--start", "Internet", "--target", "Database"]) == 0
    out = capsys.readouterr().out
    assert out.startswith("ILLUSTRATIVE NETWORK")
    assert "18 hours, 3 steps" in out
    assert "T1566 Phishing" in out
    assert "reachable after the cut? no" in out


def test_example_cuts_and_their_cost():
    net = load_network(EXAMPLE_CSV)
    results = compare_cuts(net, "Internet", "Database")
    assert [(len(cut), total_cost(cut, net.cut_cost)) for _, cut in results] == [
        (6, 23), (3, 18), (4, 12),
    ]
    for _, cut in results:
        assert "Database" not in dijkstra_all(remove_links(net.graph, cut), "Internet")[0]


def test_optional_columns_can_be_left_out(tmp_path, capsys):
    path = write(tmp_path, "from,to,effort_hours,technique\nA,B,1.5,Admin login\nB,C,2,Magic\n")
    net = load_network(path)
    assert net.cut_cost is None
    assert net.attack_id == {("A", "B"): "T1078", ("B", "C"): None}
    assert main([str(path), "--start", "A", "--target", "C"]) == 0
    out = capsys.readouterr().out
    assert "3.5 hours" in out and "no ATT&CK ID" in out
    assert "ILLUSTRATIVE" not in out  # only the shipped example gets the label


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("", "no column"),
        ("from,to,hours\nA,B,1\n", "no column(s): effort_hours, technique"),
        (HEADER, "has no links"),
        (HEADER + "A,B,fast,x,,1\n", "line 2: effort_hours must be a number"),
        (HEADER + "A,B,-3,x,,1\n", "line 2: effort_hours must not be negative"),
        (HEADER + "A,B,nan,x,,1\n", "effort_hours must not be negative"),
        (HEADER + "A,B,1,x,,\n", "cut_cost must be a number"),
        (HEADER + "A,B\n", "effort_hours must be a number"),
        (HEADER + "A,B,1,x,,-1\n", "cut_cost must not be negative"),
        (HEADER + "A,B,1,x,,0\n", "cut_cost must be above 0"),
        (HEADER + "A,B,1,x,phishing,1\n", "attack_id must look like"),
        (HEADER + "A,A,1,x,,1\n", "two different systems"),
        (HEADER + "A,B,1,x,,1\nA,B,2,y,,1\n", "line 3: A -> B is listed twice"),
    ],
)
def test_bad_files_give_clear_errors(tmp_path, capsys, text, message):
    assert main([str(write(tmp_path, text)), "--start", "A", "--target", "B"]) == 2
    assert message in capsys.readouterr().err


@pytest.mark.parametrize(
    ("start", "target", "message"),
    [
        ("Mars", "Database", "unknown system: Mars. Known: Admin-PC"),
        ("Internet", "Mars", "unknown system: Mars"),
        ("Database", "Internet", "Internet cannot be reached from Database"),
        ("Internet", "Internet", "same system"),
    ],
)
def test_bad_start_or_target(capsys, start, target, message):
    assert main([str(EXAMPLE_CSV), "--start", start, "--target", target]) == 2
    assert message in capsys.readouterr().err


def test_missing_file(tmp_path, capsys):
    assert main([str(tmp_path / "nothing.csv")]) == 2
    assert "file not found" in capsys.readouterr().err


def test_every_id_has_a_name():
    used = {i for i in LAB_TECHNIQUES.values() if i}
    used |= set(load_network(EXAMPLE_CSV).attack_id.values())
    assert used == set(TECHNIQUE_NAMES)
    assert all(is_attack_id(i) for i in used)
    assert describe("T9999") == "T9999 (name not in my table)"


def test_lab_mapping_covers_the_techniques_printed_in_the_notebook():
    """Path steps look like '6 h, Phishing email', direct moves like '9 h (Admin access)'."""
    steps = re.findall(r"\d+ h, (.+)", saved_text("Task 1, Part A (3)"))
    direct = re.findall(r"\d+ h \((.+)\)", saved_text("Task 1, Part C (3)"))
    assert len(direct) == 5
    assert set(steps) | set(direct) == set(LAB_TECHNIQUES)
