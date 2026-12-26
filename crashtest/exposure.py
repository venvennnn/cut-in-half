"""Build 500 m NH-2 segments and the exposure measures. No crash model here."""
from __future__ import annotations

import json

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.windows import from_bounds
from shapely.geometry import Point

from pipeline.across import analyse_stretch, load_line
from pipeline.geo import side_of_line, unproject_xy
from pipeline.paths import CRS_UTM, OUTPUTS, PROCESSED, WORLDPOP_TIF

START_KM = 398.24
PUBLISHED_KM = 122.88


def load_nh2():
    return load_line("NH2")


def segment_table(line, width_m=500.0) -> pd.DataFrame:
    rows = []
    n = int(np.ceil(line.length / width_m))
    for i in range(n):
        a = i * width_m
        b = min(line.length, (i + 1) * width_m)
        mid = line.interpolate((a + b) / 2)
        lon, lat = unproject_xy(mid.x, mid.y)
        rows.append(
            {
                "segment_id": i,
                "start_m": a,
                "end_m": b,
                "mid_m": (a + b) / 2,
                "published_km": START_KM + ((a + b) / 2) / line.length * PUBLISHED_KM,
                "x": mid.x,
                "y": mid.y,
                "lon": lon,
                "lat": lat,
            }
        )
    return pd.DataFrame(rows)


def worldpop_bands(segments: pd.DataFrame) -> pd.DataFrame:
    if not WORLDPOP_TIF.exists():
        segments["worldpop_ok"] = False
        return segments
    with rasterio.open(WORLDPOP_TIF) as src:
        vals = {k: [] for k in ("pop_0_250", "pop_250_500", "pop_500_1000")}
        for rec in segments.itertuples():
            # sample a local window in WGS84
            # 1 km ~ 0.01 deg
            window = from_bounds(rec.lon - 0.015, rec.lat - 0.015, rec.lon + 0.015, rec.lat + 0.015, src.transform)
            data = src.read(1, window=window, boundless=True, fill_value=0)
            transform = src.window_transform(window)
            p0 = p1 = p2 = 0.0
            if data.size:
                rows, cols = np.where(np.isfinite(data) & (data > 0))
                for r, c in zip(rows, cols):
                    lon, lat = rasterio.transform.xy(transform, r, c, offset="center")
                    # distance in metres via UTM point
                    from pipeline.geo import project_xy

                    x, y = project_xy(lon, lat)
                    d = ((x - rec.x) ** 2 + (y - rec.y) ** 2) ** 0.5
                    pop = float(data[r, c])
                    if d <= 250:
                        p0 += pop
                    elif d <= 500:
                        p1 += pop
                    elif d <= 1000:
                        p2 += pop
            vals["pop_0_250"].append(p0)
            vals["pop_250_500"].append(p1)
            vals["pop_500_1000"].append(p2)
    for k, v in vals.items():
        segments[k] = v
    segments["worldpop_ok"] = True
    return segments


def add_junctions_and_towns(segs: pd.DataFrame, line) -> pd.DataFrame:
    """Present-day junctions and towns. These are not the 2015-2017 crossings."""
    from pipeline.osm_extract import load_highways

    places = gpd.read_file(PROCESSED / "osm_places.gpkg")
    towns = places[places["place"].isin(["town", "city"])].copy()
    towns = towns[towns.distance(line) <= 2500]

    highways = load_highways(["Jharkhand", "West_Bengal"])
    if len(highways):
        highways = highways[highways.distance(line) <= 40].copy()
        # Drop the NH carriageways themselves.
        ref = highways["ref"].fillna("").str.upper().str.replace(" ", "").str.replace("-", "")
        highways = highways[~ref.str.contains("NH19|NH2") & ~highways["highway"].isin(["motorway", "trunk", "motorway_link", "trunk_link"])]
    junction_m = []
    if len(highways):
        for geom in highways.geometry:
            if geom is None or geom.is_empty:
                continue
            # Sample the side road and keep points that meet the centre line.
            length = geom.length
            step = 20.0
            d = 0.0
            hit = None
            while d <= length:
                p = geom.interpolate(d)
                if p.distance(line) <= 30:
                    hit = line.project(p)
                    break
                d += step
            if hit is not None:
                junction_m.append(hit)
    junction_m = sorted(junction_m)
    clustered = []
    for m in junction_m:
        if not clustered or m - clustered[-1] > 80:
            clustered.append(m)

    junctions = []
    town_flags = []
    for rec in segs.itertuples():
        junctions.append(int(sum(rec.start_m <= m < rec.end_m for m in clustered)))
        mid = Point(rec.x, rec.y)
        town_flags.append(int(len(towns) > 0 and float(towns.distance(mid).min()) <= 2000))
    segs = segs.copy()
    segs["junctions"] = junctions
    segs["town"] = town_flags
    segs["junction_note"] = "present-day OSM side roads meeting the centre line; not 2015-2017 crossings"
    return segs


def main() -> None:
    OUTPUTS.mkdir(parents=True, exist_ok=True)
    line = load_nh2()
    settlements = gpd.read_file(PROCESSED / "settlements.gpkg")
    facilities = gpd.read_file(PROCESSED / "facilities.gpkg")
    facilities = facilities[facilities.geometry.is_valid]
    result = analyse_stretch(line, settlements, facilities, "NH-2 Barwa-Adda to Panagarh", drop_ends_m=0)
    result["pairs"].to_csv(OUTPUTS / "across_nh2_pairs.csv", index=False)
    result["summary"].to_csv(OUTPUTS / "across_nh2.csv", index=False)

    segs = segment_table(line, 500)
    pairs = result["pairs"]
    shares = []
    pops = []
    places_500 = []
    cut_uids = set(
        pairs.loc[(pairs.nearest_m <= 3000) & (pairs.nearest_across), "uid"]
    ) if len(pairs) else set()
    for rec in segs.itertuples():
        mid = Point(rec.x, rec.y)
        pop = 0
        cut = 0
        for h in result["homes"]:
            if h["geometry"].distance(mid) <= 1000:
                pop += h["population"]
                if h["uid"] in cut_uids:
                    cut += h["population"]
        shares.append(cut / pop if pop else 0.0)
        pops.append(pop)
        nplaces = 0
        if len(result["places"]):
            nplaces = int((result["places"].distance(mid) <= 500).sum())
        places_500.append(nplaces)
    segs["pmgsy_people_1km"] = pops
    segs["share_across"] = shares
    segs["places_500m"] = places_500

    segs = add_junctions_and_towns(segs, line)
    segs = worldpop_bands(segs)
    segs.to_csv(OUTPUTS / "nh2_segments_500m.csv", index=False)
    summary = {
        "line_km": round(line.length / 1000, 3),
        "published_km": PUBLISHED_KM,
        "length_minus_published_km": round(line.length / 1000 - PUBLISHED_KM, 3),
        "segments_500m": int(len(segs)),
        "worldpop_ok": bool(segs["worldpop_ok"].iloc[0]) if len(segs) else False,
        "settlements_within_1km": len(result["homes"]),
        "people_within_1km": int(sum(h["population"] for h in result["homes"])),
    }
    (OUTPUTS / "nh2_exposure_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
