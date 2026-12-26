from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
OUTPUTS = ROOT / "outputs"
OSM_DIR = RAW / "osm"
WORLDPOP_DIR = RAW / "worldpop"
REVIEW = ROOT / "review"
CHECKS = ROOT / "checks"
REFERENCE = ROOT / "reference"

CRS_WGS84 = "EPSG:4326"
CRS_UTM = "EPSG:32645"

STATES = ("Odisha", "Jharkhand", "West_Bengal")
OSM_EXTRACTS = {
    "Odisha": OSM_DIR / "odisha-latest.osm.pbf",
    "Jharkhand": OSM_DIR / "jharkhand-latest.osm.pbf",
    "West_Bengal": OSM_DIR / "west_bengal-latest.osm.pbf",
}
OSM_URLS = {
    "Odisha": "https://download.openstreetmap.fr/extracts/asia/india/odisha-latest.osm.pbf",
    "Jharkhand": "https://download.openstreetmap.fr/extracts/asia/india/jharkhand-latest.osm.pbf",
    "West_Bengal": "https://download.openstreetmap.fr/extracts/asia/india/west_bengal-latest.osm.pbf",
}
WORLDPOP_URL = (
    "https://data.worldpop.org/GIS/Population/Global_2000_2020_Constrained/"
    "2020/BSGM/IND/ind_ppp_2020_constrained.tif"
)
WORLDPOP_TIF = WORLDPOP_DIR / "ind_ppp_2020_constrained.tif"
