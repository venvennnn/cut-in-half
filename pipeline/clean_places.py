"""Load PMGSY settlements and facilities, drop near-duplicates, add OSM places."""
from __future__ import annotations

import json
import zipfile
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path

import geopandas as gpd
import pandas as pd
import shapefile
from shapely.geometry import Point

from pipeline.geo import project_xy
from pipeline.names import classify_pmgsy
from pipeline.osm_extract import load_places_and_crossings
from pipeline.paths import CRS_UTM, CRS_WGS84, OUTPUTS, PROCESSED, RAW, STATES

HAB_ZIP = {
    "Odisha": RAW / "pmgsy_habitation_Odisha.zip",
    "Jharkhand": RAW / "pmgsy_habitation_Jharkhand.zip",
    "West_Bengal": RAW / "pmgsy_habitation_West_Bengal.zip",
}
FAC_ZIP = {
    "Odisha": RAW / "pmgsy_facilities_Odisha.zip",
    "Jharkhand": RAW / "pmgsy_facilities_Jharkhand.zip",
    "West_Bengal": RAW / "pmgsy_facilities_West_Bengal.zip",
}


def _extract_shp(zip_path: Path, dest: Path) -> Path:
    dest.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path) as zf:
        zf.extractall(dest)
    shps = list(dest.rglob("*.shp"))
    if not shps:
        raise FileNotFoundError(f"No shapefile in {zip_path}")
    return shps[0]


def _as_int(value, default=None):
    if value in (None, ""):
        return default
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _read_points(shp: Path) -> list[tuple[Point, dict]]:
    reader = shapefile.Reader(str(shp), encoding="latin-1", encodingErrors="replace")
    rows = []
    for sr in reader.iterShapeRecords():
        if sr.shape.shapeType == 0 or not sr.shape.points:
            continue
        lon, lat = sr.shape.points[0][:2]
        if lon is None or lat is None:
            continue
        try:
            lon = float(lon); lat = float(lat)
        except (TypeError, ValueError):
            continue
        if not (-180 <= lon <= 180 and -90 <= lat <= 90):
            continue
        rec = sr.record.as_dict()
        rows.append((Point(lon, lat), rec))
    return rows


def load_settlements() -> gpd.GeoDataFrame:
    rows = []
    tmp = PROCESSED / "shp"
    for state in STATES:
        shp = _extract_shp(HAB_ZIP[state], tmp / f"hab_{state}")
        for geom, rec in _read_points(shp):
            rows.append(
                {
                    "hab_id": _as_int(rec["HAB_ID"], -1),
                    "state_id": _as_int(rec["STATE_ID"], -1),
                    "district_id": _as_int(rec["DISTRICT_I"], -1),
                    "block_id": _as_int(rec["BLOCK_ID"], -1),
                    "name": str(rec["HAB_NAME"] or "").strip(),
                    "population": _as_int(rec["TOT_POPULA"], 0),
                    "state": state,
                    "source": "pmgsy",
                    "geometry": geom,
                }
            )
    gdf = gpd.GeoDataFrame(rows, geometry="geometry", crs=CRS_WGS84).to_crs(CRS_UTM)
    gdf = gdf[gdf.geometry.notna() & gdf.geometry.is_valid & gdf.geometry.x.notna() & gdf.geometry.y.notna()].copy()
    gdf["uid"] = gdf["state"] + ":" + gdf["hab_id"].astype(str)
    return gdf


def load_facilities() -> tuple[gpd.GeoDataFrame, pd.DataFrame]:
    kept = []
    unmatched = Counter()
    tmp = PROCESSED / "shp"
    n_before = 0
    for state in STATES:
        shp = _extract_shp(FAC_ZIP[state], tmp / f"fac_{state}")
        for geom, rec in _read_points(shp):
            n_before += 1
            desc = str(rec.get("FAC_DESC", "")).strip()
            cat = str(rec.get("FAC_CATEGO", "")).strip()
            kind = classify_pmgsy(desc, cat)
            if kind is None:
                unmatched[(state, cat, desc)] += 1
                continue
            kept.append(
                {
                    "facility_id": _as_int(rec["FACILITY_I"], -1),
                    "hab_id": _as_int(rec.get("HAB_ID")),
                    "name": desc,
                    "category": cat,
                    "kind": kind,
                    "state": state,
                    "source": "pmgsy",
                    "geometry": geom,
                }
            )
    gdf = gpd.GeoDataFrame(kept, geometry="geometry", crs=CRS_WGS84).to_crs(CRS_UTM)
    gdf = gdf[gdf.geometry.notna() & gdf.geometry.is_valid & gdf.geometry.x.notna() & gdf.geometry.y.notna()].copy()
    unmatched_df = pd.DataFrame(
        [
            {"state": s, "category": c, "fac_desc": d, "count": n}
            for (s, c, d), n in unmatched.most_common()
        ]
    )
    return gdf, unmatched_df, n_before


