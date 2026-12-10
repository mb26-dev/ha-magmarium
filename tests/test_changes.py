"""Tests for the event detection and the VAAC part of the ash warning (run with: python3 -m pytest tests)."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import sys
import types

ROOT = Path(__file__).resolve().parents[1] / "custom_components" / "magmarium"
pkg = types.ModuleType("magmarium_changes")
pkg.__path__ = [str(ROOT)]
sys.modules["magmarium_changes"] = pkg
import magmarium_changes.ashnear as ashnear  # noqa: E402
import magmarium_changes.changes as changes  # noqa: E402

HOME = (8.03, 98.82)  # Krabi province
NOW = datetime(2026, 12, 10, 3, 0, tzinfo=timezone.utc)


def vol(vid, level, erupting=False, ash=None, name="Semeru"):
    return {
        "id": vid, "name": name, "local_name": None, "country": "Indonesia", "lat": -8.108, "lon": 112.922,
        "level": level, "erupting": erupting, "eruption": {"time": "2026-12-10T02:00:00+00:00", "source": "vona"} if erupting else None,
        "ash": ash, "alert": None, "aviation_color": None,
    }


def test_first_update_is_silent():
    t = changes.ChangeTracker()
    assert t.volcano_events({"volcanoes": [vol("a", 4, True)], "latest_vona": {"volcano": "Semeru", "time": "x"}}, HOME) == []
    assert t.quake_events({"quakes": []}, HOME, NOW, 2000) == []
    assert t.tsunami_events({"tsunami": [{"url": "u", "time": "t", "level": 3}]}) == []


def test_volcano_changes():
    t = changes.ChangeTracker()
    t.volcano_events({"volcanoes": [vol("a", 2)], "latest_vona": None}, HOME)
    ev = t.volcano_events({
        "volcanoes": [vol("a", 3, True, {"source": "vona", "top_m": 5000}), vol("b", 2, name="Merapi")],
        "latest_vona": {"volcano": "Semeru", "time": "2026-12-10T02:00:00+00:00", "color": "ORANGE"},
    }, HOME)
    kinds = [(k, d["volcano"]) for k, d in ev]
    assert kinds == [("level_raised", "Semeru"), ("eruption", "Semeru"), ("ash_cloud", "Semeru"), ("level_raised", "Merapi"), ("vona", "Semeru")]
    raised = ev[0][1]
    assert raised["previous_level"] == 2 and raised["level_key"] == "watch" and raised["distance_km"] > 1000
    assert ev[2][1]["ash_top_m"] == 5000
    # nothing new: no events; lowering fires once
    same = {"volcanoes": [vol("a", 3, True, {"source": "vona"}), vol("b", 2, name="Merapi")],
            "latest_vona": {"volcano": "Semeru", "time": "2026-12-10T02:00:00+00:00"}}
    assert t.volcano_events(same, HOME) == []
    lower = {"volcanoes": [vol("a", 2, True, {"source": "vona"}), vol("b", 2, name="Merapi")],
             "latest_vona": {"volcano": "Semeru", "time": "2026-12-10T02:00:00+00:00"}}
    assert [k for k, _ in t.volcano_events(lower, HOME)] == ["level_lowered"]


def test_quake_events():
    t = changes.ChangeTracker()
    old = {"url": "q0", "lat": 7.5, "lon": 98.0, "mag": 5.5, "time": "2026-12-10T02:30:00+00:00"}
    t.quake_events({"quakes": [old]}, HOME, NOW, 2000)
    quakes = [
        old,
        {"url": "q1", "lat": 3.0, "lon": 96.0, "mag": 5.6, "depth_km": 30, "time": "2026-12-10T02:50:00+00:00", "place": "Aceh"},
        {"url": "q2", "lat": 7.9, "lon": 98.5, "mag": 4.2, "time": "2026-12-10T02:55:00+00:00"},
        {"url": "q3", "lat": 7.9, "lon": 98.5, "mag": 3.5, "time": "2026-12-10T02:56:00+00:00"},
        {"url": "q4", "lat": 35.0, "lon": 140.0, "mag": 6.5, "time": "2026-12-10T02:57:00+00:00"},
        {"url": "q5", "lat": 7.9, "lon": 98.5, "mag": 5.0, "time": "2026-12-09T20:00:00+00:00"},
    ]
    ev = t.quake_events({"quakes": quakes}, HOME, NOW, 2000)
    assert [d["url"] for _, d in ev] == ["q1", "q2"]
    assert ev[0][1]["direction"] and ev[0][1]["distance_km"] > 500


def test_tsunami_events():
    t = changes.ChangeTracker()
    t.tsunami_events({"tsunami": []})
    ev = t.tsunami_events({"tsunami": [{"url": "u1", "time": "t1", "level": 3, "category": "warning", "home_km": 900}]})
    assert ev == [("tsunami", {"level": 3, "category": "warning", "region": None, "magnitude": None, "distance_km": 900,
                               "time": "t1", "sources": None, "latitude": None, "longitude": None, "url": "u1"})]
    assert t.tsunami_events({"tsunami": [{"url": "u1", "time": "t1", "level": 3}]}) == []


def test_ash_near_vaac_forecast():
    adv = {
        "vaac": "Darwin", "volcano": "Lewotobi Laki-laki",
        "obs": [{"base_m": 0, "top_m": 4572, "poly": [[-8.5, 122.7], [-8.3, 122.5], [-8.6, 122.1]]}],
        "forecast": [{"hours": 6, "time": "x", "layers": [{"base_m": 0, "top_m": 4572, "poly": [[-8.4, 116.0], [-8.2, 115.6], [-8.9, 115.5], [-8.9, 116.1]]}]}],
    }
    # Bali airport lies inside the 6 hour forecast
    found = ashnear.ash_threats(-8.748, 115.167, 50, [], [], vaac=[adv])
    assert len(found) == 1 and found[0]["kind"] == "vaac" and found[0]["eta_hours"] == 6 and found[0]["forecast"]
    assert ashnear.ash_threats(HOME[0], HOME[1], 150, [], [], vaac=[adv]) == []


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
    print("ok")
