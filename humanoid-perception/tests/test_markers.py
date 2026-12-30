import pytest

from humanoid_perception.markers import compare, read_sheet, write_sheet


def row(name, tx, ty, ex="", ey=""):
    return {"name": name, "true_x": str(tx), "true_y": str(ty), "est_x": str(ex), "est_y": str(ey)}


def test_all_within_limit():
    rows = [row(f"m{i}", i, 0, i + 0.03, 0.04) for i in range(5)]
    r = compare(rows, limit=0.10, min_markers=5)
    assert r.passed and r.measured == 5
    assert r.worst == pytest.approx(0.05)


def test_one_outside_fails():
    rows = [row(f"m{i}", i, 0, i, 0) for i in range(4)] + [row("m4", 4, 0, 4.2, 0)]
    r = compare(rows, limit=0.10, min_markers=5)
    assert not r.passed
    assert [x.ok for x in r.rows] == [True, True, True, True, False]


def test_too_few_or_unmeasured_fails():
    assert not compare([row(f"m{i}", i, 0, i, 0) for i in range(4)], 0.10, 5).passed
    rows = [row(f"m{i}", i, 0, i, 0) for i in range(5)] + [row("m5", 5, 0)]
    r = compare(rows, 0.10, 5)
    assert not r.passed and r.measured == 5 and r.rows[-1].error is None
    assert compare([], 0.10, 5).worst is None
    assert compare([row("bad", "x", 0, 1, 1)], 0.10, 1).measured == 0


def test_sheet_round_trip(tmp_path):
    path = tmp_path / "markers.csv"
    rows = [dict(row("a", 1, 2, 1.01, 2.02), note="door")]
    write_sheet(path, rows)
    back = read_sheet(path)
    assert back[0]["note"] == "door" and back[0]["est_y"] == "2.02"
    path.write_text("name,true_x\na,1\n", encoding="utf-8")
    with pytest.raises(ValueError):
        read_sheet(path)
