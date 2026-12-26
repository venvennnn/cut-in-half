"""Choose k crossings so the most people get a short way to high school."""
from __future__ import annotations

import json
import math
from pathlib import Path

import geopandas as gpd
import pandas as pd
import pulp
from shapely.geometry import Point

from pipeline.across import load_line
from pipeline.geo import slice_line
from pipeline.paths import OUTPUTS, PROCESSED
from pipeline.road_model import foresight_line

SHORT_M = 500.0
STEP_M = 100.0
UNDERPASS_ROUND_M = 60.0
UNDERPASSES = Path(__file__).resolve().parent.parent / "review" / "underpasses_seen.csv"


def village_stretch(home: Point, school: Point, line, step: float = STEP_M, short: float = SHORT_M):
    straight = home.distance(school)
    samples = []
    d = 0.0
    while d <= line.length + 1e-6:
        p = line.interpolate(min(d, line.length))
        walk = home.distance(p) + p.distance(school)
        if walk <= straight + short:
            samples.append(d)
        d += step
    if not samples:
        # nearest point on the line still recorded as a fallback stretch of one step
        d0 = line.project(home)
        samples = [d0]
    # detect gaps
    gaps = any(samples[i + 1] - samples[i] > step + 1e-6 for i in range(len(samples) - 1))
    return min(samples), max(samples), gaps, samples


def plan_dp(villages: list[dict], k: int) -> tuple[int, list[float]]:
    """Exact DP from design/scene.js. Valid when every stretch is unbroken."""
    if k <= 0 or not villages:
        return 0, []
    pts = sorted({v["hi"] for v in villages})
    cur = {-1.0: (0, [])}
    for _ in range(k):
        nxt = dict(cur)
        for p in pts:
            for q, (s, chosen) in cur.items():
                if q >= p:
                    continue
                gained = sum(v["population"] for v in villages if v["lo"] > q and v["lo"] <= p <= v["hi"])
                total = s + gained
                if p not in nxt or total > nxt[p][0]:
                    nxt[p] = (total, chosen + [p])
        cur = nxt
    best_s, best_pts = 0, []
    for s, chosen in cur.values():
        if s > best_s:
            best_s, best_pts = s, chosen
    return best_s, best_pts


def plan_pulp(villages: list[dict], candidates: list[float], k: int) -> tuple[int, list[float], str]:
    if k <= 0 or not villages:
        return 0, [], "Optimal"
    prob = pulp.LpProblem("crossings", pulp.LpMaximize)
    x = {p: pulp.LpVariable(f"x_{i}", cat="Binary") for i, p in enumerate(candidates)}
    y = {i: pulp.LpVariable(f"y_{i}", cat="Binary") for i in range(len(villages))}
    prob += pulp.lpSum(v["population"] * y[i] for i, v in enumerate(villages))
    prob += pulp.lpSum(x[p] for p in candidates) <= k
    for i, v in enumerate(villages):
        cover = [x[p] for p in candidates if v["lo"] - 1e-6 <= p <= v["hi"] + 1e-6]
        if cover:
            prob += y[i] <= pulp.lpSum(cover)
        else:
            prob += y[i] == 0
    status = prob.solve(pulp.PULP_CBC_CMD(msg=False))
    label = pulp.LpStatus[status]
    chosen = [p for p in candidates if pulp.value(x[p]) > 0.5]
    people = int(round(pulp.value(prob.objective) or 0))
    return people, sorted(chosen), label


def coverage(villages: list[dict], sites: list[float]) -> tuple[int, list[int]]:
    reached = []
    for i, v in enumerate(villages):
        if any(v["lo"] - 1e-6 <= p <= v["hi"] + 1e-6 for p in sites):
            reached.append(i)
    return sum(villages[i]["population"] for i in reached), reached


def biggest_rule(villages: list[dict], k: int) -> list[float]:
    order = sorted(range(len(villages)), key=lambda i: -villages[i]["population"])
    sites = []
    for i in order:
        if len(sites) >= k:
            break
        # place at the village chainage, clamped into its stretch
        km = min(max(villages[i]["home_m"], villages[i]["lo"]), villages[i]["hi"])
        sites.append(km)
    return sites


def even_rule(line_length: float, k: int) -> list[float]:
    if k <= 0:
        return []
    return [line_length * (i + 1) / (k + 1) for i in range(k)]


def even_pattern(line_length: float, k: int, start: float) -> list[float]:
    """k crossings spaced one road-length apart, starting at start and wrapping."""
    if k <= 0 or line_length <= 0:
        return []
    gap = line_length / k
    return [((start + j * gap) % line_length) for j in range(k)]


