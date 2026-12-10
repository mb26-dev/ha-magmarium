"""Diagnostics download for Magmarium (Settings > Devices & services > Magmarium > Download diagnostics).

Holds the settings and the state of every data source, so a problem report shows at once
which feed fails and why. The NASA FIRMS map key and the home position are never included.
"""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import CONF_FIRMS_KEY, DOMAIN, VERSION
from .coordinator import MagmariumCoordinator

TO_REDACT = {CONF_FIRMS_KEY}


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: ConfigEntry) -> dict[str, Any]:
    coordinator: MagmariumCoordinator | None = hass.data.get(DOMAIN, {}).get(entry.entry_id)
    store = coordinator.store if coordinator else None
    data = (coordinator.data if coordinator else None) or {}
    volcanoes = data.get("volcanoes") or []
    sources = store.source_status() if store else {}
    if store:
        for feed, info in sources.items():
            st = store.feed_state.get(feed) or {}
            info["failing_since"] = st.get("failing_since")
            # errors are masked when they are stored; mask again in case of an older cache
            if info.get("error"):
                info["error"] = store._mask(str(info["error"]))
    by_level: dict[str, int] = {}
    for v in volcanoes:
        key = v.get("level_key") or "unknown"
        by_level[key] = by_level.get(key, 0) + 1
    return {
        "version": VERSION,
        "home_assistant": {
            "time_zone": str(hass.config.time_zone),
            "home_location_set": hass.config.latitude is not None and hass.config.longitude is not None,
        },
        "entry": {
            "version": entry.version,
            "data": async_redact_data(dict(entry.data), TO_REDACT),
            "options": async_redact_data(dict(entry.options), TO_REDACT),
            "firms_key_set": bool((store.firms_key if store else "") or ""),
        },
        "sources": sources,
        "counts": {
            "volcanoes_listed": len(volcanoes),
            "volcanoes_by_level": by_level,
            "erupting": len([v for v in volcanoes if v.get("erupting")]),
            "catalog": len(store.catalog) if store else None,
            "vona_cached": len(store.vonas) if store else None,
            "sigmets": len(data.get("sigmets") or []),
            "vaac_advisories": len(data.get("vaac") or []),
            "quakes_7d": len(data.get("quakes") or []),
            "tsunami": len(data.get("tsunami") or []),
            "fires": len(data.get("fires") or []),
            "cameras": sum(len(c) for c in (store.cam_map.values() if store else [])),
        },
        "earth_images": store.earth_status() if store else None,
        "so2_map": dict(store.so2) if store else None,
        "updated": data.get("updated"),
    }
