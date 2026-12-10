"""Parsers for further national volcano observatories (pure, no Home Assistant imports).

- GeoNet (GNS Science, New Zealand): Volcanic Alert Levels 0 to 5 and the aviation colour code
- PHIVOLCS (Philippine Institute of Volcanology and Seismology): alert levels 0 to 5
  from the Volcano Status page, with the newest English bulletin per volcano
- VMGD (Vanuatu Meteorology and Geo-hazards Department): Volcanic Alert Levels 0 to 5
  from the Volcano Alerts Level Summary page
"""

from __future__ import annotations

import html as html_lib
import json
import math
import re
from typing import Any
from urllib.parse import urljoin

from .parsing import safe_url

GEONET_VAL_URL = "https://api.geonet.org.nz/volcano/val"
GEONET_VOLCANO_PAGE = "https://www.geonet.org.nz/volcano/{id}"
PHIVOLCS_URL = "https://wovodat.phivolcs.dost.gov.ph/bulletin/list-of-bulletin"
PHIVOLCS_BASE = "https://wovodat.phivolcs.dost.gov.ph/"
VMGD_URL = "https://www.vmgd.gov.vu/geohazards/volcanoes"
VMGD_BASE = "https://www.vmgd.gov.vu/"

COLOR_LEVEL = {"GREEN": 1, "YELLOW": 2, "ORANGE": 3, "RED": 4}

# GeoNet Volcanic Alert Level: 0 no unrest, 1 minor unrest, 2 moderate to heightened unrest,
# 3 minor eruption, 4 moderate eruption, 5 major eruption
GEONET_LEVEL = {0: 1, 1: 2, 2: 2, 3: 3, 4: 4, 5: 4}
GEONET_TEXT = {
    0: "no volcanic unrest",
    1: "minor volcanic unrest",
    2: "moderate to heightened volcanic unrest",
    3: "minor volcanic eruption",
    4: "moderate volcanic eruption",
    5: "major volcanic eruption",
}

# PHIVOLCS alert level: 0 normal, 1 low-level unrest, 2 increasing unrest, 3 magmatic unrest,
# 4 hazardous eruption imminent, 5 hazardous eruption in progress
PHIVOLCS_LEVEL = {0: 1, 1: 2, 2: 2, 3: 3, 4: 4, 5: 4}
PHIVOLCS_TEXT = {
    0: "normal",
    1: "low-level unrest",
    2: "increasing unrest",
    3: "magmatic unrest",
    4: "hazardous eruption imminent",
    5: "hazardous eruption in progress",
}
# volcano code used by PHIVOLCS in its page and bulletin addresses: name, summit position
PHIVOLCS_VOLCANOES = {
    "tvo": ("Taal", 14.002, 120.993),
    "kvo": ("Kanlaon", 10.412, 123.132),
    "mvo": ("Mayon", 13.257, 123.685),
    "bvo": ("Bulusan", 12.770, 124.050),
    "pvo": ("Pinatubo", 15.130, 120.350),
    "hvo": ("Hibok-Hibok", 9.203, 124.671),
}

# Vanuatu Volcanic Alert Level: 0 normal, 1 minor unrest, 2 major unrest, 3 minor eruption,
# 4 moderate eruption, 5 major eruption
VMGD_LEVEL = {0: 1, 1: 2, 2: 2, 3: 3, 4: 4, 5: 4}
VMGD_TEXT = {
    0: "normal",
    1: "minor unrest",
    2: "major unrest",
    3: "minor eruption",
    4: "moderate eruption",
    5: "major eruption",
}
# volcano page slug: summit position (the page itself has none)
VMGD_VOLCANOES = {
    "east-epi": (-16.80, 168.37),
    "yasur": (-19.532, 169.447),
    "lopevi": (-16.507, 168.346),
    "benbow-and-marum": (-16.25, 168.12),
    "manaro-voui": (-15.389, 167.835),
    "mount-garet": (-14.27, 167.50),
    "suretamatai": (-13.80, 167.47),
}

_TAG = re.compile(r"<[^>]+>")
_VMGD_ITEM = re.compile(
    r"""href\s*=\s*["']/geohazards/volcanoes/([a-z0-9-]+)["'][^>]*>(.*?)</a>""",
    re.IGNORECASE | re.DOTALL,
)
_VMGD_NAME = re.compile(r"<h3[^>]*>(.*?)</h3>", re.IGNORECASE | re.DOTALL)
_VMGD_LEVEL = re.compile(r"<span[^>]*font-bold[^>]*>\s*(\d)\s*</span>", re.IGNORECASE)
_SCROLL = re.compile(
    r"""class\s*=\s*["']([a-z]{2,4})-scroll-level[^"']*["'][^>]*>(.*?)</span>""",
    re.IGNORECASE | re.DOTALL,
)
_LEVEL_TEXT = re.compile(r"^(.*?)\s*[-–]\s*(\d)\s*$")
_BULLETIN = re.compile(
    r"""href\s*=\s*["'](/bulletin/activity-([a-z]{2,4})\?bid=(\d+)(?:&amp;|&)lang=en)["']""",
    re.IGNORECASE,
)


