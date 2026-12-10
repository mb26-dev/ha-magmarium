"""Volcanic Ash Advisories (VAA) of the Volcanic Ash Advisory Centres (pure, no Home Assistant imports).

Every advisory follows the ICAO format: the observed ash cloud and its forecast position
after 6, 12 and 18 hours, each as one or more polygons with a flight level range.

- Tokyo VAAC (JMA): list page with one text page per advisory; it also relays the
  advisories of other centres for its area (Kamchatka, Kuril Islands, Japan, Philippines)
- Darwin VAAC (Bureau of Meteorology): one page with the advisories of the last 24 hours
  (Indonesia, Papua New Guinea, southern Philippines)
- Washington VAAC (NOAA): a list of the volcanoes with advisories in the last 24 hours and one
  page per volcano with its most recent advisory (Mexico, Central America, Caribbean, Andes)
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import html as html_lib
import re
from typing import Any
from urllib.parse import urljoin

from .parsing import safe_url

TOKYO_LIST_URL = "https://www.data.jma.go.jp/vaac/data/vaac_list.html"
TOKYO_BASE = "https://www.data.jma.go.jp/vaac/data/"
DARWIN_URL = "https://www.bom.gov.au/aviation/volcanic-ash/darwin-va-advisory.shtml"
WASHINGTON_LIST_URL = "https://www.ospo.noaa.gov/products/atmosphere/vaac/messages.html"
WASHINGTON_BASE = "https://www.ospo.noaa.gov/products/atmosphere/vaac/"
WASHINGTON_MAX_FETCH = 12

# a forecast reaches 18 hours ahead: older advisories no longer describe the ash
VAAC_MAX_AGE_HOURS = 18
# the observed cloud of an advisory is shown for this long, after that only its forecasts
VAAC_OBS_HOURS = 6
# text pages fetched per refresh from the Tokyo list (newest advisory of each volcano)
TOKYO_MAX_FETCH = 12
FT_PER_FL = 100
M_PER_FT = 0.3048

FIELDS = (
    "DTG", "VAAC", "VOLCANO", "PSN", "AREA", "SUMMIT ELEV", "SOURCE ELEV", "ADVISORY NR",
    "INFO SOURCE", "AVIATION COLOUR CODE", "ERUPTION DETAILS", "OBS VA DTG", "EST VA DTG",
    "OBS VA CLD", "EST VA CLD", "FCST VA CLD +6 HR", "FCST VA CLD +12 HR", "FCST VA CLD +18 HR",
    "RMK", "NXT ADVISORY",
)
_FIELD = re.compile(
    r"(?:^|\s)(" + "|".join(re.escape(f).replace(r"\ ", r"\s*") for f in FIELDS) + r"):",
    re.IGNORECASE,
)
_BR = re.compile(r"<br\s*/?>", re.IGNORECASE)
_TAG = re.compile(r"<[^>]+>")
# some centres write a sixth digit after the minutes of longitude (tenths), it is ignored
_POINT = re.compile(r"\b([NS])(\d{2})(\d{2})?\s*([EW])(\d{3})(\d{2})?\d?\b")
_LAYER = re.compile(r"\b(SFC|FL\d{3})\s*/\s*FL(\d{3})\b")
_DTG = re.compile(r"(\d{4})(\d{2})(\d{2})/(\d{2})(\d{2})Z")
_DAY_TIME = re.compile(r"\b(\d{2})/(\d{2})(\d{2})Z")
_MOVE = re.compile(r"\bMOV\s+([NESW]{1,3})\s+(\d+)\s*KT", re.IGNORECASE)
_TOKYO_ROW = re.compile(r"<tr[^>]*>(.*?)</tr>", re.IGNORECASE | re.DOTALL)
_TOKYO_CELL = re.compile(r"<td[^>]*>(.*?)</td>", re.IGNORECASE | re.DOTALL)
_TOKYO_TEXT = re.compile(r"""href\s*=\s*["']([^"']*_Text\.html)["']""", re.IGNORECASE)
_WASHINGTON_VOLCANO = re.compile(r"""href\s*=\s*["'](volcanoes/[A-Za-z0-9_-]+\.html)["']""", re.IGNORECASE)
COMPASS = {d: i * 22.5 for i, d in enumerate(
    ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]
)}