def drop_near_duplicates(settlements: gpd.GeoDataFrame) -> tuple[gpd.GeoDataFrame, pd.DataFrame]:
    """Same population, within 1.5 km, name similarity at least 0.7. Keep one."""
    from collections import defaultdict

    cell = 1500.0
    removed = []
    keep_idx = []
    for state, group in settlements.groupby("state", sort=False):
        order = group.sort_values(["population", "hab_id"], ascending=[False, True])
        buckets = defaultdict(list)
        kept_rows = []
        for idx, row in order.iterrows():
            drop = False
            match_uid = None
            match_name = None
            match_sim = None
            match_dist = None
            gx, gy = int(row.geometry.x // cell), int(row.geometry.y // cell)
            for dx in (-1, 0, 1):
                if drop:
                    break
                for dy in (-1, 0, 1):
                    for j in buckets[(gx + dx, gy + dy)]:
                        prev = kept_rows[j]
                        if prev["population"] != row["population"]:
                            continue
                        dist = prev.geometry.distance(row.geometry)
                        if dist >= 1500:
                            continue
                        sim = SequenceMatcher(None, prev["name"].lower(), row["name"].lower()).ratio()
                        if sim >= 0.7:
                            drop = True
                            match_uid = prev["uid"]
                            match_name = prev["name"]
                            match_sim = sim
                            match_dist = dist
                            break
                    if drop:
                        break
            if drop:
                removed.append(
                    {
                        "state": state,
                        "removed_uid": row["uid"],
                        "removed_hab_id": row["hab_id"],
                        "removed_name": row["name"],
                        "kept_uid": match_uid,
                        "kept_name": match_name,
                        "population": row["population"],
                        "distance_m": round(match_dist, 1),
                        "name_similarity": round(match_sim, 3),
                    }
                )
            else:
                buckets[(gx, gy)].append(len(kept_rows))
                kept_rows.append(row)
                keep_idx.append(idx)
    cleaned = settlements.loc[keep_idx].copy()
    log = pd.DataFrame(removed)
    return cleaned, log


def merge_osm_places(pmgsy: gpd.GeoDataFrame, osm: gpd.GeoDataFrame) -> tuple[gpd.GeoDataFrame, gpd.GeoDataFrame]:
    """Add OSM places of the five types. Merge when same type and within 150 m."""
    unknown = osm[osm["kind"] == "school_unknown"].copy() if len(osm) else osm
    osm_kept = osm[osm["kind"].isin(["high school", "college", "health", "market", "bus stop"])].copy()
    extra = []
    merged_n = 0
    if len(osm_kept) and len(pmgsy):
        sindex = pmgsy.sindex
        for _, row in osm_kept.iterrows():
            hits = list(sindex.intersection(row.geometry.buffer(150).bounds))
            matched = False
            for i in hits:
                other = pmgsy.iloc[i]
                if other["kind"] == row["kind"] and other.geometry.distance(row.geometry) <= 150:
                    matched = True
                    merged_n += 1
                    break
            if not matched:
                extra.append(
                    {
                        "facility_id": f"osm:{row['osm_type']}:{row['osm_id']}",
                        "hab_id": None,
                        "name": row["name"] or row["amenity"] or row["kind"],
                        "category": row["amenity"],
                        "kind": row["kind"],
                        "state": row["state"],
                        "source": "osm",
                        "geometry": row.geometry,
                    }
                )
    elif len(osm_kept):
        for _, row in osm_kept.iterrows():
            extra.append(
                {
                    "facility_id": f"osm:{row['osm_type']}:{row['osm_id']}",
                    "hab_id": None,
                    "name": row["name"] or row["kind"],
                    "category": row["amenity"],
                    "kind": row["kind"],
                    "state": row["state"],
                    "source": "osm",
                    "geometry": row.geometry,
                }
            )
    extra_gdf = gpd.GeoDataFrame(extra, geometry="geometry", crs=CRS_UTM) if extra else pmgsy.iloc[0:0].copy()
    combined = pd.concat([pmgsy, extra_gdf], ignore_index=True)
    combined = gpd.GeoDataFrame(combined, geometry="geometry", crs=CRS_UTM)
    combined.attrs["osm_merged"] = merged_n
    combined.attrs["osm_added"] = len(extra)
    return combined, unknown


def counts_table(settlements_before, settlements_after, fac_before_n, facilities, osm_places) -> pd.DataFrame:
    rows = []
    rows.append(
        {
            "item": "settlements",
            "source": "pmgsy",
            "kind": "all",
            "before": int(len(settlements_before)),
            "after": int(len(settlements_after)),
        }
    )
    for kind, n in facilities.groupby("kind").size().items():
        src_counts = facilities[facilities["kind"] == kind]["source"].value_counts().to_dict()
        rows.append(
            {
                "item": "facilities",
                "source": "combined",
                "kind": kind,
                "before": None,
                "after": int(n),
                "pmgsy": int(src_counts.get("pmgsy", 0)),
                "osm": int(src_counts.get("osm", 0)),
            }
        )
    rows.append(
        {
            "item": "facilities",
            "source": "pmgsy",
            "kind": "all_raw",
            "before": int(fac_before_n),
            "after": int((facilities["source"] == "pmgsy").sum()),
        }
    )
    if len(osm_places):
        for kind, n in osm_places["kind"].value_counts().items():
            rows.append(
                {
                    "item": "osm_places_raw",
                    "source": "osm",
                    "kind": kind or "other",
                    "before": int(n),
                    "after": int(n),
                }
            )
    return pd.DataFrame(rows)


def main() -> None:
    PROCESSED.mkdir(parents=True, exist_ok=True)
    OUTPUTS.mkdir(parents=True, exist_ok=True)
    print("loading settlements", flush=True)
    settlements = load_settlements()
    print("settlements", len(settlements), flush=True)
    facilities, unmatched, fac_before_n = load_facilities()
    print("facilities classified", len(facilities), "raw", fac_before_n, flush=True)
    cleaned, dup_log = drop_near_duplicates(settlements)
    print("after dedup", len(cleaned), "removed", len(dup_log), flush=True)
    print("loading OSM places", flush=True)
    osm_places, osm_crossings = load_places_and_crossings(["Odisha", "Jharkhand", "West_Bengal"])
    print("osm places", len(osm_places), "crossings", len(osm_crossings), flush=True)
    combined, unknown_schools = merge_osm_places(facilities, osm_places)

    settlements.to_file(PROCESSED / "settlements_raw.gpkg", driver="GPKG")
    cleaned.to_file(PROCESSED / "settlements.gpkg", driver="GPKG")
    facilities.to_file(PROCESSED / "facilities_pmgsy.gpkg", driver="GPKG")
    combined.to_file(PROCESSED / "facilities.gpkg", driver="GPKG")
    osm_places.to_file(PROCESSED / "osm_places.gpkg", driver="GPKG")
    osm_crossings.to_file(PROCESSED / "osm_crossings.gpkg", driver="GPKG")
    unknown_schools.to_file(PROCESSED / "osm_schools_unknown.gpkg", driver="GPKG")

    dup_log.to_csv(OUTPUTS / "duplicates_removed.csv", index=False)
    unmatched.to_csv(OUTPUTS / "unclassified_facilities.csv", index=False)
    unknown_schools.drop(columns="geometry").to_csv(OUTPUTS / "osm_schools_level_unknown.csv", index=False)

    counts = counts_table(settlements, cleaned, fac_before_n, combined, osm_places)
    counts.to_csv(OUTPUTS / "place_counts.csv", index=False)

    summary = {
        "settlements_raw": int(len(settlements)),
        "settlements_after_dedup": int(len(cleaned)),
        "duplicates_removed": int(len(dup_log)),
        "pmgsy_facilities_raw": int(fac_before_n),
        "pmgsy_facilities_classified": int(len(facilities)),
        "facilities_combined": int(len(combined)),
        "osm_places": int(len(osm_places)),
        "osm_schools_level_unknown": int(len(unknown_schools)),
        "by_kind": combined["kind"].value_counts().to_dict() if len(combined) else {},
        "by_source": combined["source"].value_counts().to_dict() if len(combined) else {},
        "settlements_by_state_raw": settlements["state"].value_counts().to_dict(),
        "settlements_by_state_clean": cleaned["state"].value_counts().to_dict(),
    }
    (OUTPUTS / "place_clean_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    print(counts.to_string(index=False))


if __name__ == "__main__":
    main()
