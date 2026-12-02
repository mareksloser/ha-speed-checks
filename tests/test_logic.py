"""Testy logiky – běží bez Home Assistantu: python3 -m pytest"""
import importlib.util
import pathlib
from datetime import date

import pytest

root = pathlib.Path(__file__).parent.parent
spec = importlib.util.spec_from_file_location("logic", root / "custom_components/speed_checks/logic.py")
logic = importlib.util.module_from_spec(spec)
spec.loader.exec_module(logic)

RAW = [
    {"date": "2026-12-02", "start": None, "end": None, "location": "Italská, kruhový objezd × Unhošťská"},
    {"date": "2026-12-02", "start": "13:00", "end": "13:30", "location": "Doberská, úsek Vítězná × Kořenského"},
    {"date": "2026-12-01", "start": "7:30", "end": "08:15", "location": "Vrapice, u odborného učiliště"},
]


def test_parse_normalizes_times_and_dates():
    items = logic.parse_items(RAW)
    assert items[2] == {"date": "2026-12-01", "start": "07:30", "end": "08:15", "location": "Vrapice, u odborného učiliště"}
    assert items[0]["start"] is None


def test_parse_yaml_sexagesimal_and_date_objects():
    # YAML 1.1: neuvozovkované 20:45 → 1245, 2026-12-01 → date
    items = logic.parse_items([{"date": date(2026, 12, 1), "start": 1245, "end": 1290, "location": "Americká"}])
    assert (items[0]["date"], items[0]["start"], items[0]["end"]) == ("2026-12-01", "20:45", "21:30")


@pytest.mark.parametrize("bad", [
    [{"date": "2026-13-01", "location": "x"}],
    [{"date": "2026-12-01"}],
    [{"date": "2026-12-01", "location": "  "}],
    [{"date": "2026-12-01", "start": "25:00", "location": "x"}],
    ["nesmysl"],
    {"date": "2026-12-01"},
])
def test_parse_rejects_bad_input(bad):
    with pytest.raises(ValueError):
        logic.parse_items(bad)


def test_merge_dedupes_sorts_and_prunes():
    items = logic.parse_items(RAW)
    old = logic.parse_items([{"date": "2026-11-01", "start": "10:00", "location": "staré"}])
    merged = logic.merge(old + items, items, today=date(2026, 12, 2))
    assert [i["location"][:5] for i in merged] == ["Vrapi", "Itals", "Dober"]


def test_day_message():
    items = logic.parse_items(RAW)
    title, msg = logic.day_message(items, date(2026, 12, 2))
    assert "2×" in title
    assert msg == "čas neuveden – Italská, kruhový objezd × Unhošťská\n13:00–13:30 – Doberská, úsek Vítězná × Kořenského"
    assert logic.day_message(items, date(2026, 12, 3)) is None
