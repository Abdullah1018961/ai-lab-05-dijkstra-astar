"""The command line runs offline and explains missing files."""

import pytest

from data_loader import MissingDataError, read_rows
from main import main


def test_default_run_labels_the_illustrative_graph(capsys):
    assert main([]) == 0
    out = capsys.readouterr().out
    assert out.count("ILLUSTRATIVE GRAPH") == 2
    assert "Lahore -> Okara" in out


@pytest.mark.parametrize("command", [["attack"], ["malware"], ["roads", "--lab"]])
def test_missing_lab_file_gives_a_clear_message(command, tmp_path, capsys):
    assert main(["--data-dir", str(tmp_path), *command]) == 2
    err = capsys.readouterr().err
    assert "Missing input file" in err and "data/README.md" in err


def test_unknown_city(capsys):
    assert main(["roads", "--start", "Atlantis"]) == 2
    assert "Unknown city: Atlantis" in capsys.readouterr().err


def test_wrong_columns(tmp_path):
    (tmp_path / "x.csv").write_text("a,b\n1,2\n")
    with pytest.raises(ValueError, match="no column"):
        read_rows(tmp_path, "x.csv", ("a", "c"))
    with pytest.raises(MissingDataError):
        read_rows(tmp_path, "y.csv", ("a",))
