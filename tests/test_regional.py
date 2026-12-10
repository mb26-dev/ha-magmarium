"""Tests for GeoNet, PHIVOLCS and the VAAC advisories (run with: python3 -m pytest tests)."""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import types

ROOT = Path(__file__).resolve().parents[1] / "custom_components" / "magmarium"
pkg = types.ModuleType("magmarium_regional")
pkg.__path__ = [str(ROOT)]
sys.modules["magmarium_regional"] = pkg
import magmarium_regional.regional as regional  # noqa: E402
import magmarium_regional.vaac as vaac  # noqa: E402

NOW = datetime(2026, 12, 10, 3, 0, tzinfo=timezone.utc)

# structure of api.geonet.org.nz/volcano/val, state of 10 December 2026
GEONET = json.dumps({
    "type": "FeatureCollection",
    "features": [
        {"type": "Feature", "geometry": {"type": "Point", "coordinates": [175.896, -38.784]},
         "properties": {"acc": "Green", "activity": "No volcanic unrest.", "hazards": "Volcanic environment hazards.",
                        "level": 0, "volcanoID": "taupo", "volcanoTitle": "Taupo"}},
        {"type": "Feature", "geometry": {"type": "Point", "coordinates": [177.183, -37.521]},
         "properties": {"acc": "Yellow", "activity": "Moderate to heightened volcanic unrest.", "hazards": "Eruption hazards possible.",
                        "level": 2, "volcanoID": "whiteisland", "volcanoTitle": "Whakaari/White Island"}},
        {"type": "Feature", "geometry": {"type": "Point", "coordinates": [175.563, -39.281]},
         "properties": {"acc": "Green", "activity": "Minor volcanic unrest.", "hazards": "", "level": 1,
                        "volcanoID": "ruapehu", "volcanoTitle": "Ruapehu"}},
        {"type": "Feature", "geometry": {"type": "Point", "coordinates": [0, 0]},
         "properties": {"acc": "Green", "level": None, "volcanoID": "x", "volcanoTitle": "Broken"}},
    ],
})

# parts of wovodat.phivolcs.dost.gov.ph/bulletin/list-of-bulletin, state of 10 December 2026
PHIVOLCS = """
<div class="wrap-scroll"><span style="background-color:#41aae6;z-index:1">Alert Level Status:</span>
<div id="scroll-text">
<span class="tvo-scroll-level scroll-item">Taal - 1</span> <span class="kvo-scroll-level scroll-item">Kanlaon - 2</span>
<span class="mvo-scroll-level scroll-item">Mayon - 3</span> <span class="bvo-scroll-level scroll-item">Bulusan - 1</span>
<span class="pvo-scroll-level scroll-item">Pinatubo - 0</span>
</div></div>
<a href="/bulletin/activity-mvo?bid=15269" target="_blank"><p>BULKANG MAYON</p><p>Lowering (Filipino)</p></a>
<a href="/bulletin/activity-mvo?bid=15269&amp;lang=en" target="_blank"><p>MAYON VOLCANO</p><p>Lowering (English)</p></a>
<a href="/bulletin/activity-bvo?bid=15268&amp;lang=en" target="_blank"><p>Bulusan Volcano Summary</p></a>
<a href="/bulletin/activity-mvo?bid=15267&amp;lang=en" target="_blank"><p>Mayon Volcano Summary</p></a>
<a href="/bulletin/activity-kvo?bid=15266&amp;lang=en" target="_blank"><p>Kanlaon Volcano Summary</p></a>
"""

# Tokyo VAAC text page, state of 9 December 2026 (relayed from Anchorage)
TOKYO_TEXT = (
    '<div class="mtx"><!-- VAA Text Start -->FVFE01 RJTD 092134<BR>VAAAK1<BR>VA ADVISORY<BR>DTG: 20261209/2131Z<BR>'
    "VAAC: ANCHORAGE<BR>VOLCANO: SHEVELUCH 300270<BR>PSN: N5639 E161021<BR>AREA: KAMCHATKA PENINSULA<BR>"
    "SOURCE ELEV: 10768 FT AMSL<BR>ADVISORY NR: 2026/300<BR>INFO SOURCE: POES. HIMAWARI.<BR>"
    "ERUPTION DETAILS: VA CONTINUOUSLY OBS IN SATELLITE IMAGERY  <BR>OBS VA DTG: 09/2131Z<BR>"
    "OBS VA CLD: SFC/FL290 N6844 E15349 - N7010 E15945 - N6951 E16657 - <BR>N6750 E16622 - N6636 E15744 - N6844 E15349 MOV NW 15KT<BR>"
    "FCST VA CLD +6HR: NO VA EXP<BR>FCST VA CLD +12HR: NO VA EXP<BR>FCST VA CLD +18HR: NO VA EXP<BR>"
    "RMK: VA PARITIALLY OVBSCURED BY MET CLOUD. ...CC<BR>NXT ADVISORY: WILL BE ISSUED BY 20261210/0330Z<BR></div>"
)

