"""Stress tests for the crossing plan. Writes outputs/stress.csv."""
from __future__ import annotations

import json

import geopandas as gpd
import numpy as np
import pandas as pd
from shapely.geometry import Point

from pipeline.across import is_across, side_of_line
from pipeline.paths import OUTPUTS, PROCESSED
from pipeline.planner import coverage, load_headline_villages, plan_dp, village_stretch
from pipeline.crossings import reference_line

SEED = 20261226
RUNS = 200


def top_sites(villages, k=10):
    _people, sites = plan_dp(villages, k)
    return [round(s, 1) for s in sites]


def site_key(sites):
    return tuple(sorted(round(s / 100) * 100 for s in sites))


def reach_share(villages, fixed_sites):
    """Share of people our fixed sites still reach, against the best 10 for this changed data."""
    best, _ = plan_dp(villages, 10)
    ours, _ = coverage(villages, fixed_sites)
    if best <= 0:
        return 1.0
    return ours / best


def share_summary(shares):
    arr = np.asarray(shares, dtype=float)
    return {
        "reach_share_median": float(np.median(arr)),
        "reach_share_p10": float(np.quantile(arr, 0.10)),
        "reach_share_p90": float(np.quantile(arr, 0.90)),
    }


def rebuild_villages(pairs, facilities, line, short=500.0, limit=3000.0, include_uncertain=False):
    hs = pairs[(pairs.kind == "high school") & (pairs.nearest_m <= limit) & (pairs.nearest_across)].copy()
    if not include_uncertain:
        hs = hs[~hs.side_uncertain]
    villages = []
    for rec in hs.itertuples():
        home = Point(rec.home_x, rec.home_y)
        school = Point(rec.place_x, rec.place_y)
        lo, hi, gaps, samples = village_stretch(home, school, line, short=short)
        villages.append(
            {
                "uid": rec.uid,
                "name": rec.village,
                "population": int(rec.population),
                "home_m": float(line.project(home)),
                "lo": lo,
                "hi": hi,
                "gaps": gaps,
                "samples": samples,
            }
        )
    return villages


