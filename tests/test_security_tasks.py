"""Task 1 (attack paths) and Task 2 (malware timeline) on the illustrative graphs."""

from attack_paths import add_reverse_moves, harden, isolation_test, load_attack_graph, moves_into
from graph_tools import dijkstra_all
from malware_timeline import (
    containment_test,
    count_descendants,
    infected_within,
    infection_tree,
    load_network,
    tree_lines,
)
from sample_graphs import SAMPLE_ATTACK, SAMPLE_NETWORK


def test_hardening_never_makes_the_attack_cheaper():
    rounds = harden(SAMPLE_ATTACK, "Outside", "Database")
    efforts = [r["effort"] for r in rounds]
    assert efforts == [8, 9, 12] == sorted(efforts)
    assert rounds[0]["removed"] == ("Laptop", "Files", 3)  # tie with Files -> Database


def test_hardening_when_target_is_already_unreachable_or_is_the_start():
    assert harden(SAMPLE_ATTACK, "Database", "Outside") == []
    assert harden(SAMPLE_ATTACK, "Database", "Database") == []


def test_isolation():
    result = {s: (effort, lost) for s, effort, lost in
              isolation_test(SAMPLE_ATTACK, "Outside", "Database")}
    assert result == {"Website": (8, 0), "Files": (9, 0), "Laptop": (9, 1)}
    chain = {"A": {"B": 1}, "B": {"C": 1}, "C": {}}
    assert isolation_test(chain, "A", "C") == [("B", None, 1)]


def test_moves_into_and_reverse_mistake():
    assert moves_into(SAMPLE_ATTACK, "Database") == [("Website", 4), ("Files", 3)]
    wrong = add_reverse_moves(SAMPLE_ATTACK)
    assert wrong["Database"] == {"Website": 4, "Files": 3}
    assert SAMPLE_ATTACK["Database"] == {}
    assert len(dijkstra_all(wrong, "Database")[0]) == 5


def test_infected_within_includes_the_exact_minute():
    assert infected_within(SAMPLE_NETWORK, "Guest", 0) == ["Guest"]
    assert infected_within(SAMPLE_NETWORK, "Guest", 29) == ["Guest", "WiFi"]
    assert infected_within(SAMPLE_NETWORK, "Guest", 30) == ["Guest", "WiFi", "Switch"]


def test_infection_tree():
    dist, parent = dijkstra_all(SAMPLE_NETWORK, "Guest")
    children = infection_tree(dist, parent)
    assert children["WiFi"] == ["Switch", "Sensor"]
    assert count_descendants(children, "Guest") == 6
    assert count_descendants(children, "Database") == 0
    assert tree_lines(children, dist, "Guest")[1] == "    WiFi (minute 10)"


def test_containment():
    rows = {x: (n, t) for x, n, t in containment_test(SAMPLE_NETWORK, "Guest", "Database")}
    assert rows["WiFi"] == (1, None)
    assert rows["PC-1"] == (6, 47)
    assert "Guest" not in rows


def test_loaders_read_the_lab_column_names(tmp_path):
    (tmp_path / "lab05_task1_attack_graph.csv").write_text(
        "from,to,effort_hours,technique\nA, B ,3,x\nB,C,4,y\n", encoding="utf-8-sig"
    )
    assert load_attack_graph(tmp_path) == {"A": {"B": 3}, "B": {"C": 4}, "C": {}}
    (tmp_path / "lab05_task2_device_names.csv").write_text("id,name\nN1,One\nN2,Two\n")
    (tmp_path / "lab05_task2_network_times.csv").write_text(
        "device_a,device_b,minutes,link_type\nN1,N2,7,Cable\n"
    )
    net, names = load_network(tmp_path)
    assert net == {"N1": {"N2": 7}, "N2": {"N1": 7}}
    assert names["N2"] == "Two"
