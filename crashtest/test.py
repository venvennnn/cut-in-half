"""Run the crash test described in METHOD.md. Do not change the method after seeing results."""
from __future__ import annotations

import json

import numpy as np
import pandas as pd
import statsmodels.api as sm

from crashtest.chainage import parse_km
from pipeline.paths import OUTPUTS, RAW

START_KM = 398.24
END_KM = 521.12


def load_crashes() -> pd.DataFrame:
    rows = pd.read_csv(RAW / "nhai_two_highways.csv", encoding="latin-1")
    rows["km"] = rows["Accident_Location_A_Chainage_km"].map(parse_km)
    rows = rows[rows["km"].notna() & (rows["km"] >= 398) & (rows["km"] <= 522)].copy()
    key_cols = [c for c in rows.columns if c not in ("Sl No", "Accident_Index", "km")]
    rows = rows.drop_duplicates(key_cols)
    veh_cols = [f"Vehicle_Type_Involved_J_V{i}" for i in range(1, 5)]
    nat_cols = [f"Nature_of_Accident_B{i}" for i in (1, 2, 3)]

    def code_text(value) -> str:
        if pd.isna(value):
            return ""
        text = str(value).strip()
        if text.endswith(".0") and text[:-2].lstrip("-").isdigit():
            text = text[:-2]
        return text

    veh = rows[veh_cols].map(code_text)
    nat = rows[nat_cols].map(lambda v: code_text(v).lower())
    rows["pedestrian"] = veh.eq("9").any(axis=1) | nat.eq("7b").any(axis=1)
    rows["two_wheeler"] = veh.eq("6").any(axis=1)
    rows["urban"] = rows["Accident_Location_A"].astype(str).str.strip().eq("1")
    return rows


