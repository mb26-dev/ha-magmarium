"""What changed between two updates: the source of the event entities (pure, no Home Assistant imports).

The first update only takes note of the current state, so a restart never fires a burst of events.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from .hazards import bearing_deg, compass
from .parsing import haversine_km

LEVEL_KEYS = {0: "unknown", 1: "normal", 2: "advisory", 3: "watch", 4: "warning"}

# strong earthquakes near home: M5+ within the "Earthquakes near home" radius, M4+ close by
QUAKE_STRONG_MAG = 5.0
QUAKE_CLOSE_MAG = 4.0
QUAKE_CLOSE_KM = 300.0
# quakes older than this when they first appear (late reports, a restart) fire no event
QUAKE_FRESH_HOURS = 3


def _km(home: tuple[float | None, float | None], lat: Any, lon: Any) -> int | None:
    if home[0] is None or home[1] is None or lat is None or lon is None:
        return None
    return round(haversine_km(home[0], home[1], lat, lon))


def _vol_state(v: dict[str, Any]) -> dict[str, Any]:
    ash = v.get("ash") or {}
    return {
        "level": int(v.get("level") or 0),
        "erupting": bool(v.get("erupting")),
        "ash": ash.get("source") in ("vona", "sigmet"),
    }


class ChangeTracker:
    """Remembers the last state and returns the events of each new update."""

    def __init__(self) -> None:
        self.volcanoes: dict[str, dict[str, Any]] | None = None
        self.latest_vona: str | None = None
        self.quakes: set[str] | None = None
        self.tsunami: set[str] | None = None

    # ------------------------------------------------------------------ volcanoes

    def volcano_events(self, data: dict[str, Any], home: tuple[float | None, float | None]) -> list[tuple[str, dict[str, Any]]]:
        volcanoes = data.get("volcanoes") or []
        current = {v["id"]: _vol_state(v) for v in volcanoes if v.get("id")}
        latest = data.get("latest_vona") or {}
        latest_key = f"{latest.get('volcano')}|{latest.get('time')}" if latest.get("time") else None
        first = self.volcanoes is None
        prev = self.volcanoes or {}
        prev_vona = self.latest_vona
        self.volcanoes = current
        self.latest_vona = latest_key
        if first:
            return []

        events: list[tuple[str, dict[str, Any]]] = []
        for v in volcanoes:
            vid = v.get("id")
            if not vid:
                continue
            now_st = current[vid]
            old = prev.get(vid)
            # a volcano that was not listed was a quiet background volcano (normal)
            old_level = old["level"] if old else 1
            base = {
                "volcano": v.get("local_name") or v.get("name"),
                "country": v.get("country"),
                "level": now_st["level"],
                "level_key": LEVEL_KEYS.get(now_st["level"], "unknown"),
                "previous_level": old_level,
                "previous_level_key": LEVEL_KEYS.get(old_level, "unknown"),
                "alert": v.get("alert"),
                "aviation_color": v.get("aviation_color"),
                "distance_km": _km(home, v.get("lat"), v.get("lon")),
                "latitude": v.get("lat"),
                "longitude": v.get("lon"),
            }
            if now_st["level"] > old_level and now_st["level"] >= 2:
                events.append(("level_raised", base))
            elif old and now_st["level"] < old_level and old_level >= 2 and now_st["level"] >= 1:
                events.append(("level_lowered", base))
            if now_st["erupting"] and not (old and old["erupting"]):
                er = v.get("eruption") or {}
                events.append(("eruption", {**base, "eruption_time": er.get("time"), "eruption_source": er.get("source")}))
            if now_st["ash"] and not (old and old["ash"]):
                ash = v.get("ash") or {}
                events.append(("ash_cloud", {
                    **base,
                    "ash_source": ash.get("source"),
                    "ash_top_m": ash.get("top_m"),
                    "ash_moving_to": ash.get("toward"),
                }))
        if latest_key and latest_key != prev_vona:
            events.append(("vona", {
                "volcano": latest.get("local_name") or latest.get("volcano"),
                "aviation_color": latest.get("color"),
                "ash_cloud": latest.get("ash"),
                "ash_top_m": latest.get("ash_top_m"),
                "time": latest.get("time"),
                "text": (latest.get("text") or "")[:500] or None,
                "url": latest.get("url"),
            }))
        return events

    # ------------------------------------------------------------------ earthquakes

    def quake_events(self, data: dict[str, Any], home: tuple[float | None, float | None], now: datetime, home_km: float) -> list[tuple[str, dict[str, Any]]]:
        quakes = data.get("quakes") or []
        keys = {q.get("url") or f"{q.get('time')}|{q.get('lat')}|{q.get('lon')}": q for q in quakes}
        first = self.quakes is None
        seen = self.quakes or set()
        self.quakes = set(keys)
        if first or home[0] is None or home[1] is None:
            return []
        fresh = (now - timedelta(hours=QUAKE_FRESH_HOURS)).isoformat()
        events: list[tuple[str, dict[str, Any]]] = []
        for key, q in keys.items():
            if key in seen or (q.get("time") or "") < fresh:
                continue
            km = haversine_km(home[0], home[1], q["lat"], q["lon"])
            mag = float(q.get("mag") or 0)
            if not ((mag >= QUAKE_STRONG_MAG and km <= home_km) or (mag >= QUAKE_CLOSE_MAG and km <= QUAKE_CLOSE_KM)):
                continue
            events.append(("earthquake", {
                "magnitude": mag,
                "depth_km": q.get("depth_km"),
                "distance_km": round(km),
                "direction": compass(bearing_deg(home[0], home[1], q["lat"], q["lon"])),
                "place": q.get("place"),
                "volcano": q.get("volcano"),
                "time": q.get("time"),
                "latitude": q.get("lat"),
                "longitude": q.get("lon"),
                "url": q.get("url"),
            }))
        events.sort(key=lambda e: e[1]["time"] or "")
        return events

    # ------------------------------------------------------------------ tsunami

    def tsunami_events(self, data: dict[str, Any]) -> list[tuple[str, dict[str, Any]]]:
        bulletins = data.get("tsunami") or []
        keys = {f"{e.get('url') or e.get('bulletin')}|{e.get('time')}|{e.get('level')}": e for e in bulletins}
        first = self.tsunami is None
        seen = self.tsunami or set()
        self.tsunami = set(keys)
        if first:
            return []
        events: list[tuple[str, dict[str, Any]]] = []
        for key, e in keys.items():
            if key in seen:
                continue
            events.append(("tsunami", {
                "level": e.get("level"),
                "category": e.get("category"),
                "region": e.get("region"),
                "magnitude": e.get("mag"),
                "distance_km": e.get("home_km"),
                "time": e.get("time"),
                "sources": e.get("sources"),
                "latitude": e.get("lat"),
                "longitude": e.get("lon"),
                "url": e.get("url"),
            }))
        return events