# a Darwin advisory with forecasts and two layers (ICAO format)
DARWIN_PAGE = """
<h2>Volcanic Ash Advisories received in last 24 hours (Darwin)</h2>
<pre>FVAU01 ADRM 100035
VA ADVISORY
DTG: 20261210/0035Z
VAAC: DARWIN
VOLCANO: LEWOTOBI LAKI-LAKI 264180
PSN: S0832 E12246
AREA: INDONESIA
SUMMIT ELEV: 1584M
ADVISORY NR: 2026/412
INFO SOURCE: HIMAWARI-9, PVMBG
AVIATION COLOUR CODE: ORANGE
ERUPTION DETAILS: VA ERUPTION AT 20261210/0010Z TO FL150 OBS ON SATELLITE
OBS VA DTG: 10/0030Z
OBS VA CLD: SFC/FL100 S0832 E12246 - S0820 E12230 - S0835 E12210 - S0845 E12240 FL100/FL150 S0832 E12246 - S0815 E12215 - S0840 E12200 MOV W 20KT
FCST VA CLD +6 HR: 10/0630Z SFC/FL150 S0832 E12246 - S0810 E12150 - S0850 E12140 - S0845 E12240
FCST VA CLD +12 HR: 10/1230Z SFC/FL150 S0832 E12246 - S0805 E12100 - S0855 E12050 - S0845 E12240
FCST VA CLD +18 HR: 10/1830Z NO VA EXP
RMK: ASH DRIFTING TO THE WEST.
NXT ADVISORY: NO LATER THAN 20261210/0630Z
</pre>
"""

TOKYO_LIST = """
<table class="data2"><tbody>
<tr class="mtx" id="tr0"><td style="DISPLAY: none">2026/12/09 21:31:00</td><td>21:31 UTC, 09 Dec. 2026</td><td>SHEVELUCH</td><td>RUSSIA</td><td>2026/300</td>
<td id="bluelink" align="center"><a href="TextData/2026/20261209_30027000_0300_AN_Text.html">Text</a></td></tr>
<tr class="mtx" id="tr1"><td style="DISPLAY: none">2026/12/09 15:56:00</td><td>15:56 UTC, 09 Dec. 2026</td><td>SHEVELUCH</td><td>RUSSIA</td><td>2026/299</td>
<td id="bluelink" align="center"><a href="TextData/2026/20261209_30027000_0299_AN_Text.html">Text</a></td></tr>
<tr class="mtx" id="tr2"><td style="DISPLAY: none">2026/12/09 12:00:00</td><td>12:00 UTC, 09 Dec. 2026</td><td>SAKURAJIMA</td><td>JAPAN</td><td>2026/800</td>
<td id="bluelink" align="center"><a href="TextData/2026/20261209_28208000_0800_Text.html">Text</a></td></tr>
<tr class="mtx" id="tr3"><td style="DISPLAY: none">2026/12/08 01:00:00</td><td>01:00 UTC, 08 Dec. 2026</td><td>SUWANOSEJIMA</td><td>JAPAN</td><td>2026/700</td>
<td id="bluelink" align="center"><a href="TextData/2026/20261208_28203000_0700_Text.html">Text</a></td></tr>
</tbody></table>
"""

# parts of www.vmgd.gov.vu/geohazards/volcanoes, state of 10 December 2026
VMGD = """
<nav><a href="/geohazards/volcanoes/yasur">Yasur</a></nav>
<a class="px-5 py-4 rounded flex items-center gap-3 border" href="/geohazards/volcanoes/yasur"><div class="flex-1"><h3 class="font-semibold">Yasur, Tanna</h3><p class="mt-1 text-gray-500">Aerial</p></div><div class="flex items-center gap-3"><div class="rounded-full w-7 h-7"><span class="font-bold mt-0.5">2</span></div></div><svg viewBox="0 0 20 20"><path d="M8"></path></svg></a>
<a class="px-5 py-4 rounded flex items-center gap-3 border" href="/geohazards/volcanoes/manaro-voui"><div class="flex-1"><h3 class="font-semibold">Manaro Voui, Ambae</h3><p class="mt-1 text-gray-500">Aerial</p></div><div class="flex items-center gap-3"><div class="rounded-full w-7 h-7"><span class="font-bold mt-0.5">3</span></div></div></a>
<a class="px-5 py-4 rounded flex items-center gap-3 border" href="/geohazards/volcanoes/east-epi"><div class="flex-1"><h3 class="font-semibold">East Epi</h3><p class="mt-1 text-gray-500">Submarine</p></div><div class="flex items-center gap-3"><div class="rounded-full w-7 h-7"><span class="font-bold mt-0.5">1</span></div></div></a>
"""

