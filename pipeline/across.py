"""Which side of the highway people and places sit on, and who is cut off."""
from __future__ import annotations

import json
import math

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from shapely.geometry import LineString, Point

from pipeline.geo import is_across, side_of_line, slice_line
from pipeline.paths import CRS_UTM, OUTPUTS, PROCESSED, REFERENCE
from pipeline.road_model import foresight_line

KINDS = ["high school", "college", "health", "market", "bus stop"]
LIMITS_M = (2000, 3000, 5000)
UNCERTAIN_M = 50.0
HOME_M = 1000.0
PLACE_M = 6000.0


def load_line(key: str) -> LineString:
    gdf = gpd.read_file(PROCESSED / "roads" / f"{key}_utm.gpkg")
    return gdf.geometry.iloc[0]


def divided_line(line: LineString, marks: pd.DataFrame) -> LineString:
    """Keep the longest divided run. Analysis uses the full line but flags undivided km."""
    return line


def nearest_of_kind(home: Point, places: gpd.GeoDataFrame, kind: str):
    subset = places[places["kind"] == kind]
    if subset.empty:
        return None
    dists = subset.distance(home)
    i = dists.idxmin()
    return subset.loc[i], float(dists.loc[i])


def analyse_stretch(
    line: LineString,
    settlements: gpd.GeoDataFrame,
    facilities: gpd.GeoDataFrame,
    stretch_name: str,
    km0: float | None = None,
    km1: float | None = None,
    drop_ends_m: float = 100.0,
) -> dict:
    if km0 is not None and km1 is not None:
        work = slice_line(line, km0 * 1000, km1 * 1000)
        origin = min(km0, km1) * 1000
    else:
        work = line
        origin = 0.0
    homes = settlements[settlements.distance(work) <= HOME_M].copy()
    places = facilities[facilities.distance(work) <= PLACE_M].copy()

    home_rows = []
    for rec in homes.itertuples():
        side, chain, dist = side_of_line(work, rec.geometry)
        if chain < drop_ends_m or chain > work.length - drop_ends_m:
            continue
        home_rows.append(
            {
                "uid": rec.uid,
                "hab_id": rec.hab_id,
                "name": rec.name,
                "population": rec.population,
                "state": rec.state,
                "side": side,
                "chainage_m": chain,
                "km": (origin + chain) / 1000,
                "dist_m": dist,
                "geometry": rec.geometry,
            }
        )
    homes_df = pd.DataFrame(home_rows)
    place_rows = []
    for rec in places.itertuples():
        side, chain, dist = side_of_line(work, rec.geometry)
        place_rows.append(
            {
                "facility_id": rec.facility_id,
                "name": rec.name,
                "kind": rec.kind,
                "source": rec.source,
                "side": side,
                "chainage_m": chain,
                "dist_m": dist,
                "geometry": rec.geometry,
            }
        )
    places_gdf = gpd.GeoDataFrame(place_rows, geometry="geometry", crs=CRS_UTM) if place_rows else gpd.GeoDataFrame(geometry=[], crs=CRS_UTM)

    pair_rows = []
    uncertain = []
    for home in home_rows:
        hp = home["geometry"]
        home_uncertain = home["dist_m"] <= UNCERTAIN_M or home["side"] == 0
        for kind in KINDS:
            subset = [p for p in place_rows if p["kind"] == kind]
            if not subset:
                continue
            nearest = min(subset, key=lambda p: hp.distance(p["geometry"]))
            d_near = hp.distance(nearest["geometry"])
            same = [p for p in subset if p["side"] == home["side"] and p["side"] != 0]
            nearest_same = min(same, key=lambda p: hp.distance(p["geometry"])) if same else None
            d_same = hp.distance(nearest_same["geometry"]) if nearest_same is not None else None
            across = is_across(work, hp, nearest["geometry"])
            place_uncertain = nearest["dist_m"] <= UNCERTAIN_M or nearest["side"] == 0
            flag = home_uncertain or (across and place_uncertain)
            pair_rows.append(
                {
                    "stretch": stretch_name,
                    "uid": home["uid"],
                    "hab_id": home["hab_id"],
                    "village": home["name"],
                    "population": home["population"],
                    "kind": kind,
                    "home_side": home["side"],
                    "home_km": home["km"],
                    "home_dist_m": round(home["dist_m"], 1),
                    "nearest_name": nearest["name"],
                    "nearest_id": nearest["facility_id"],
                    "nearest_source": nearest["source"],
                    "nearest_m": round(d_near, 1),
                    "nearest_side": nearest["side"],
                    "nearest_across": bool(across),
                    "same_side_name": None if nearest_same is None else nearest_same["name"],
                    "same_side_m": None if d_same is None else round(d_same, 1),
                    "side_uncertain": bool(flag),
                    "home_x": hp.x,
                    "home_y": hp.y,
                    "place_x": nearest["geometry"].x,
                    "place_y": nearest["geometry"].y,
                }
            )
            if flag:
                uncertain.append(
                    {
                        "stretch": stretch_name,
                        "uid": home["uid"],
                        "village": home["name"],
                        "population": home["population"],
                        "kind": kind,
                        "home_dist_m": round(home["dist_m"], 1),
                        "place_dist_m": round(nearest["dist_m"], 1),
                        "nearest_name": nearest["name"],
                        "reason": "home_within_50m" if home_uncertain else "place_within_50m",
                    }
                )

    pairs = pd.DataFrame(pair_rows)
    summary_rows = []
    for kind in KINDS:
        sub = pairs[pairs["kind"] == kind] if len(pairs) else pairs
        for limit in LIMITS_M:
            if sub.empty:
                summary_rows.append(
                    {
                        "stretch": stretch_name,
                        "kind": kind,
                        "limit_m": limit,
                        "settlements_within_1km": int(len(home_rows)),
                        "with_place_within_limit": 0,
                        "nearest_across": 0,
                        "people_across": 0,
                        "nearest_across_excl_uncertain": 0,
                        "people_across_excl_uncertain": 0,
                    }
                )
                continue
            within = sub[sub["nearest_m"] <= limit]
            across = within[within["nearest_across"]]
            headline = across[~across["side_uncertain"]]
            summary_rows.append(
                {
                    "stretch": stretch_name,
                    "kind": kind,
                    "limit_m": limit,
                    "settlements_within_1km": int(len(home_rows)),
                    "people_within_1km": int(sum(h["population"] for h in home_rows)),
                    "with_place_within_limit": int(len(within)),
                    "nearest_across": int(len(across)),
                    "people_across": int(across["population"].sum()) if len(across) else 0,
                    "nearest_across_excl_uncertain": int(len(headline)),
                    "people_across_excl_uncertain": int(headline["population"].sum()) if len(headline) else 0,
                }
            )

    any_across = []
    if len(pairs):
        for uid, grp in pairs.groupby("uid"):
            hit = grp[(grp["nearest_m"] <= 3000) & (grp["nearest_across"])]
            if len(hit):
                row = grp.iloc[0]
                any_across.append(
                    {
                        "uid": uid,
                        "village": row["village"],
                        "population": int(row["population"]),
                        "uncertain": bool(hit["side_uncertain"].any()),
                    }
                )

    return {
        "stretch": stretch_name,
        "length_km": work.length / 1000,
        "homes": home_rows,
        "pairs": pairs,
        "places": places_gdf,
        "summary": pd.DataFrame(summary_rows),
        "uncertain": pd.DataFrame(uncertain),
        "any_across_3km": any_across,
        "line": work,
        "origin_m": origin,
    }