def even_slide(villages: list[dict], line_length: float, k: int, starts: int = 400) -> dict:
    """Average people reached by an even pattern slid through `starts` starting points."""
    if k <= 0:
        return {"mean": 0, "low": 0, "high": 0, "starts": starts}
    gap = line_length / k
    reached = []
    for i in range(starts):
        people, _ = coverage(villages, even_pattern(line_length, k, (i / starts) * gap))
        reached.append(people)
    return {
        "mean": int(round(sum(reached) / len(reached))),
        "low": int(min(reached)),
        "high": int(max(reached)),
        "starts": starts,
        "mean_exact": sum(reached) / len(reached),
    }


def load_underpasses(path: Path = UNDERPASSES) -> list[dict]:
    if not path.exists():
        return []
    rows = pd.read_csv(path)
    underpasses = []
    for rec in rows.itertuples():
        confirmed = "" if pd.isna(rec.confirmed_by_person) else str(rec.confirmed_by_person).strip()
        underpasses.append(
            {
                "place": rec.place,
                "km_along_stretch": float(rec.km_along_stretch),
                "m": float(rec.km_along_stretch) * 1000.0,
                "lat": float(rec.lat),
                "lon": float(rec.lon),
                "what_is_there": rec.what_is_there,
                "photo_date": rec.photo_date,
                "street_view_link": rec.street_view_link,
                "villages_served": rec.villages_served,
                "people": int(rec.people),
                "looked_at_by": rec.looked_at_by,
                "confirmed_by_person": confirmed,
            }
        )
    return underpasses


def village_served(village: dict, underpasses: list[dict], round_m: float = UNDERPASS_ROUND_M) -> bool:
    """True when an underpass lies inside the working stretch, allowing 60 m for 0.1 km rounding."""
    return any(village["lo"] - round_m <= item["m"] <= village["hi"] + round_m for item in underpasses)


def split_served(villages: list[dict], underpasses: list[dict]) -> tuple[list[dict], list[dict]]:
    served = [v for v in villages if village_served(v, underpasses)]
    left = [v for v in villages if not village_served(v, underpasses)]
    return served, left


def load_headline_villages(pairs: pd.DataFrame, facilities: gpd.GeoDataFrame, line) -> list[dict]:
    hs = pairs[
        (pairs["kind"] == "high school")
        & (pairs["nearest_m"] <= 3000)
        & (pairs["nearest_across"])
        & (~pairs["side_uncertain"])
    ].copy()
    fac = facilities.set_index("facility_id")
    villages = []
    for rec in hs.itertuples():
        home = Point(rec.home_x, rec.home_y)
        school = Point(rec.place_x, rec.place_y)
        lo, hi, gaps, samples = village_stretch(home, school, line)
        villages.append(
            {
                "uid": rec.uid,
                "name": rec.village,
                "population": int(rec.population),
                "home_m": float(line.project(home)),
                "school_name": rec.nearest_name,
                "straight_m": float(home.distance(school)),
                "lo": lo,
                "hi": hi,
                "gaps": gaps,
                "samples": samples,
                "home_x": rec.home_x,
                "home_y": rec.home_y,
                "place_x": rec.place_x,
                "place_y": rec.place_y,
            }
        )
    return villages


def sites_table(villages, chosen, line, origin_m):
    rows = []
    left = list(range(len(villages)))
    for p in chosen:
        served = [i for i in left if villages[i]["lo"] <= p <= villages[i]["hi"]]
        left = [i for i in left if i not in served]
        pt = line.interpolate(p)
        rows.append(
            {
                "km_along_our_line": round((origin_m + p) / 1000, 3),
                "km_along_stretch": round(p / 1000, 3),
                "lon": None,
                "lat": None,
                "x": pt.x,
                "y": pt.y,
                "villages": "; ".join(villages[i]["name"] for i in served),
                "people": int(sum(villages[i]["population"] for i in served)),
                "n_villages": len(served),
                "confidence": "not checked against satellite images",
            }
        )
    from pipeline.geo import unproject_xy

    for r in rows:
        lon, lat = unproject_xy(r["x"], r["y"])
        r["lon"] = round(lon, 6)
        r["lat"] = round(lat, 6)
    return rows


