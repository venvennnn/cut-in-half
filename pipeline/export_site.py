"""Write the JSON the website loads. No figure is typed into the page."""
from __future__ import annotations

import json
from pathlib import Path

import geopandas as gpd
import pandas as pd
from shapely.geometry import Point

from pipeline.across import load_line
from pipeline.geo import slice_line, unproject_xy
from pipeline.paths import OUTPUTS, ROOT
from pipeline.planner import coverage, even_rule, biggest_rule, load_headline_villages, load_underpasses, plan_dp, split_served
from pipeline.road_model import foresight_line

WEB_DATA = ROOT / "web" / "public" / "data"

ONES = [
    "Zero",
    "One",
    "Two",
    "Three",
    "Four",
    "Five",
    "Six",
    "Seven",
    "Eight",
    "Nine",
    "Ten",
    "Eleven",
    "Twelve",
    "Thirteen",
    "Fourteen",
    "Fifteen",
    "Sixteen",
    "Seventeen",
    "Eighteen",
    "Nineteen",
    "Twenty",
]
TENS = ["", "", "Twenty", "Thirty", "Forty", "Fifty", "Sixty", "Seventy", "Eighty", "Ninety"]


def words(n: int) -> str:
    if n < 0:
        return str(n)
    if n <= 20:
        return ONES[n]
    if n < 100:
        ten, one = divmod(n, 10)
        return TENS[ten] if one == 0 else f"{TENS[ten]}-{ONES[one].lower()}"
    return str(n)


def local_xy(x, y, origin):
    return [round(x - origin[0], 1), round(y - origin[1], 1)]