def _text(value: Any) -> str:
    return re.sub(r"\s+", " ", html_lib.unescape(_TAG.sub(" ", str(value or "")))).strip()


def _num(value: Any) -> float | None:
    try:
        f = float(value)
    except (TypeError, ValueError):
        return None
    return f if math.isfinite(f) else None


# --------------------------------------------------------------------------- GeoNet


def parse_geonet(text: str) -> list[dict[str, Any]]:
    """Volcanic Alert Levels of the New Zealand volcanoes (GeoNet GeoJSON)."""
    data = json.loads(text)
    out: list[dict[str, Any]] = []
    for feat in data.get("features") or []:
        p = feat.get("properties") or {}
        try:
            val = int(p.get("level"))
        except (TypeError, ValueError):
            continue
        if val not in GEONET_LEVEL:
            continue
        coords = (feat.get("geometry") or {}).get("coordinates") or []
        if len(coords) < 2:
            continue
        lon, lat = _num(coords[0]), _num(coords[1])
        name = _text(p.get("volcanoTitle"))
        vid = re.sub(r"[^a-z0-9]", "", str(p.get("volcanoID") or "").lower())
        if lat is None or lon is None or not name:
            continue
        color = str(p.get("acc") or "").strip().upper() or None
        if color not in COLOR_LEVEL:
            color = None
        level = max(GEONET_LEVEL[val], COLOR_LEVEL.get(color or "", 0))
        activity = _text(p.get("activity"))
        alert = f"Volcanic Alert Level {val}: {activity.rstrip('.') if activity else GEONET_TEXT[val]}"
        out.append({
            "source": "geonet",
            "name": name,
            "country": "New Zealand",
            "lat": round(lat, 4),
            "lon": round(lon, 4),
            "level": level,
            "color": color,
            "alert": alert,
            "time": None,
            "url": GEONET_VOLCANO_PAGE.format(id=vid) if vid else "https://www.geonet.org.nz/volcano",
        })
    return out


# --------------------------------------------------------------------------- PHIVOLCS


def parse_phivolcs(page: str) -> list[dict[str, Any]]:
    """Alert levels of the monitored Philippine volcanoes from the PHIVOLCS Volcano Status page."""
    bulletins: dict[str, str] = {}
    for href, code, _bid in _BULLETIN.findall(page):
        code = code.lower()
        if code not in bulletins:  # the page lists the newest issuance first
            bulletins[code] = safe_url(urljoin(PHIVOLCS_BASE, html_lib.unescape(href))) or PHIVOLCS_URL
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for code, inner in _SCROLL.findall(page):
        code = code.lower()
        m = _LEVEL_TEXT.match(_text(inner))
        if not m or code in seen:
            continue
        val = int(m.group(2))
        if val not in PHIVOLCS_LEVEL:
            continue
        known = PHIVOLCS_VOLCANOES.get(code)
        name = known[0] if known else m.group(1).strip()
        if not name:
            continue
        seen.add(code)
        out.append({
            "source": "phivolcs",
            "name": name,
            "country": "Philippines",
            "lat": known[1] if known else None,
            "lon": known[2] if known else None,
            "level": PHIVOLCS_LEVEL[val],
            "color": None,
            "alert": f"PHIVOLCS Alert Level {val}: {PHIVOLCS_TEXT[val]}",
            "time": None,
            "url": bulletins.get(code, PHIVOLCS_URL),
        })
    return out


# --------------------------------------------------------------------------- VMGD (Vanuatu)


def parse_vmgd(page: str) -> list[dict[str, Any]]:
    """Volcanic Alert Levels of the Vanuatu volcanoes from the VMGD summary page."""
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for slug, inner in _VMGD_ITEM.findall(page):
        slug = slug.lower()
        name_m = _VMGD_NAME.search(inner)
        level_m = _VMGD_LEVEL.search(inner)
        if not name_m or not level_m or slug in seen:
            continue
        val = int(level_m.group(1))
        if val not in VMGD_LEVEL:
            continue
        # "Yasur, Tanna": volcano, island
        full = _text(name_m.group(1))
        name = full.split(",")[0].strip()
        if not name:
            continue
        seen.add(slug)
        pos = VMGD_VOLCANOES.get(slug)
        out.append({
            "source": "vmgd",
            "name": name,
            "country": "Vanuatu",
            "lat": pos[0] if pos else None,
            "lon": pos[1] if pos else None,
            "level": VMGD_LEVEL[val],
            "color": None,
            "alert": f"Volcanic Alert Level {val}: {VMGD_TEXT[val]}",
            "time": None,
            "url": safe_url(urljoin(VMGD_BASE, f"geohazards/volcanoes/{slug}")) or VMGD_URL,
        })
    return out