def html_to_text(page: str) -> str:
    """Plain text of an HTML page with line breaks kept."""
    text = _BR.sub("\n", page)
    text = re.sub(r"</(p|div|pre|tr|li|h\d)>", "\n", text, flags=re.IGNORECASE)
    return html_lib.unescape(_TAG.sub(" ", text))


def _fields(text: str) -> dict[str, str]:
    flat = re.sub(r"\s+", " ", text).strip()
    out: dict[str, str] = {}
    marks = list(_FIELD.finditer(flat))
    for i, m in enumerate(marks):
        key = re.sub(r"\s+", " ", m.group(1).upper())
        key = key.replace("+6HR", "+6 HR").replace("+12HR", "+12 HR").replace("+18HR", "+18 HR")
        end = marks[i + 1].start() if i + 1 < len(marks) else len(flat)
        if key not in out:
            out[key] = flat[m.end():end].strip()
    return out


def _point(m: re.Match[str]) -> list[float]:
    lat = int(m.group(2)) + int(m.group(3) or 0) / 60
    lon = int(m.group(5)) + int(m.group(6) or 0) / 60
    if m.group(1) == "S":
        lat = -lat
    if m.group(4) == "W":
        lon = -lon
    return [round(lat, 3), round(lon, 3)]


def _fl_m(value: str) -> int:
    if value.upper() == "SFC":
        return 0
    return round(int(value[2:]) * FT_PER_FL * M_PER_FT)


def parse_layers(value: str) -> list[dict[str, Any]]:
    """Ash layers of one cloud field: flight level range and polygon (lat, lon pairs)."""
    layers: list[dict[str, Any]] = []
    marks = list(_LAYER.finditer(value))
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(value)
        chunk = value[m.end():end]
        pts = [_point(p) for p in _POINT.finditer(chunk)]
        if len(pts) > 1 and pts[0] == pts[-1]:
            pts = pts[:-1]
        if len(pts) < 3:
            continue
        layers.append({"base_m": _fl_m(m.group(1)), "top_m": _fl_m("FL" + m.group(2)), "poly": pts})
    return layers


def _when(day_time: re.Match[str] | None, issued: datetime) -> datetime | None:
    """Day/HHMMZ relative to the advisory time (the month can roll over)."""
    if day_time is None:
        return None
    day, hour, minute = int(day_time.group(1)), int(day_time.group(2)), int(day_time.group(3))
    for months in (0, 1, -1):
        year, month = issued.year, issued.month + months
        if month == 13:
            year, month = year + 1, 1
        elif month == 0:
            year, month = year - 1, 12
        try:
            t = datetime(year, month, day, hour, minute, tzinfo=timezone.utc)
        except ValueError:
            continue
        if abs((t - issued).total_seconds()) <= 2 * 86400:
            return t
    return None


def parse_advisory(text: str, url: str | None = None) -> dict[str, Any] | None:
    """One advisory in ICAO text format, or None when it is not one."""
    f = _fields(text)
    dtg = _DTG.search(f.get("DTG", ""))
    if dtg is None or "VOLCANO" not in f:
        return None
    issued = datetime(*(int(x) for x in dtg.groups()), tzinfo=timezone.utc)
    vol = f["VOLCANO"].strip()
    num_m = re.search(r"\b(\d{6})\b", vol)
    name = re.sub(r"\b\d{6}\b", "", vol).strip(" -")
    name = " ".join(w.capitalize() if w.isupper() else w for w in name.split())
    psn = _POINT.search(f.get("PSN", ""))
    obs_field = f.get("OBS VA CLD") or f.get("EST VA CLD") or ""
    obs_time = _when(_DAY_TIME.search(f.get("OBS VA DTG") or f.get("EST VA DTG") or ""), issued)
    move = _MOVE.search(obs_field)
    forecasts: list[dict[str, Any]] = []
    for hours in (6, 12, 18):
        value = f.get(f"FCST VA CLD +{hours} HR", "")
        layers = parse_layers(value)
        if layers:
            forecasts.append({
                "hours": hours,
                "time": (_when(_DAY_TIME.search(value), issued) or issued + timedelta(hours=hours)).isoformat(),
                "layers": layers,
            })
    return {
        "vaac": f.get("VAAC", "").strip().title() or None,
        "volcano": name or None,
        "number": int(num_m.group(1)) if num_m else None,
        "lat": _point(psn)[0] if psn else None,
        "lon": _point(psn)[1] if psn else None,
        "issued": issued.isoformat(),
        "advisory_nr": f.get("ADVISORY NR") or None,
        "obs_time": (obs_time or issued).isoformat(),
        "obs": parse_layers(obs_field),
        "toward_deg": COMPASS.get(move.group(1).upper()) if move else None,
        "speed_kt": int(move.group(2)) if move else None,
        "forecast": forecasts,
        "details": f.get("ERUPTION DETAILS") or None,
        "remark": f.get("RMK") or None,
        "url": safe_url(url) if url else None,
    }


