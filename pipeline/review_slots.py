"""Build the crossing-check slots. A person fills the answers. This file does not."""
from __future__ import annotations

import json

import numpy as np
import pandas as pd
from shapely.geometry import Point

from pipeline.across import load_line
from pipeline.crossings import reference_line
from pipeline.geo import unproject_xy
from pipeline.paths import OUTPUTS, REVIEW

SEED = 20261226
SLOT_M = 500.0
NEAR_VILLAGE_M = 2000.0
NEAR_JUNCTION_M = 250.0
N_RANDOM = 30


def divided_at(marks: pd.DataFrame, chain_m: float) -> bool:
    if marks.empty:
        return True
    i = (marks["chainage_m"] - chain_m).abs().idxmin()
    return bool(marks.loc[i, "divided"])


def main() -> None:
    REVIEW.mkdir(parents=True, exist_ok=True)
    earlier = REVIEW / "sites_to_check.csv"
    backup = REVIEW / "sites_to_check_earlier.csv"
    if earlier.exists() and not backup.exists():
        backup.write_text(earlier.read_text(encoding="utf-8"), encoding="utf-8")

    ref, origin, nh16 = reference_line()
    marks = pd.read_csv(OUTPUTS / "NH16_divided_marks.csv")
    pairs = pd.read_csv(OUTPUTS / "across_nh16_reference_pairs.csv")
    affected = pairs[
        (pairs["kind"] == "high school")
        & (pairs["nearest_across"])
        & (~pairs["side_uncertain"])
        & (pairs["nearest_m"] <= 3000)
    ]
    crossings = pd.read_csv(OUTPUTS / "crossings_nh16_reference.csv")
    junction_m = crossings.loc[
        crossings["kind"].isin(["at-grade junction", "under or over", "mapped crossing"]),
        "chain_m",
    ].to_numpy()

    slots = []
    n = int(np.ceil(ref.length / SLOT_M))
    for i in range(n):
        start = i * SLOT_M
        end = min(ref.length, (i + 1) * SLOT_M)
        mid = (start + end) / 2
        full_chain = origin + mid
        if not divided_at(marks, full_chain):
            continue
        near_village = False
        for rec in affected.itertuples():
            # home_km is along the full NH-16 line
            if abs(rec.home_km * 1000.0 - full_chain) <= NEAR_VILLAGE_M:
                near_village = True
                break
        if not near_village:
            continue
        pt = ref.interpolate(mid)
        lon, lat = unproject_xy(pt.x, pt.y)
        near_j = bool(len(junction_m) and np.min(np.abs(junction_m - mid)) <= NEAR_JUNCTION_M)
        slots.append(
            {
                "slot_id": f"S{i:03d}",
                "start_m": start,
                "end_m": end,
                "km_along_stretch": mid / 1000.0,
                "lon": lon,
                "lat": lat,
                "near_junction_or_bridge": near_j,
            }
        )
    frame = pd.DataFrame(slots)
    rng = np.random.default_rng(SEED)
    near = frame[frame["near_junction_or_bridge"]]
    far = frame[~frame["near_junction_or_bridge"]]
    n_near = min(len(near), N_RANDOM // 2)
    n_far = min(len(far), N_RANDOM - n_near)
    if n_near + n_far < N_RANDOM:
        n_near = min(len(near), N_RANDOM - n_far)
    picked_near = near.sample(n=n_near, random_state=SEED) if n_near else near.iloc[0:0]
    picked_far = far.sample(n=n_far, random_state=SEED + 1) if n_far else far.iloc[0:0]
    random_ids = set(picked_near["slot_id"]) | set(picked_far["slot_id"])

    rows = []
    for rec in frame.itertuples():
        if rec.slot_id not in random_ids:
            continue
        group_n = len(near) if rec.near_junction_or_bridge else len(far)
        group_pick = n_near if rec.near_junction_or_bridge else n_far
        rows.append(
            {
                "check_id": rec.slot_id,
                "pick": "random",
                "chance_picked": (group_pick / group_n) if group_n else None,
                "reason": "near junction or bridge" if rec.near_junction_or_bridge else "not near junction or bridge",
                "km_along_stretch": round(rec.km_along_stretch, 3),
                "lon": rec.lon,
                "lat": rec.lat,
                "satellite_map": f"https://www.google.com/maps?q={rec.lat:.6f},{rec.lon:.6f}&t=k",
                "question": "Is there a safe way across within 250 m? Underpass, footbridge or signal crossing counts. A gap in the median does not.",
                "safe_way_across": "",
                "imagery_date": "",
                "notes": "",
            }
        )

    # Planned sites and side-uncertain villages are chosen, not random.
    planned = pd.read_csv(OUTPUTS / "planner_sites_k10.csv")
    for i, rec in enumerate(planned.itertuples(), start=1):
        rows.append(
            {
                "check_id": f"P{i:02d}",
                "pick": "chosen",
                "chance_picked": "",
                "reason": "planned crossing site",
                "km_along_stretch": round(float(rec.km_along_stretch), 3),
                "lon": rec.lon,
                "lat": rec.lat,
                "satellite_map": f"https://www.google.com/maps?q={rec.lat:.6f},{rec.lon:.6f}&t=k",
                "question": "Is there a safe way across within 250 m? Underpass, footbridge or signal crossing counts. A gap in the median does not.",
                "safe_way_across": "",
                "imagery_date": "",
                "notes": "",
            }
        )

    uncertain = pd.read_csv(OUTPUTS / "side_uncertain.csv")
    uncertain = uncertain[uncertain["stretch"] == "NH-16 Chhatrapur to Khordha"]
    seen = set()
    u = 1
    pairs_u = pairs[pairs["side_uncertain"] & (pairs["kind"] == "high school")]
    for rec in pairs_u.itertuples():
        if rec.uid in seen:
            continue
        seen.add(rec.uid)
        lon, lat = unproject_xy(rec.home_x, rec.home_y)
        rows.append(
            {
                "check_id": f"U{u:02d}",
                "pick": "chosen",
                "chance_picked": "",
                "reason": "side uncertain village",
                "km_along_stretch": round(float(rec.home_km) - origin / 1000.0, 3),
                "lon": lon,
                "lat": lat,
                "satellite_map": f"https://www.google.com/maps?q={lat:.6f},{lon:.6f}&t=k",
                "question": "Is there a safe way across within 250 m? Underpass, footbridge or signal crossing counts. A gap in the median does not.",
                "safe_way_across": "",
                "imagery_date": "",
                "notes": rec.village,
            }
        )
        u += 1

    out = pd.DataFrame(rows)
    # Keep any answers already in the current file, matched by check_id.
    if earlier.exists():
        old = pd.read_csv(earlier)
        answer_cols = [c for c in ("safe_way_across", "crossing_seen (yes/no/unclear)", "imagery_date", "notes") if c in old.columns]
        if "check_id" in old.columns and answer_cols:
            old = old.set_index("check_id")
            for i, rec in out.iterrows():
                if rec["check_id"] in old.index:
                    for col in answer_cols:
                        value = old.loc[rec["check_id"], col]
                        if pd.notna(value) and str(value).strip():
                            target = "safe_way_across" if col.startswith("crossing_seen") else col
                            if target in out.columns and not str(out.at[i, target]).strip():
                                out.at[i, target] = value

    out.to_csv(REVIEW / "sites_to_check.csv", index=False)
    summary = {
        "slots_near_affected_villages": int(len(frame)),
        "random": int((out["pick"] == "random").sum()),
        "chosen": int((out["pick"] == "chosen").sum()),
        "answers_filled": int(out["safe_way_across"].astype(str).str.strip().ne("").sum()),
        "seed": SEED,
        "earlier_review_kept": str(backup.name) if backup.exists() else None,
    }
    (OUTPUTS / "review_slots_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
