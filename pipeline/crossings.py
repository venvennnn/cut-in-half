"""Possible crossing points on NH-16, and generous versus strict walks.

Every point found here is mapped and not checked. A person has to confirm it.
A gap in the median is recorded and is not treated as a safe crossing.
"""
from __future__ import annotations

import json

import geopandas as gpd
import pandas as pd
from shapely.geometry import Point

from pipeline.across import load_line
from pipeline.geo import unproject_xy
from pipeline.osm_extract import load_highways
from pipeline.paths import OUTPUTS, PROCESSED
from pipeline.road_model import foresight_line
from pipeline.geo import slice_line

BEND = 1.3
CAP_M = 5000.0
SEARCH_M = 5000.0
MEET_M = 30.0


def reference_line():
    nh16 = load_line("NH16")
    fs = foresight_line()
    a = nh16.project(Point(fs.coords[0]))
    b = nh16.project(Point(fs.coords[-1]))
    origin = min(a, b)
    return slice_line(nh16, min(a, b), max(a, b)), origin, nh16


def cluster(points: list[dict], gap_m: float = 40.0) -> list[dict]:
    points = sorted(points, key=lambda r: r["chain_m"])
    kept = []
    for row in points:
        if kept and row["chain_m"] - kept[-1]["chain_m"] <= gap_m and row["kind"] == kept[-1]["kind"]:
            continue
        kept.append(row)
    return kept


def find_crossings(line, origin_m: float) -> pd.DataFrame:
    rows = []
    mapped = gpd.read_file(PROCESSED / "osm_crossings.gpkg")
    if len(mapped):
        mapped = mapped[mapped.geometry.distance(line) <= 40]
        for rec in mapped.itertuples():
            geom = rec.geometry
            pt = geom if geom.geom_type == "Point" else geom.interpolate(0.5, normalized=True)
            if pt.distance(line) > 40:
                continue
            chain = line.project(pt)
            lon, lat = unproject_xy(pt.x, pt.y)
            label = "mapped crossing"
            if rec.highway not in {"crossing", "traffic_signals"} and not rec.crossing:
                continue
            rows.append(
                {
                    "kind": label,
                    "status": "mapped, not checked",
                    "osm_id": rec.osm_id,
                    "highway": rec.highway,
                    "name": rec.name,
                    "chain_m": chain,
                    "km_along_our_line": round((origin_m + chain) / 1000, 3),
                    "lon": round(lon, 6),
                    "lat": round(lat, 6),
                    "median_gap": False,
                }
            )

    roads = load_highways(["Odisha"])
    if len(roads):
        roads = roads[roads.distance(line) <= 40].copy()
        ref = roads["ref"].fillna("").str.upper().str.replace(" ", "").str.replace("-", "")
        roads = roads[~ref.str.contains("NH16")]
        for rec in roads.itertuples():
            geom = rec.geometry
            if geom is None or geom.is_empty:
                continue
            hit = None
            d = 0.0
            while d <= geom.length:
                p = geom.interpolate(d)
                if p.distance(line) <= MEET_M:
                    hit = p
                    break
                d += 15.0
            if hit is None and geom.distance(line) <= MEET_M:
                hit = geom.interpolate(geom.project(line.interpolate(line.project(geom.centroid))))
            if hit is None:
                continue
            bridge = str(rec.bridge or "").lower() not in {"", "no"}
            tunnel = str(rec.tunnel or "").lower() not in {"", "no"}
            layer = str(rec.layer or "")
            grade = bridge or tunnel or layer not in {"", "0"}
            chain = line.project(hit)
            lon, lat = unproject_xy(hit.x, hit.y)
            rows.append(
                {
                    "kind": "under or over" if grade else "at-grade junction",
                    "status": "mapped, not checked",
                    "osm_id": rec.osm_id,
                    "highway": rec.highway,
                    "name": rec.name,
                    "chain_m": chain,
                    "km_along_our_line": round((origin_m + chain) / 1000, 3),
                    "lon": round(lon, 6),
                    "lat": round(lat, 6),
                    "median_gap": (not grade),
                }
            )
    if not rows:
        return pd.DataFrame(
            columns=[
                "kind",
                "status",
                "osm_id",
                "highway",
                "name",
                "chain_m",
                "km_along_our_line",
                "lon",
                "lat",
                "median_gap",
            ]
        )
    return pd.DataFrame(cluster(rows))


