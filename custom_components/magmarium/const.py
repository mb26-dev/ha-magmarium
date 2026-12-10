"""Constants for Magmarium."""

from __future__ import annotations

DOMAIN = "magmarium"
VERSION = "0.2.3b2"

CONF_SOURCES = "sources"
CONF_WATCHED = "watched_volcanoes"

CONF_PLACES = "places"
CONF_RADIUS = "ash_radius_km"
CONF_FIRMS_KEY = "firms_map_key"
CONF_FIRE_RADIUS = "fire_radius_km"

SOURCE_MAGMA = "magma"
SOURCE_GVP_WEEKLY = "gvp_weekly"
SOURCE_OFFICIAL = "official"
SOURCE_SIGMET = "sigmet"
SOURCE_QUAKES = "quakes"
SOURCE_TSUNAMI = "tsunami"
SOURCE_ITALY = "italy"
SOURCE_SO2 = "so2"
SOURCES = [SOURCE_MAGMA, SOURCE_GVP_WEEKLY, SOURCE_OFFICIAL, SOURCE_ITALY, SOURCE_SIGMET, SOURCE_QUAKES, SOURCE_TSUNAMI, SOURCE_SO2]
SOURCE_LABELS = {
    SOURCE_MAGMA: "MAGMA Indonesia (PVMBG)",
    SOURCE_GVP_WEEKLY: "Smithsonian / USGS Weekly Volcanic Activity Report",
    SOURCE_OFFICIAL: "Official alert levels: USGS (US), Icelandic Met Office, JMA (Japan), GeoNet (New Zealand), PHIVOLCS (Philippines), VMGD (Vanuatu)",
    SOURCE_SIGMET: "Volcanic ash for aviation: SIGMETs and VAAC advisories with forecasts (Tokyo, Darwin, Washington)",
    SOURCE_QUAKES: "USGS earthquakes",
    SOURCE_TSUNAMI: "Tsunami warnings: NOAA (PTWC, NTWC) and BMKG InaTEWS",
    SOURCE_ITALY: "Italy: Civil Protection alert levels, INGV VONA notices and INGV earthquakes",
    SOURCE_SO2: "Sulfur dioxide (SO2) clouds from satellite (NASA, OMPS on NOAA-20)",
}
DEFAULT_SOURCES = list(SOURCES)
DEFAULT_WATCHED = ""
DEFAULT_PLACES = ["zone.home"]
DEFAULT_RADIUS = 150
DEFAULT_FIRMS_KEY = ""
# wildfires around home (needs the FIRMS key); 0 switches them off, 20000 covers the world
DEFAULT_FIRE_RADIUS = 1500

# MAGMA Indonesia (Center for Volcanology and Geological Hazard Mitigation, PVMBG)
MAGMA_VONA_URL = "https://magma.esdm.go.id/v1/vona"
MAGMA_LEVEL_URL = "https://magma.esdm.go.id/v1/gunung-api/tingkat-aktivitas"
MAGMA_HOME_URL = "https://magma.esdm.go.id"
# Smithsonian Global Volcanism Program
GVP_WEEKLY_URL = "https://volcano.si.edu/news/WeeklyVolcanoRSS.xml"
GVP_WEEKLY_PAGE = "https://volcano.si.edu/reports_weekly.cfm"
GVP_VOLCANO_URL = "https://volcano.si.edu/volcano.cfm?vn={number}"
GVP_CATALOG_URL = (
    "https://webservices.volcano.si.edu/geoserver/GVP-VOTW/ows?service=WFS&version=2.0.0"
    "&request=GetFeature&typeName=GVP-VOTW:Smithsonian_VOTW_Holocene_Volcanoes&outputFormat=application/json"
    "&propertyName=Volcano_Number,Volcano_Name,Country,Latitude,Longitude,Elevation,"
    "Last_Eruption_Year,Primary_Volcano_Type"
)
GVP_CATALOG_URL_FULL = (
    "https://webservices.volcano.si.edu/geoserver/GVP-VOTW/ows?service=WFS&version=2.0.0"
    "&request=GetFeature&typeName=GVP-VOTW:Smithsonian_VOTW_Holocene_Volcanoes&outputFormat=application/json"
)