# Washington VAAC list and a volcano page, state of 10 December 2026
WASHINGTON_LIST = """
<div align="right" class="column">
<a href="volcanoes/REVENTADOR.html">REVENTADOR ECUADOR</a><br>
<a href="volcanoes/PURACE.html">PURACE COLOMBIA</a><br>
<a href="volcanoes/FUEGO.html">FUEGO GUATEMALA</a><br>
<a href="volcanoes/REVENTADOR.html">REVENTADOR ECUADOR</a><br>
</div>
"""
WASHINGTON_PAGE = """<h3>Most Recent Advisory:</h3><PRE>
FVXX21 KNES 101006
VA ADVISORY
DTG: 20261210/1006Z
VAAC: WASHINGTON
VOLCANO: REVENTADOR 352010
PSN: S0004 W07739
AREA: ECUADOR
SOURCE ELEV: 11686 FT AMSL
ADVISORY NR: 2026/1316
INFO SOURCE: GOES-19. WEBCAM. NWP MODELS.
ERUPTION DETAILS: ONGOING VA EM
OBS VA DTG: 10/0930Z
OBS VA CLD: SFC/FL170 S0000 W07804 - S0004 W07739 - S0012 W07745 - S0007 W07812 - S0000 W07804 MOV W 10KT
FCST VA CLD +6 HR: 10/1530Z SFC/FL170 S0000 W07820 - S0004 W07739 - S0015 W07750 - S0010 W07830
FCST VA CLD +12 HR: 10/2130Z SFC/FL170 S0000 W07830 - S0004 W07739 - S0018 W07755 - S0012 W07840
FCST VA CLD +18 HR: 11/0330Z SFC/FL170 S0000 W07840 - S0004 W07739 - S0020 W07800 - S0015 W07850
RMK: VA EMISSIONS CONTINUE.
NXT ADVISORY: WILL BE ISSUED BY 20261210/1600Z
</PRE>"""


def test_vmgd():
    rows = {r["name"]: r for r in regional.parse_vmgd(VMGD)}
    assert set(rows) == {"Yasur", "Manaro Voui", "East Epi"}
    assert rows["Manaro Voui"]["level"] == 3 and rows["Manaro Voui"]["alert"] == "Volcanic Alert Level 3: minor eruption"
    assert rows["Yasur"]["level"] == 2 and rows["Yasur"]["lat"] == -19.532
    assert rows["Yasur"]["url"] == "https://www.vmgd.gov.vu/geohazards/volcanoes/yasur"
    assert rows["East Epi"]["level"] == 2 and rows["East Epi"]["country"] == "Vanuatu"


def test_washington():
    urls = vaac.washington_pages(WASHINGTON_LIST)
    assert urls == [
        "https://www.ospo.noaa.gov/products/atmosphere/vaac/volcanoes/REVENTADOR.html",
        "https://www.ospo.noaa.gov/products/atmosphere/vaac/volcanoes/PURACE.html",
        "https://www.ospo.noaa.gov/products/atmosphere/vaac/volcanoes/FUEGO.html",
    ]
    advs = vaac.parse_advisory_page(WASHINGTON_PAGE, urls[0])
    assert len(advs) == 1
    a = advs[0]
    assert a["volcano"] == "Reventador" and a["vaac"] == "Washington" and a["number"] == 352010
    assert a["lon"] < -77 and a["lat"] < 0
    assert [f["hours"] for f in a["forecast"]] == [6, 12, 18]
    assert a["forecast"][2]["time"] == "2026-12-11T03:30:00+00:00"
    assert a["obs"][0]["top_m"] == 5182