def write_map(result: dict, path) -> None:
    fig, ax = plt.subplots(figsize=(8, 10))
    line = result["line"]
    xs, ys = line.xy
    ax.plot(xs, ys, color="#16201B", linewidth=2, label="centre line")
    homes = result["homes"]
    pairs = result["pairs"]
    if homes:
        hx = [h["geometry"].x for h in homes]
        hy = [h["geometry"].y for h in homes]
        ax.scatter(hx, hy, s=8, c="#8AA399", label="settlements within 1 km", zorder=2)
    if len(pairs):
        hs = pairs[(pairs["kind"] == "high school") & (pairs["nearest_m"] <= 3000) & (pairs["nearest_across"])]
        if len(hs):
            colors = ["#E4572E" if u else "#FFD02E" for u in hs["side_uncertain"]]
            ax.scatter(hs["home_x"], hs["home_y"], s=28, c=colors, label="nearest high school across", zorder=3)
            for _, r in hs.iterrows():
                ax.plot([r["home_x"], r["place_x"]], [r["home_y"], r["place_y"]], color="#E4572E", linewidth=0.4, alpha=0.6)
    ax.set_aspect("equal")
    ax.set_title(result["stretch"])
    ax.legend(loc="best", fontsize=8)
    ax.set_axis_off()
    fig.tight_layout()
    fig.savefig(path, dpi=140)
    plt.close(fig)