def split_advisories(page: str) -> list[str]:
    """Advisory texts on a page that shows one or more of them in full."""
    text = html_to_text(page)
    starts = [m.start() for m in re.finditer(r"(?<!VA )\bDTG\s*:", text)]
    blocks = []
    for i, s in enumerate(starts):
        end = starts[i + 1] if i + 1 < len(starts) else len(text)
        blocks.append(text[s:end])
    return blocks


def parse_advisory_page(page: str, url: str | None = None) -> list[dict[str, Any]]:
    out = []
    for block in split_advisories(page):
        adv = parse_advisory(block, url)
        if adv:
            out.append(adv)
    return out


def tokyo_latest(page: str, now: datetime, max_fetch: int = TOKYO_MAX_FETCH) -> list[str]:
    """Text page addresses of the newest advisory of each volcano on the Tokyo list (newest first)."""
    oldest = now - timedelta(hours=VAAC_MAX_AGE_HOURS)
    seen: set[str] = set()
    urls: list[str] = []
    for row in _TOKYO_ROW.findall(page):
        cells = _TOKYO_CELL.findall(row)
        link = _TOKYO_TEXT.search(row)
        if len(cells) < 3 or not link:
            continue
        stamp = _TAG.sub("", cells[0]).strip()
        try:
            t = datetime.strptime(stamp, "%Y/%m/%d %H:%M:%S").replace(tzinfo=timezone.utc)
        except ValueError:
            continue
        if t < oldest or t > now + timedelta(hours=1):
            continue
        volcano = re.sub(r"\s+", " ", _TAG.sub("", cells[2])).strip().upper()
        if not volcano or volcano in seen:
            continue
        seen.add(volcano)
        url = safe_url(urljoin(TOKYO_BASE, html_lib.unescape(link.group(1))))
        if url:
            urls.append(url)
        if len(urls) >= max_fetch:
            break
    return urls


def washington_pages(page: str, max_fetch: int = WASHINGTON_MAX_FETCH) -> list[str]:
    """Volcano pages of the Washington list (each holds the most recent advisory), newest first."""
    urls: list[str] = []
    for href in _WASHINGTON_VOLCANO.findall(page):
        url = safe_url(urljoin(WASHINGTON_BASE, html_lib.unescape(href)))
        if url and url not in urls:
            urls.append(url)
        if len(urls) >= max_fetch:
            break
    return urls


def current_advisories(advisories: list[dict[str, Any]], now: datetime) -> list[dict[str, Any]]:
    """Newest advisory per volcano, only while it still holds an ash cloud or a forecast."""
    oldest = (now - timedelta(hours=VAAC_MAX_AGE_HOURS)).isoformat()
    newest: dict[str, dict[str, Any]] = {}
    for a in advisories:
        key = str(a.get("number") or (a.get("volcano") or "").lower())
        if not key or a["issued"] < oldest:
            continue
        if key not in newest or a["issued"] > newest[key]["issued"]:
            newest[key] = a
    now_iso = now.isoformat()
    obs_oldest = (now - timedelta(hours=VAAC_OBS_HOURS)).isoformat()
    out = []
    for a in newest.values():
        fc = [x for x in a["forecast"] if x["time"] >= now_iso]
        obs = a["obs"] if a["obs_time"] >= obs_oldest else []
        if not obs and not fc:
            continue  # ash dissipated, no longer identifiable, or the advisory is outdated
        out.append({**a, "obs": obs, "forecast": fc})
    out.sort(key=lambda a: a["issued"], reverse=True)
    return out