def main() -> None:
    WEB_DATA.mkdir(parents=True, exist_ok=True)
    nh16 = load_line("NH16")
    fs = foresight_line()
    a = nh16.project(Point(fs.coords[0]))
    b = nh16.project(Point(fs.coords[-1]))
    origin_m = min(a, b)
    line = slice_line(nh16, min(a, b), max(a, b))
    origin_xy = (line.coords[0][0], line.coords[0][1])

    pairs = pd.read_csv(OUTPUTS / "across_nh16_reference_pairs.csv")
    facilities = gpd.read_file(ROOT / "data" / "processed" / "facilities.gpkg")
    villages = load_headline_villages(pairs, facilities, line)
    underpasses = load_underpasses()
    served, remaining = split_served(villages, underpasses)
    served_names = {v["name"] for v in served}
    plan_villages = remaining if underpasses else villages
    summary = json.loads((OUTPUTS / "across_summary.json").read_text())
    planner = json.loads((OUTPUTS / "planner_summary.json").read_text())
    compare = pd.read_csv(OUTPUTS / "planner_compare.csv")
    crash = json.loads((OUTPUTS / "crash_test.json").read_text()) if (OUTPUTS / "crash_test.json").exists() else None
    crossings = json.loads((OUTPUTS / "crossings_summary.json").read_text()) if (OUTPUTS / "crossings_summary.json").exists() else None
    stress = pd.read_csv(OUTPUTS / "stress.csv") if (OUTPUTS / "stress.csv").exists() else None
    demand = pd.read_csv(OUTPUTS / "demand_nh16_reference.csv") if (OUTPUTS / "demand_nh16_reference.csv").exists() else None
    demand_model = json.loads((OUTPUTS / "demand_model.json").read_text()) if (OUTPUTS / "demand_model.json").exists() else None
    demand_blocks = pd.read_csv(OUTPUTS / "demand_model_blocks.csv") if (OUTPUTS / "demand_model_blocks.csv").exists() else None
    sites_k6 = pd.read_csv(OUTPUTS / "planner_sites_k6.csv") if (OUTPUTS / "planner_sites_k6.csv").exists() else None
    sites_k10 = pd.read_csv(OUTPUTS / "planner_sites_k10.csv") if (OUTPUTS / "planner_sites_k10.csv").exists() else None
    sites_plan = sites_k6 if sites_k6 is not None else sites_k10

    hs = pairs[
        (pairs.kind == "high school")
        & (pairs.nearest_m <= 3000)
        & (pairs.nearest_across)
        & (~pairs.side_uncertain)
    ].copy()

    cut = []
    for v in villages:
        row = hs[hs.uid == v["uid"]].iloc[0]
        hx, hy = local_xy(v["home_x"], v["home_y"], origin_xy)
        sx, sy = local_xy(v["place_x"], v["place_y"], origin_xy)
        home = Point(v["home_x"], v["home_y"])
        cut.append(
            {
                "name": v["name"],
                "people": v["population"],
                "km": round(v["home_m"] / 1000, 2),
                "offset_m": round(float(row.home_dist_m) * (1 if row.home_side >= 0 else -1), 1),
                "x": hx,
                "y": hy,
                "school": v["school_name"],
                "sx": sx,
                "sy": sy,
                "nearest_m": int(round(float(row.nearest_m))),
                "same_side_m": None if pd.isna(row.same_side_m) else int(round(float(row.same_side_m))),
                "lo_km": round(v["lo"] / 1000, 3),
                "hi_km": round(v["hi"] / 1000, 3),
                "uncertain": False,
                "lon": round(unproject_xy(v["home_x"], v["home_y"])[0], 6),
                "lat": round(unproject_xy(v["home_x"], v["home_y"])[1], 6),
                "already_served": v["name"] in served_names,
            }
        )

    uncertain = pairs[
        (pairs.kind == "high school")
        & (pairs.nearest_m <= 3000)
        & (pairs.nearest_across)
        & (pairs.side_uncertain)
    ]
    uncertain_rows = []
    for row in uncertain.itertuples():
        hx, hy = local_xy(row.home_x, row.home_y, origin_xy)
        uncertain_rows.append(
            {
                "name": row.village,
                "people": int(row.population),
                "km": round(float(row.home_km) - origin_m / 1000, 2),
                "x": hx,
                "y": hy,
                "nearest_m": round(float(row.nearest_m), 1),
                "school": row.nearest_name,
            }
        )

    others = pairs[
        (pairs.kind == "high school")
        & ~((pairs.nearest_m <= 3000) & (pairs.nearest_across) & (~pairs.side_uncertain))
    ]
    other_rows = []
    for row in others.itertuples():
        hx, hy = local_xy(row.home_x, row.home_y, origin_xy)
        other_rows.append(
            {
                "km": round(float(line.project(Point(row.home_x, row.home_y))) / 1000, 2),
                "offset_m": round(float(row.home_dist_m) * (1 if row.home_side >= 0 else -1), 1),
                "people": int(row.population),
                "x": hx,
                "y": hy,
            }
        )

    line_xy = []
    step = 80.0
    d = 0.0
    while d < line.length:
        p = line.interpolate(d)
        line_xy.append(local_xy(p.x, p.y, origin_xy))
        d += step
    end = line.interpolate(line.length)
    line_xy.append(local_xy(end.x, end.y, origin_xy))

    k_max = int(compare.k.max())
    plans = {}
    for k in range(0, k_max + 1):
        people, sites = plan_dp(plan_villages, k)
        plans[str(k)] = {"people": people, "sites_m": sites}

    ref = summary["reference"]["high_school_3km"]
    chandeswar = next((c for c in cut if c["name"] == "Chandeswar"), cut[0] if cut else None)
    opening = next((c for c in cut if c["name"] == "Jankia"), cut[0] if cut else None)
    still_need_people = int(sum(v["population"] for v in plan_villages))
    payload = {
        "label_not_checked": "Checked on satellite and Street View photos from 2022 to 2026. Not yet checked on the ground.",
        "assume_no_safe_crossing": False,
        "opening_village": "Jankia",
        "slider_default": 6,
        "still_need_villages": len(plan_villages),
        "still_need_people": still_need_people,
        "already_served_villages": len(served),
        "already_served_people": int(sum(v["population"] for v in served)),
        "underpasses": underpasses,
        "open_site_notes": [
            {"km": 90.4, "villages": "Gourachandrapur, Nuagaon", "note": "The highway is being rebuilt. A bridge-like opening is under construction at the planned spot in the satellite image. It may become an underpass."},
            {"km": 70.7, "villages": "Baradihi, Patajoshipursasan", "note": "Tracks reach a bridge-like structure about 250 m away. It could be an underpass or only a drain."},
            {"km": 107.5, "villages": "Jankia", "note": "The highway stands on a high concrete wall next to the school. No opening was seen at the planned spot."},
            {"km": 44.0, "villages": "Gorapali, Singadapalli", "note": "No crossing was seen at the planned spot. Not seen is not proof that none exists nearby."},
            {"km": 50.4, "villages": "Akhupokhara, Patharakata", "note": "No crossing was seen at the planned spot. Not seen is not proof that none exists nearby."},
            {"km": 54.6, "villages": "Nuagada, Rautrapalli, Khadikapalli", "note": "No crossing was seen at the planned spot. Not seen is not proof that none exists nearby."},
        ],
        "km_note": "Km is counted along our map line, not from the highway km stones.",
        "length_km": round(line.length / 1000, 1),
        "origin_km_along_odisha_line": round(origin_m / 1000, 3),
        "settlements_within_1km": summary["reference"]["settlements_within_1km"],
        "people_within_1km": summary["reference"]["people_within_1km"],
        "with_high_school_3km": int(ref["with_place_within_limit"]),
        "headline_villages": int(ref["nearest_across_excl_uncertain"]),
        "headline_people": int(ref["people_across_excl_uncertain"]),
        "headline_villages_words": words(int(ref["nearest_across_excl_uncertain"])),
        "including_uncertain_villages": int(ref["nearest_across"]),
        "including_uncertain_people": int(ref["people_across"]),
        "slider_max": k_max,
        "k_reaches_everyone": next(int(r.k) for r in compare.itertuples() if r.our_people >= still_need_people),
        "short_m": 500,
        "line": line_xy,
        "cut": cut,
        "uncertain": uncertain_rows,
        "other": other_rows,
        "compare": compare.drop(columns=[], errors="ignore").to_dict(orient="records"),
        "plans": plans,
        "chandeswar": chandeswar,
        "opening": opening,
        "crash": crash,
        "crossings": crossings,
        "stress": None if stress is None else stress.where(stress.notna(), None).to_dict(orient="records"),
        "demand": None
        if demand is None
        else {
            "label": "what if",
            "note": "What if people go about 0.5 km, 1 km or 2 km. Estimated from where people live and where places are. Not a count.",
            "km": [round(float(v), 3) for v in demand["km"]],
            "L0p5": [round(float(v), 3) for v in demand["crossing_L0p5"]],
            "L1": [round(float(v), 3) for v in demand["crossing_L1"]],
            "L2": [round(float(v), 3) for v in demand["crossing_L2"]],
        },
        "demand_model": None
        if demand_model is None
        else {
            "decision": demand_model["decision"]["sentence"],
            "passed": demand_model["decision"]["passed"],
            "m4_minus_m2": demand_model["main"]["m4_minus_m2"],
            "scores": demand_model["main"]["scores"],
            "effect_m4": demand_model["effect_m4"],
            "contrast": demand_model["contrast_no_pedestrian"]["m4_minus_m2"],
            "circular_shift_p": demand_model["circular_shift"]["p"],
            "m5_skipped": demand_model.get("m5_skipped", False),
            "blocks": None
            if demand_blocks is None
            else [
                {
                    "model": rec.model,
                    "block": int(rec.block),
                    "logpd_sum": float(rec.logpd_sum),
                }
                for rec in demand_blocks[demand_blocks.label == "pedestrian_500m"].itertuples()
            ],
        },
        "sites": None
        if sites_plan is None
        else [
            {
                "km": float(rec.km_along_stretch),
                "lon": float(rec.lon),
                "lat": float(rec.lat),
                "villages": str(rec.villages),
                "people": int(rec.people),
            }
            for rec in sites_plan.itertuples()
        ],
        "first_count": summary["first_count_expected"],
        "odisha": {
            "length_km": round(float(summary["odisha"]["length_km"]), 1),
            "settlements_within_1km": summary["odisha"]["settlements_within_1km"],
            "people_within_1km": summary["odisha"]["people_within_1km"],
            "headline_villages": summary["odisha"]["high_school_3km"]["nearest_across_excl_uncertain"],
            "headline_people": summary["odisha"]["high_school_3km"]["people_across_excl_uncertain"],
            "with_high_school_3km": summary["odisha"]["high_school_3km"]["with_place_within_limit"],
        },
        "credits": "Villages and schools: PMGSY open data and OpenStreetMap. Road: © OpenStreetMap contributors.",
    }
    # compare records may contain numpy types
    def clean(value):
        if isinstance(value, float) and pd.isna(value):
            return None
        if isinstance(value, dict):
            return {k: clean(v) for k, v in value.items()}
        if isinstance(value, list):
            return [clean(v) for v in value]
        return value

    text = json.dumps(clean(payload), indent=2, default=str, allow_nan=False)
    (WEB_DATA / "site.json").write_text(text, encoding="utf-8")
    (OUTPUTS / "site.json").write_text(text, encoding="utf-8")
    print(f"wrote {WEB_DATA / 'site.json'} villages {len(cut)}")


if __name__ == "__main__":
    main()