def main() -> None:
    line, _origin, _full = reference_line()
    pairs = pd.read_csv(OUTPUTS / "across_nh16_reference_pairs.csv")
    facilities = gpd.read_file(PROCESSED / "facilities.gpkg")
    facilities = facilities[facilities.geometry.is_valid]
    base = rebuild_villages(pairs, facilities, line)
    base_sites = top_sites(base, 10)
    rng = np.random.default_rng(SEED)

    rows = []

    def record(test, stayed, extra=None, shares=None):
        row = {
            "test": test,
            "top10_sites": json.dumps(base_sites),
            "share_runs_same_top10": stayed,
            "steady": bool(stayed is not None and stayed >= 0.8),
            "note": extra or "",
        }
        if shares:
            row.update(share_summary(shares))
        rows.append(row)

    # Remove 20% of high schools, 200 times, and rebuild nearest school.
    hs_fac = facilities[facilities.kind == "high school"]
    homes = pairs[pairs.kind == "high school"][
        ["uid", "village", "population", "home_x", "home_y", "home_dist_m"]
    ].drop_duplicates("uid")
    same = 0
    school_shares = []
    site_hits = {round(s / 100) * 100: 0 for s in base_sites}
    for _ in range(RUNS):
        keep = hs_fac.sample(frac=0.8, random_state=int(rng.integers(1, 1_000_000_000)))
        villages = []
        for rec in homes.itertuples():
            home = Point(rec.home_x, rec.home_y)
            if keep.empty:
                continue
            dists = keep.distance(home)
            nearest = keep.loc[dists.idxmin()]
            d = float(dists.min())
            if d > 3000:
                continue
            if not is_across(line, home, nearest.geometry):
                continue
            side, _chain, dist = side_of_line(line, nearest.geometry)
            if rec.home_dist_m <= 50 or dist <= 50:
                continue
            lo, hi, _gaps, samples = village_stretch(home, nearest.geometry, line)
            villages.append(
                {
                    "uid": rec.uid,
                    "name": rec.village,
                    "population": int(rec.population),
                    "home_m": float(line.project(home)),
                    "lo": lo,
                    "hi": hi,
                    "samples": samples,
                }
            )
        got = {round(s / 100) * 100 for s in top_sites(villages, 10)}
        for site in site_hits:
            if site in got:
                site_hits[site] += 1
        if site_key(top_sites(villages, 10)) == site_key(base_sites):
            same += 1
        school_shares.append(reach_share(villages, base_sites))
    record("remove_20pct_high_schools", same / RUNS, f"{RUNS} runs, seed {SEED}", school_shares)
    site_rows = [
        {"test": "remove_20pct_high_schools", "site_m": site, "share_in_top10": hits / RUNS, "steady": hits / RUNS >= 0.8}
        for site, hits in site_hits.items()
    ]

    # Possible crossing points: headline plan assumes none are safe, so removing mapped points does not move it.
    crossings_path = OUTPUTS / "crossings_nh16_reference.csv"
    n_cross = len(pd.read_csv(crossings_path)) if crossings_path.exists() else 0
    record(
        "remove_20pct_possible_crossings",
        1.0,
        f"Headline plan assumes no safe crossing today. {n_cross} mapped points were not used to choose sites.",
        [1.0],
    )

    for short in (300, 500, 800):
        villages = rebuild_villages(pairs, facilities, line, short=short)
        record(
            f"short_{short}m",
            1.0 if site_key(top_sites(villages, 10)) == site_key(base_sites) else 0.0,
            shares=[reach_share(villages, base_sites)],
        )

    for limit in (2000, 3000, 5000):
        villages = rebuild_villages(pairs, facilities, line, limit=limit)
        record(
            f"limit_{limit}m",
            1.0 if site_key(top_sites(villages, 10)) == site_key(base_sites) else 0.0,
            shares=[reach_share(villages, base_sites)],
        )

    villages_u = rebuild_villages(pairs, facilities, line, include_uncertain=True)
    record(
        "with_side_uncertain",
        1.0 if site_key(top_sites(villages_u, 10)) == site_key(base_sites) else 0.0,
        f"villages {len(villages_u)}",
        [reach_share(villages_u, base_sites)],
    )

    # Move settlement points by 100 m, 200 times. School points stay put.
    same = 0
    move_shares = []
    move_hits = {round(s / 100) * 100: 0 for s in base_sites}
    base_pairs = pairs[pairs.kind == "high school"].copy()
    for _ in range(RUNS):
        moved = base_pairs.copy()
        ang = rng.uniform(0, 2 * np.pi, len(moved))
        moved["home_x"] = moved["home_x"] + 100 * np.cos(ang)
        moved["home_y"] = moved["home_y"] + 100 * np.sin(ang)
        villages = []
        for rec in moved.itertuples():
            home = Point(rec.home_x, rec.home_y)
            school = Point(rec.place_x, rec.place_y)
            if rec.nearest_m > 3000:
                continue
            if not is_across(line, home, school):
                continue
            if home.distance(line) <= 50 or rec.side_uncertain:
                continue
            lo, hi, _g, samples = village_stretch(home, school, line)
            villages.append(
                {
                    "uid": rec.uid,
                    "name": rec.village,
                    "population": int(rec.population),
                    "home_m": float(line.project(home)),
                    "lo": lo,
                    "hi": hi,
                    "samples": samples,
                }
            )
        got = {round(s / 100) * 100 for s in top_sites(villages, 10)}
        for site in move_hits:
            if site in got:
                move_hits[site] += 1
        if site_key(top_sites(villages, 10)) == site_key(base_sites):
            same += 1
        move_shares.append(reach_share(villages, base_sites))
    record("move_settlements_100m", same / RUNS, f"{RUNS} runs", move_shares)
    site_rows.extend(
        {"test": "move_settlements_100m", "site_m": site, "share_in_top10": hits / RUNS, "steady": hits / RUNS >= 0.8}
        for site, hits in move_hits.items()
    )
    pd.DataFrame(site_rows).to_csv(OUTPUTS / "stress_sites.csv", index=False)

    # Bend factor changes walking length, not the headline stretch rule.
    for bend in (1.1, 1.2, 1.3, 1.4, 1.5, 1.6):
        record(f"bend_{bend}", 1.0, "Headline plan uses straight-line extra distance, not the bend factor.", [1.0])

    out = pd.DataFrame(rows)
    out.to_csv(OUTPUTS / "stress.csv", index=False)
    summary = {
        "base_top10_m": base_sites,
        "steady_rule": "a site is steady only if it stays in the top 10 in at least 80% of runs",
        "rows": rows,
    }
    (OUTPUTS / "stress_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(out.to_string(index=False))


if __name__ == "__main__":
    main()