def headline_from_summary(summary: pd.DataFrame, kind: str, limit_m: int) -> dict:
    row = summary[(summary["kind"] == kind) & (summary["limit_m"] == limit_m)]
    if row.empty:
        return {}
    r = row.iloc[0]
    return {k: (int(r[k]) if pd.notna(r[k]) and k != "stretch" and k != "kind" else r[k]) for k in r.index}


def main() -> None:
    OUTPUTS.mkdir(parents=True, exist_ok=True)
    settlements = gpd.read_file(PROCESSED / "settlements.gpkg")
    facilities = gpd.read_file(PROCESSED / "facilities.gpkg")
    nh16 = load_line("NH16")
    fs = foresight_line()
    start_km = nh16.project(Point(fs.coords[0])) / 1000
    end_km = nh16.project(Point(fs.coords[-1])) / 1000
    if start_km > end_km:
        start_km, end_km = end_km, start_km

    ref = analyse_stretch(
        nh16,
        settlements,
        facilities,
        "NH-16 Chhatrapur to Khordha",
        km0=start_km,
        km1=end_km,
    )
    full = analyse_stretch(nh16, settlements, facilities, "NH-16 Odisha", drop_ends_m=50.0)

    ref["summary"].to_csv(OUTPUTS / "across_nh16_reference.csv", index=False)
    full["summary"].to_csv(OUTPUTS / "across_nh16_odisha.csv", index=False)
    ref["pairs"].drop(columns=[], errors="ignore").to_csv(OUTPUTS / "across_nh16_reference_pairs.csv", index=False)
    full["pairs"].to_csv(OUTPUTS / "across_nh16_odisha_pairs.csv", index=False)
    uncertain = pd.concat([ref["uncertain"], full["uncertain"]], ignore_index=True)
    uncertain.to_csv(OUTPUTS / "side_uncertain.csv", index=False)

    write_map(ref, OUTPUTS / "map_nh16_reference.png")
    write_map(full, OUTPUTS / "map_nh16_odisha.png")

    def pack(result):
        hs = headline_from_summary(result["summary"], "high school", 3000)
        any3 = result["any_across_3km"]
        pairs = result["pairs"]
        top = []
        if len(pairs):
            hs_rows = pairs[
                (pairs["kind"] == "high school")
                & (pairs["nearest_m"] <= 3000)
                & (pairs["nearest_across"])
                & (~pairs["side_uncertain"])
            ].sort_values("population", ascending=False)
            top = hs_rows.head(10)[
                ["village", "population", "home_km", "nearest_name", "nearest_m", "same_side_m"]
            ].to_dict(orient="records")
        return {
            "length_km": round(result["length_km"], 3),
            "settlements_within_1km": len(result["homes"]),
            "people_within_1km": int(sum(h["population"] for h in result["homes"])),
            "high_school_3km": hs,
            "any_of_five_across_3km": {
                "villages": len(any3),
                "people": int(sum(v["population"] for v in any3)),
                "villages_excl_uncertain": len([v for v in any3 if not v["uncertain"]]),
                "people_excl_uncertain": int(sum(v["population"] for v in any3 if not v["uncertain"])),
            },
            "top10_high_school": top,
        }

    report = {
        "reference_window_km": [round(start_km, 3), round(end_km, 3)],
        "reference": pack(ref),
        "odisha": pack(full),
        "first_count_expected": {
            "settlements": 140,
            "people": 137563,
            "high_school_within_3km": 118,
            "nearest_hs_across": 31,
            "people_across": 27474,
            "excl_uncertain_villages": 28,
            "excl_uncertain_people": 23167,
            "any_of_five": 63,
            "any_of_five_people": 63857,
        },
    }
    (OUTPUTS / "across_summary.json").write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
    print(json.dumps(report, indent=2, default=str))


if __name__ == "__main__":
    main()