# polling (minutes) - kept gentle, every source has its own backoff
UPDATE_INTERVAL_MINUTES = 5
MAGMA_VONA_MINUTES = 10
MAGMA_LEVEL_MINUTES = 60
GVP_WEEKLY_MINUTES = 6 * 60
CATALOG_DAYS = 30
BACKOFF_MINUTES = 60
SOURCE_DOWN_HOURS = 24
# single feeds by name, for repair issues that concern only one part of a source
FEED_LABELS = {
    "magma_levels": "MAGMA Indonesia (alert levels)",
    "magma_vona": "MAGMA Indonesia (VONA)",
    "gvp_weekly": "Smithsonian GVP weekly report",
    "usgs": "USGS (US)",
    "imo": "Icelandic Met Office",
    "jma": "JMA (Japan)",
    "sigmet": "Volcanic ash SIGMETs",
    "quakes": "USGS earthquakes",
    "dpc": "Italian Civil Protection (alert levels)",
    "ingv_vona": "INGV Etna Observatory (VONA)",
    "ingv_quakes": "INGV earthquakes (Italy)",
    "ingv_cams": "INGV cameras (Etna, Stromboli, Vulcano)",
    "geonet": "GeoNet (New Zealand)",
    "phivolcs": "PHIVOLCS (Philippines)",
    "vmgd": "VMGD (Vanuatu)",
    "vaac": "Volcanic Ash Advisory Centres (Tokyo, Darwin, Washington)",
    "so2": "NASA sulfur dioxide map",
}
# winds aloft for the ash drift simulation (Open-Meteo)
WIND_MINUTES = 60
OFFICIAL_MINUTES = 60
DPC_MINUTES = 60  # Italian Civil Protection: levels change rarely
INGV_VONA_MINUTES = 15
INGV_QUAKE_MINUTES = 15
INGV_CAMS_MINUTES = 10  # the image path changes with every picture
SIGMET_MINUTES = 15
VAAC_MINUTES = 15
# the daily sulfur dioxide map of the day before is complete in the morning (UTC)
SO2_MINUTES = 3 * 60
QUAKE_MINUTES = 15  # full refresh: USGS M4.5+ of the week and M2.5+ of the day
QUAKE_FAST_MINUTES = 2  # new quakes: USGS M2.5+ of the day (small file, updated by USGS every minute)
WIKI_DAYS = 30
CAMS_MINUTES = 6 * 60
TSUNAMI_MINUTES = 5
THERMAL_MINUTES = 3 * 60
# satellite hotspots older than this are not shown
THERMAL_MAX_HOURS = 48
FIRE_MINUTES = 60
# earthquakes counted by the "Earthquakes near home" sensor
QUAKE_HOME_KM = 2000
HISTORY_DAYS = 90

# a VONA ash cloud is shown as a live plume for this long, fading out
ASH_LIVE_HOURS = 4
# a reported eruption keeps the crater glowing for this long
ERUPTION_HOURS = 24
# VONAs older than this are ignored completely
VONA_MAX_AGE_DAYS = 120

LEVEL_KEYS = {0: "unknown", 1: "normal", 2: "advisory", 3: "watch", 4: "warning"}
LEVEL_LABELS = {0: "Unknown", 1: "Normal", 2: "Advisory", 3: "Watch", 4: "Warning"}
COLOR_LEVEL = {"GREEN": 1, "YELLOW": 2, "ORANGE": 3, "RED": 4}

# Earth imagery for the globe view, NASA Earth Observatory (credit "NASA Earth Observatory").
# Downloaded at runtime, not shipped. Re-used from Orbitarium when that is installed.
EARTH_DAY_URL = (
    "https://assets.science.nasa.gov/content/dam/science/esd/eo/images/bmng/"
    "bmng-topography-bathymetry/{month_name}/world.topo.bathy.2004{month:02d}.3x5400x2700.jpg"
)
EARTH_DAY_FALLBACK_MONTH = 9
EARTH_NIGHT_URL = (
    "https://assets.science.nasa.gov/content/dam/science/esd/eo/images/imagerecords/"
    "144000/144898/BlackMarble_2016_01deg.jpg"
)
EARTH_DIR = "magmarium"
# daily sulfur dioxide map (NASA GIBS, OMPS on NOAA-20, middle troposphere: volcanic plumes),
# a transparent equirectangular image laid over the globe
SO2_LAYER = "OMPS_NOAA20_SO2_Middle_Troposphere"
SO2_URL = (
    "https://gibs.earthdata.nasa.gov/wms/epsg4326/best/wms.cgi?SERVICE=WMS&REQUEST=GetMap&VERSION=1.3.0"
    "&LAYERS={layer}&CRS=EPSG:4326&BBOX=-90,-180,90,180&WIDTH=2048&HEIGHT=1024"
    "&FORMAT=image/png&TRANSPARENT=TRUE&TIME={date}"
)
SO2_PAGE = "https://so2.gsfc.nasa.gov/"
SO2_FILE = "so2.png"
ORBITARIUM_EARTH_DIR = "orbitarium"

STORAGE_VERSION = 1
STORAGE_KEY = f"{DOMAIN}.cache"

URL_VOLCANOES = "/api/magmarium/volcanoes"
URL_HISTORY = "/api/magmarium/history"
URL_EARTH = "/api/magmarium/earth/{kind}"
URL_FRONTEND = "/magmarium/frontend"
CARD_FILE = "magmarium-card.js"

SIGNAL_UPDATED = f"{DOMAIN}_updated"