def walk_row(home: Point, school: Point, line, points: pd.DataFrame, bend: float) -> dict:
    straight = home.distance(school)
    direct = straight * bend
    if points.empty:
        return {
            "usable_points": 0,
            "walk_m": None,
            "extra_m": None,
            "note": "none mapped within 5 km",
            "capped": True,
            "cap_m": CAP_M,
        }
    best = None
    for rec in points.itertuples():
        pt = line.interpolate(rec.chain_m)
        walk = (home.distance(pt) + pt.distance(school)) * bend
        if best is None or walk < best:
            best = walk
    extra = best - direct
    capped = False
    note = ""
    # nearest point farther than 5 km along the road from the home projection
    home_m = line.project(home)
    near = points[(points.chain_m - home_m).abs() <= SEARCH_M]
    if near.empty:
        note = "none mapped within 5 km"
        extra = CAP_M
        capped = True
        best = direct + CAP_M
    return {
        "usable_points": int(len(near)),
        "walk_m": None if best is None else round(best, 1),
        "extra_m": round(extra, 1),
        "note": note,
        "capped": capped,
        "cap_m": CAP_M,
        "straight_m": round(straight, 1),
        "direct_walk_m": round(direct, 1),
    }


def main() -> None:
    OUTPUTS.mkdir(parents=True, exist_ok=True)
    line, origin, _full = reference_line()
    crossings = find_crossings(line, origin)
    crossings.to_csv(OUTPUTS / "crossings_nh16_reference.csv", index=False)

    pairs = pd.read_csv(OUTPUTS / "across_nh16_reference_pairs.csv")
    headline = pairs[
        (pairs.kind == "high school")
        & (pairs.nearest_m <= 3000)
        & (pairs.nearest_across)
        & (~pairs.side_uncertain)
    ]
    # Every mapped point is listed. An at-grade junction is a possible median gap,
    # so it is recorded and is not counted as a usable safe crossing.
    generous = crossings[(crossings.status != "rejected") & (~crossings.median_gap.astype(bool))]
    strict = crossings[crossings.status == "confirmed"]
    walk_rows = []
    for rec in headline.itertuples():
        home = Point(rec.home_x, rec.home_y)
        school = Point(rec.place_x, rec.place_y)
        g = walk_row(home, school, line, generous, BEND)
        s = walk_row(home, school, line, strict, BEND)
        walk_rows.append(
            {
                "village": rec.village,
                "population": rec.population,
                "generous_extra_m": g["extra_m"],
                "generous_note": g["note"],
                "generous_capped": g["capped"],
                "strict_extra_m": s["extra_m"],
                "strict_note": s["note"] or ("none confirmed" if strict.empty else ""),
                "strict_capped": s["capped"] or strict.empty,
                "bend_factor": BEND,
            }
        )
    walks = pd.DataFrame(walk_rows)
    walks.to_csv(OUTPUTS / "walks_nh16_reference.csv", index=False)

    # Bend-factor check on the generous extra walk, 1.1 to 1.6.
    bend_rows = []
    for bend in (1.1, 1.2, 1.3, 1.4, 1.5, 1.6):
        extras = []
        for rec in headline.itertuples():
            g = walk_row(Point(rec.home_x, rec.home_y), Point(rec.place_x, rec.place_y), line, generous, bend)
            extras.append(g["extra_m"] or 0)
        bend_rows.append({"bend": bend, "median_generous_extra_m": float(pd.Series(extras).median()) if extras else None})
    pd.DataFrame(bend_rows).to_csv(OUTPUTS / "walk_bend_check.csv", index=False)

    summary = {
        "stretch": "NH-16 Chhatrapur to Khordha",
        "mapped_points": int(len(crossings)),
        "by_kind": crossings.kind.value_counts().to_dict() if len(crossings) else {},
        "status": "mapped, not checked",
        "confirmed": 0,
        "reviewed_csv": False,
        "generous_points_used": int(len(generous)),
        "generous_none_within_5km": int(walks.generous_capped.sum()) if len(walks) else 0,
        "generous_note": "Generous walks use mapped crossings and under-or-over points. At-grade junctions stay on the list and are not counted as safe.",
        "strict_none_confirmed": int(len(walks)),
        "bend_factor": BEND,
        "bend_factor_note": "Straight-line walk multiplied by 1.3 for path bends. Tested from 1.1 to 1.6.",
        "cap_m": CAP_M,
        "cap_note": "If no mapped point is within 5 km, extra walk is capped at 5000 m.",
        "median_gap_note": "An at-grade junction is recorded as a possible median gap. It is not treated as a safe crossing.",
        "km_note": "Km is counted along our map line, not from the highway km stones.",
    }
    (OUTPUTS / "crossings_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
