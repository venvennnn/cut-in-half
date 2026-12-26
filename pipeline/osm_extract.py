"""Read OSM PBF extracts into GeoDataFrames."""
from __future__ import annotations

from collections.abc import Iterable

import geopandas as gpd
import osmium
from shapely.geometry import LineString, Point

from pipeline.geo import project_xy
from pipeline.names import classify_osm, osm_school_level
from pipeline.paths import CRS_UTM, CRS_WGS84, OSM_EXTRACTS


def ref_tokens(ref: str) -> set[str]:
    raw = (ref or "").upper().replace(" ", "").replace("-", "")
    parts = []
    for chunk in raw.replace(",", ";").split(";"):
        if chunk:
            parts.append(chunk)
    return set(parts)


def way_matches_ref(ref: str, wanted: Iterable[str]) -> bool:
    tokens = ref_tokens(ref)
    want = {w.upper().replace(" ", "").replace("-", "") for w in wanted}
    return bool(tokens & want)


class _WayHandler(osmium.SimpleHandler):
    def __init__(self, refs: set[str] | None, highways: set[str] | None, extra_tags=None):
        super().__init__()
        self.refs = refs
        self.highways = highways
        self.extra_tags = extra_tags or (lambda tags: False)
        self.rows = []

    def way(self, w):
        hw = w.tags.get("highway")
        tags = {t.k: t.v for t in w.tags}
        keep = False
        if self.highways and hw in self.highways:
            if self.refs is None or way_matches_ref(w.tags.get("ref", ""), self.refs):
                keep = True
        if self.extra_tags(tags):
            keep = True
        if not keep:
            return
        try:
            coords = [(n.lon, n.lat) for n in w.nodes]
        except osmium.InvalidLocationError:
            return
        if len(coords) < 2:
            return
        self.rows.append(
            {
                "osm_id": w.id,
                "highway": hw,
                "ref": w.tags.get("ref", ""),
                "name": w.tags.get("name", ""),
                "oneway": w.tags.get("oneway", ""),
                "bridge": w.tags.get("bridge", ""),
                "tunnel": w.tags.get("tunnel", ""),
                "layer": w.tags.get("layer", ""),
                "crossing": w.tags.get("crossing", ""),
                "geometry": LineString(coords),
            }
        )


class _NodeHandler(osmium.SimpleHandler):
    def __init__(self):
        super().__init__()
        self.places = []
        self.crossings = []

    def _point(self, lon, lat):
        return Point(lon, lat)

    def node(self, n):
        tags = {t.k: t.v for t in n.tags}
        if not tags:
            return
        lon, lat = n.lon, n.lat
        hw = tags.get("highway")
        if hw in {"crossing", "traffic_signals", "bus_stop"} or tags.get("crossing"):
            self.crossings.append(
                {
                    "osm_id": n.id,
                    "osm_type": "node",
                    "highway": hw or "",
                    "crossing": tags.get("crossing", ""),
                    "name": tags.get("name", ""),
                    "geometry": self._point(lon, lat),
                }
            )
        kind = classify_osm(tags)
        school_level = osm_school_level(tags) if tags.get("amenity") == "school" else ""
        place = tags.get("place", "")
        if kind or school_level == "school_unknown" or place in {
            "village",
            "hamlet",
            "suburb",
            "neighbourhood",
            "town",
            "city",
        }:
            self.places.append(
                {
                    "osm_id": n.id,
                    "osm_type": "node",
                    "name": tags.get("name", ""),
                    "amenity": tags.get("amenity", ""),
                    "place": place,
                    "kind": kind or ("school_unknown" if school_level == "school_unknown" else ""),
                    "school_level": school_level,
                    "geometry": self._point(lon, lat),
                }
            )

    def way(self, w):
        tags = {t.k: t.v for t in w.tags}
        hw = tags.get("highway")
        amenity = tags.get("amenity")
        if hw not in {"footway", "path", "steps", "pedestrian"} and amenity not in {
            "school",
            "college",
            "university",
            "hospital",
            "clinic",
            "marketplace",
            "bus_station",
        }:
            return
        try:
            coords = [(n.lon, n.lat) for n in w.nodes]
        except osmium.InvalidLocationError:
            return
        if not coords:
            return
        lon = sum(c[0] for c in coords) / len(coords)
        lat = sum(c[1] for c in coords) / len(coords)
        if hw in {"footway", "path", "steps", "pedestrian"}:
            self.crossings.append(
                {
                    "osm_id": w.id,
                    "osm_type": "way",
                    "highway": hw,
                    "crossing": tags.get("crossing", ""),
                    "name": tags.get("name", ""),
                    "geometry": LineString(coords) if len(coords) >= 2 else Point(lon, lat),
                }
            )
        kind = classify_osm(tags)
        school_level = osm_school_level(tags) if amenity == "school" else ""
        if kind or school_level == "school_unknown":
            self.places.append(
                {
                    "osm_id": w.id,
                    "osm_type": "way",
                    "name": tags.get("name", ""),
                    "amenity": amenity or "",
                    "place": tags.get("place", ""),
                    "kind": kind or "school_unknown",
                    "school_level": school_level,
                    "geometry": Point(lon, lat),
                }
            )


def _gdf(rows, geom_col="geometry"):
    if not rows:
        return gpd.GeoDataFrame(geometry=[], crs=CRS_WGS84)
    gdf = gpd.GeoDataFrame(rows, geometry=geom_col, crs=CRS_WGS84)
    return gdf


def load_nh_ways(states: list[str], refs: set[str]) -> gpd.GeoDataFrame:
    rows = []
    for state in states:
        path = OSM_EXTRACTS[state]
        h = _WayHandler(refs=refs, highways={"motorway", "trunk", "motorway_link", "trunk_link"})
        h.apply_file(str(path), locations=True)
        for r in h.rows:
            r["state"] = state
            rows.append(r)
    gdf = _gdf(rows)
    if len(gdf):
        gdf = gdf.to_crs(CRS_UTM)
    return gdf


def load_places_and_crossings(states: list[str]) -> tuple[gpd.GeoDataFrame, gpd.GeoDataFrame]:
    places, crossings = [], []
    for state in states:
        h = _NodeHandler()
        h.apply_file(str(OSM_EXTRACTS[state]), locations=True)
        for r in h.places:
            r["state"] = state
            places.append(r)
        for r in h.crossings:
            r["state"] = state
            crossings.append(r)
    pg = _gdf(places)
    cg = _gdf(crossings)
    if len(pg):
        pg = pg.to_crs(CRS_UTM)
    if len(cg):
        cg = cg.to_crs(CRS_UTM)
    return pg, cg


def load_highways(states: list[str]) -> gpd.GeoDataFrame:
    rows = []
    highways = {
        "motorway",
        "trunk",
        "primary",
        "secondary",
        "tertiary",
        "unclassified",
        "residential",
        "living_street",
        "service",
        "motorway_link",
        "trunk_link",
        "primary_link",
        "secondary_link",
        "tertiary_link",
    }
    for state in states:
        h = _WayHandler(refs=None, highways=highways)
        h.apply_file(str(OSM_EXTRACTS[state]), locations=True)
        for r in h.rows:
            r["state"] = state
            rows.append(r)
    gdf = _gdf(rows)
    if len(gdf):
        gdf = gdf.to_crs(CRS_UTM)
    return gdf