def main() -> None:
    OUTPUTS.mkdir(parents=True, exist_ok=True)
    pairs = pd.read_csv(OUTPUTS / "across_nh16_reference_pairs.csv")
    facilities = gpd.read_file(PROCESSED / "facilities.gpkg")
    nh16 = load_line("NH16")
    fs = foresight_line()
    a = nh16.project(Point(fs.coords[0]))
    b = nh16.project(Point(fs.coords[-1]))
    origin = min(a, b)
    line = slice_line(nh16, min(a, b), max(a, b))
    villages = load_headline_villages(pairs, facilities, line)
    underpasses = load_underpasses()
    served, remaining = split_served(villages, underpasses)
    plan_villages = remaining if underpasses else villages
    any_gaps = any(v["gaps"] for v in plan_villages)
    candidates = sorted({round(s / STEP_M) * STEP_M for v in plan_villages for s in v["samples"]})
    if not candidates:
        candidates = [i * STEP_M for i in range(int(line.length / STEP_M) + 1)]

    compare_rows = []
    pulp_status = {}
    plans = {}
    k_max = min(20, max(1, len(plan_villages)))
    for k in range(0, k_max + 1):
        dp_people, dp_sites = plan_dp(plan_villages, k)
        pu_people, pu_sites, status = plan_pulp(plan_villages, candidates, k)
        pulp_status[k] = status
        use_sites = pu_sites if any_gaps else dp_sites
        use_people = pu_people if any_gaps else dp_people
        big = biggest_rule(plan_villages, k)
        big_people, _ = coverage(plan_villages, big)
        even = even_slide(plan_villages, line.length, k)
        compare_rows.append(
            {
                "k": k,
                "our_people": use_people,
                "dp_people": dp_people,
                "pulp_people": pu_people,
                "dp_pulp_match": dp_people == pu_people,
                "pulp_status": status,
                "biggest_village_people": big_people,
                "even_spacing_people": even["mean"],
                "even_spacing_low": even["low"],
                "even_spacing_high": even["high"],
                "even_spacing_starts": even["starts"],
                "our_sites_m": use_sites,
            }
        )
        plans[k] = use_sites

    cmp = pd.DataFrame(compare_rows)
    cmp.drop(columns=["our_sites_m"]).to_csv(OUTPUTS / "planner_compare.csv", index=False)
    chosen6 = plans.get(6, plans[max(plans)])
    pd.DataFrame(sites_table(plan_villages, chosen6, line, origin)).to_csv(OUTPUTS / "planner_sites_k6.csv", index=False)
    chosen10 = plans.get(10, plans[max(plans)])
    sites = sites_table(plan_villages, chosen10, line, origin)
    pd.DataFrame(sites).to_csv(OUTPUTS / "planner_sites_k10.csv", index=False)
    chosen20 = plans.get(20, chosen10)
    pd.DataFrame(sites_table(plan_villages, chosen20, line, origin)).to_csv(
        OUTPUTS / "planner_sites_k20.csv", index=False
    )
    pd.DataFrame(
        [
            {
                "uid": v["uid"],
                "village": v["name"],
                "population": v["population"],
                "school": v["school_name"],
                "straight_m": round(v["straight_m"], 1),
                "stretch_lo_km": round(v["lo"] / 1000, 3),
                "stretch_hi_km": round(v["hi"] / 1000, 3),
                "gaps": v["gaps"],
                "already_served": village_served(v, underpasses),
            }
            for v in villages
        ]
    ).to_csv(OUTPUTS / "planner_village_stretches.csv", index=False)

    def k_row(k):
        hit = cmp.loc[cmp.k == k]
        if hit.empty:
            return None
        row = hit.iloc[0]
        return {
            "our_people": int(row.our_people),
            "biggest_village_people": int(row.biggest_village_people),
            "even_spacing_people": int(row.even_spacing_people),
            "even_spacing_low": int(row.even_spacing_low),
            "even_spacing_high": int(row.even_spacing_high),
            "even_spacing_starts": 400,
            "sites_km": [round(s / 1000, 1) for s in plans[k]],
        }

    left_people = int(sum(v["population"] for v in plan_villages))
    summary = {
        "headline_villages": len(villages),
        "headline_people": int(sum(v["population"] for v in villages)),
        "already_served_villages": len(served),
        "already_served_people": int(sum(v["population"] for v in served)),
        "already_served_names": [v["name"] for v in served],
        "still_need_villages": len(plan_villages),
        "still_need_people": left_people,
        "still_need_names": [v["name"] for v in plan_villages],
        "underpass_round_m": UNDERPASS_ROUND_M,
        "any_stretch_gaps": any_gaps,
        "solver": "pulp" if any_gaps else "dp_matched_to_pulp",
        "pulp_status": pulp_status,
        "dp_pulp_all_match": bool(cmp["dp_pulp_match"].all()),
        "k3": k_row(3),
        "k6": k_row(6),
        "k7": k_row(7),
        "k10": k_row(10),
        "k_reaches_everyone_left": next((int(r.k) for r in cmp.itertuples() if r.our_people >= left_people), None),
        "assume_no_safe_crossing_today": False if underpasses else True,
        "short_means_m": SHORT_M,
        "black_spots": "dropped: listed spots have names and old km marks, not coordinates on our line",
    }
    (OUTPUTS / "planner_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    (OUTPUTS / "planner_plans.json").write_text(json.dumps({str(k): v for k, v in plans.items()}), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    print(cmp.drop(columns=["our_sites_m"]).to_string(index=False))


if __name__ == "__main__":
    main()