def assign_segments(crashes: pd.DataFrame, segs: pd.DataFrame, line_length_m: float) -> pd.DataFrame:
    # METHOD: place by published chainage scaled onto our line
    crashes = crashes.copy()
    crashes["along_m"] = (crashes["km"] - START_KM) / (END_KM - START_KM) * line_length_m
    crashes["along_m"] = crashes["along_m"].clip(0, line_length_m - 1e-6)
    width = segs["end_m"].iloc[0] - segs["start_m"].iloc[0]
    crashes["segment_id"] = (crashes["along_m"] // width).astype(int).clip(0, len(segs) - 1)
    return crashes


def nb_model(df: pd.DataFrame, outcome: str, with_measure: bool):
    y = df[outcome].astype(float)
    cols = ["pop_0_250", "pop_250_500", "pop_500_1000", "places_500m", "junctions", "town"]
    X = df[cols].astype(float).copy()
    # Scale population so the negative binomial fit is numerically stable.
    # This does not change the rate ratio for share_across.
    for col in ("pop_0_250", "pop_250_500", "pop_500_1000"):
        X[col] = X[col] / 1000.0
    if with_measure:
        X["share_across"] = df["share_across"].astype(float)
    # A control that does not vary cannot be estimated. Drop it and record that.
    keep = [c for c in X.columns if X[c].nunique(dropna=False) > 1]
    dropped = [c for c in X.columns if c not in keep]
    X = sm.add_constant(X[keep], has_constant="add")
    try:
        model = sm.NegativeBinomial(y, X, loglike_method="nb2")
        fit = model.fit(disp=False, maxiter=200)
        fit._dropped_controls = dropped
        if not fit.mle_retvals.get("converged", False):
            return RuntimeError("negative binomial fit did not converge")
        return fit
    except Exception as exc:
        return exc


def rate_ratio(fit) -> dict:
    if isinstance(fit, Exception):
        return {"error": str(fit)}
    if "share_across" not in fit.params:
        return {"error": "no measure"}
    coef = float(fit.params["share_across"])
    se = float(fit.bse["share_across"])
    rr = float(np.exp(coef))
    lo = float(np.exp(coef - 1.96 * se))
    hi = float(np.exp(coef + 1.96 * se))
    return {
        "rate_ratio": rr,
        "ci_low": lo,
        "ci_high": hi,
        "coef": coef,
        "pvalue_model": float(fit.pvalues["share_across"]),
        "dropped_controls": list(getattr(fit, "_dropped_controls", [])),
    }


def circular_shift_p(df: pd.DataFrame, outcome: str) -> dict:
    """Slide crash counts along the road. Compare the observed coefficient with every shift."""
    base = nb_model(df, outcome, True)
    obs = rate_ratio(base)
    if "coef" not in obs:
        return {"error": obs.get("error"), "p": None}
    observed = obs["coef"]
    counts = df[outcome].to_numpy()
    n = len(counts)
    more_extreme = 0
    valid = 0
    for shift in range(n):
        shifted = df.copy()
        shifted[outcome] = np.roll(counts, shift)
        fit = nb_model(shifted, outcome, True)
        rr = rate_ratio(fit)
        if "coef" not in rr:
            continue
        valid += 1
        if abs(rr["coef"]) >= abs(observed) - 1e-12:
            more_extreme += 1
    p = more_extreme / valid if valid else None
    return {"p": p, "shifts_valid": valid, "observed_coef": observed}


def run_one(segs: pd.DataFrame, crashes: pd.DataFrame, outcome_mask, label: str) -> dict:
    counts = crashes[outcome_mask].groupby("segment_id").size()
    df = segs.copy()
    df["crashes"] = df["segment_id"].map(counts).fillna(0).astype(int)
    with_m = rate_ratio(nb_model(df, "crashes", True))
    without = nb_model(df, "crashes", False)
    shift = circular_shift_p(df, "crashes")
    return {
        "label": label,
        "n_segments": int(len(df)),
        "n_crashes": int(df["crashes"].sum()),
        "with_measure": with_m,
        "circular_shift": shift,
        "without_measure_aic": None if isinstance(without, Exception) else float(without.aic),
    }


def urban_check(crashes: pd.DataFrame, segs: pd.DataFrame) -> dict:
    towns = segs.loc[segs["town"] == 1, "mid_m"].to_numpy()
    placed = crashes.merge(segs[["segment_id", "mid_m", "town"]], on="segment_id", how="left")

    def nearest_town_m(mid):
        if len(towns) == 0 or pd.isna(mid):
            return None
        return float(min(abs(towns - mid)))

    placed["town_m"] = placed["mid_m"].map(nearest_town_m)
    urban = placed[placed["urban"]]
    rural = placed[~placed["urban"]]
    return {
        "urban_crashes": int(len(urban)),
        "rural_crashes": int(len(rural)),
        "urban_median_m_to_town_segment": None if urban["town_m"].dropna().empty else float(urban["town_m"].median()),
        "rural_median_m_to_town_segment": None if rural["town_m"].dropna().empty else float(rural["town_m"].median()),
        "urban_share_on_town_segment": None if urban.empty else float((urban["town"] == 1).mean()),
        "rural_share_on_town_segment": None if rural.empty else float((rural["town"] == 1).mean()),
        "note": "Accident_Location_A is a check only. It was not used to move the line.",
    }


def main() -> None:
    segs = pd.read_csv(OUTPUTS / "nh2_segments_500m.csv")
    line_length_m = float(segs["end_m"].max())
    crashes = assign_segments(load_crashes(), segs, line_length_m)
    crashes.to_csv(OUTPUTS / "nh2_crashes_placed.csv", index=False)

    results = []
    results.append(run_one(segs, crashes, crashes["pedestrian"], "pedestrian_500m"))
    # without km 490-500
    keep = ~segs["published_km"].between(490, 500)
    results.append(run_one(segs[keep].reset_index(drop=True), crashes, crashes["pedestrian"], "pedestrian_without_490_500"))
    # Rural segments: no OSM town or city within 2 km of the segment midpoint.
    rural_segs = segs[segs["town"] == 0].reset_index(drop=True)
    rural_crashes = crashes.copy()
    # Re-bin only crashes whose original segment is rural; others stay out of this arm.
    rural_ids = set(segs.loc[segs["town"] == 0, "segment_id"])
    rural_crashes = rural_crashes[rural_crashes["segment_id"].isin(rural_ids)].copy()
    id_map = {old: new for new, old in enumerate(sorted(rural_ids))}
    rural_crashes["segment_id"] = rural_crashes["segment_id"].map(id_map)
    rural_segs["segment_id"] = rural_segs["segment_id"].map(id_map)
    results.append(run_one(rural_segs, rural_crashes, rural_crashes["pedestrian"], "pedestrian_rural_segments"))
    results.append(run_one(segs, crashes, ~crashes["pedestrian"], "non_pedestrian"))
    results.append(run_one(segs, crashes, crashes["two_wheeler"], "two_wheeler_exploratory"))

    # 1 km segments: aggregate pairs
    segs1 = segs.copy()
    segs1["segment_id"] = segs1["segment_id"] // 2
    agg = segs1.groupby("segment_id", as_index=False).agg(
        {
            "share_across": "mean",
            "pop_0_250": "sum",
            "pop_250_500": "sum",
            "pop_500_1000": "sum",
            "places_500m": "sum",
            "junctions": "sum",
            "town": "max",
            "published_km": "mean",
            "start_m": "min",
            "end_m": "max",
        }
    )
    crashes1 = crashes.copy()
    crashes1["segment_id"] = crashes1["segment_id"] // 2
    results.append(run_one(agg, crashes1, crashes1["pedestrian"], "pedestrian_1km"))

    # location error: jitter crashes by +/- 0.5 km, 50 draws, fixed seed
    rng = np.random.default_rng(20261226)
    directions = []
    base_rr = results[0]["with_measure"].get("rate_ratio")
    for i in range(50):
        jittered = crashes.copy()
        jittered["along_m"] = (jittered["along_m"] + rng.uniform(-500, 500, len(jittered))).clip(0, line_length_m - 1e-6)
        width = segs["end_m"].iloc[0] - segs["start_m"].iloc[0]
        jittered["segment_id"] = (jittered["along_m"] // width).astype(int).clip(0, len(segs) - 1)
        counts = jittered[jittered["pedestrian"]].groupby("segment_id").size()
        tmp = segs.copy()
        tmp["crashes"] = tmp["segment_id"].map(counts).fillna(0).astype(int)
        rr = rate_ratio(nb_model(tmp, "crashes", True)).get("rate_ratio")
        if rr is not None and base_rr is not None:
            directions.append((rr - 1) * (base_rr - 1) > 0)
    # line shift +/- 1 km: shift segment measures relative to crashes
    line_hold = []
    for shift_m in (-1000, -500, 500, 1000):
        shifted = crashes.copy()
        shifted["along_m"] = (shifted["along_m"] + shift_m).clip(0, line_length_m - 1e-6)
        width = segs["end_m"].iloc[0] - segs["start_m"].iloc[0]
        shifted["segment_id"] = (shifted["along_m"] // width).astype(int).clip(0, len(segs) - 1)
        counts = shifted[shifted["pedestrian"]].groupby("segment_id").size()
        tmp = segs.copy()
        tmp["crashes"] = tmp["segment_id"].map(counts).fillna(0).astype(int)
        rr = rate_ratio(nb_model(tmp, "crashes", True)).get("rate_ratio")
        if rr is not None and base_rr is not None:
            line_hold.append((rr - 1) * (base_rr - 1) > 0)

    main = results[0]
    rr = main["with_measure"]
    p = main["circular_shift"].get("p")
    without = next(r for r in results if r["label"] == "pedestrian_without_490_500")
    direction_holds = (
        "rate_ratio" in rr
        and "rate_ratio" in without["with_measure"]
        and (rr["rate_ratio"] - 1) * (without["with_measure"]["rate_ratio"] - 1) > 0
    )
    supported = (
        "ci_low" in rr
        and rr["ci_low"] > 1
        and p is not None
        and p < 0.05
        and direction_holds
    )
    report = {
        "method_commit_required": True,
        "supported": bool(supported),
        "reading": "supported" if supported else "not supported",
        "results": results,
        "jitter_direction_holds_share": float(np.mean(directions)) if directions else None,
        "line_shift_direction_holds_share": float(np.mean(line_hold)) if line_hold else None,
        "published_intermediate_km_marks": json.loads((OUTPUTS / "nh2_km_check.json").read_text())
        if (OUTPUTS / "nh2_km_check.json").exists()
        else "km check file missing",
        "location_error_m": 500,
        "location_error_note": "Published intermediate marks are named ranges and village points, not surveyed stones, so each crash was moved by up to 500 m.",
        "urban_check": urban_check(crashes, segs),
        "crash_counts": {
            "rows_after_dedup": int(len(crashes)),
            "pedestrian": int(crashes["pedestrian"].sum()),
            "two_wheeler": int(crashes["two_wheeler"].sum()),
        },
    }
    (OUTPUTS / "crash_test.json").write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("supported", "reading", "crash_counts", "jitter_direction_holds_share")}, indent=2))
    print(json.dumps(results[0], indent=2, default=str))


if __name__ == "__main__":
    main()