def test_geonet():
    rows = regional.parse_geonet(GEONET)
    assert [r["name"] for r in rows] == ["Taupo", "Whakaari/White Island", "Ruapehu"]
    white = rows[1]
    assert white["level"] == 2 and white["color"] == "YELLOW"
    assert white["alert"] == "Volcanic Alert Level 2: Moderate to heightened volcanic unrest"
    assert white["url"] == "https://www.geonet.org.nz/volcano/whiteisland"
    assert rows[0]["level"] == 1 and rows[2]["level"] == 2
    assert all(r["source"] == "geonet" and r["country"] == "New Zealand" for r in rows)


def test_phivolcs():
    rows = {r["name"]: r for r in regional.parse_phivolcs(PHIVOLCS)}
    assert set(rows) == {"Taal", "Kanlaon", "Mayon", "Bulusan", "Pinatubo"}
    assert rows["Mayon"]["level"] == 3
    assert rows["Mayon"]["alert"] == "PHIVOLCS Alert Level 3: magmatic unrest"
    # the newest English issuance is linked
    assert rows["Mayon"]["url"] == "https://wovodat.phivolcs.dost.gov.ph/bulletin/activity-mvo?bid=15269&lang=en"
    assert rows["Kanlaon"]["level"] == 2 and rows["Pinatubo"]["level"] == 1
    assert rows["Taal"]["url"] == regional.PHIVOLCS_URL
    assert rows["Kanlaon"]["lat"] == 10.412


def test_tokyo_advisory():
    advs = vaac.parse_advisory_page(TOKYO_TEXT, "https://www.data.jma.go.jp/vaac/data/TextData/x_Text.html")
    assert len(advs) == 1
    a = advs[0]
    assert a["volcano"] == "Sheveluch" and a["number"] == 300270 and a["vaac"] == "Anchorage"
    assert a["issued"] == "2026-12-09T21:31:00+00:00"
    assert abs(a["lat"] - 56.65) < 0.01 and abs(a["lon"] - 161.033) < 0.01
    assert len(a["obs"]) == 1 and a["obs"][0]["top_m"] == 8839 and a["obs"][0]["base_m"] == 0
    assert len(a["obs"][0]["poly"]) == 5
    assert a["toward_deg"] == 315 and a["speed_kt"] == 15
    assert a["forecast"] == []


def test_darwin_advisory():
    advs = vaac.parse_advisory_page(DARWIN_PAGE, vaac.DARWIN_URL)
    assert len(advs) == 1
    a = advs[0]
    assert a["volcano"] == "Lewotobi Laki-laki" and a["number"] == 264180
    assert [len(x["poly"]) for x in a["obs"]] == [4, 3]
    assert a["obs"][1]["base_m"] == 3048 and a["obs"][1]["top_m"] == 4572
    assert [f["hours"] for f in a["forecast"]] == [6, 12]
    assert a["forecast"][0]["time"] == "2026-12-10T06:30:00+00:00"
    assert a["forecast"][1]["layers"][0]["poly"][1] == [-8.083, 121.0]
    assert a["toward_deg"] == 270


def test_tokyo_list_newest_per_volcano():
    urls = vaac.tokyo_latest(TOKYO_LIST, NOW)
    assert urls == [
        "https://www.data.jma.go.jp/vaac/data/TextData/2026/20261209_30027000_0300_AN_Text.html",
        "https://www.data.jma.go.jp/vaac/data/TextData/2026/20261209_28208000_0800_Text.html",
    ]


def test_current_advisories():
    darwin = vaac.parse_advisory_page(DARWIN_PAGE)
    tokyo = vaac.parse_advisory_page(TOKYO_TEXT)
    # an older Darwin advisory for the same volcano is replaced by the newer one
    old = dict(darwin[0], issued="2026-12-09T20:00:00+00:00")
    cur = vaac.current_advisories([old, *darwin, *tokyo], NOW)
    assert [a["volcano"] for a in cur] == ["Lewotobi Laki-laki", "Sheveluch"]
    later = datetime(2026, 12, 10, 8, 0, tzinfo=timezone.utc)
    # later on, only forecasts still ahead are kept and the observed clouds are outdated
    cur = vaac.current_advisories([*darwin, *tokyo], later)
    assert len(cur) == 1 and cur[0]["obs"] == [] and [f["hours"] for f in cur[0]["forecast"]] == [12]
    assert vaac.current_advisories([*darwin, *tokyo], datetime(2026, 12, 10, 13, 0, tzinfo=timezone.utc)) == []
    # an advisory without any ash cloud ends the volcano's entry
    clear = dict(darwin[0], issued="2026-12-10T02:00:00+00:00", obs=[], forecast=[])
    assert [a["volcano"] for a in vaac.current_advisories([*darwin, clear], NOW)] == []


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
    print("ok")
