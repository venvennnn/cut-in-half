"""Crash models for crossing demand. METHOD.md was committed before this fit."""
from __future__ import annotations

import json
import math

import arviz as az
import numpy as np
import pandas as pd
import pymc as pm
import statsmodels.api as sm
from scipy.stats import lognorm, nbinom

from crashtest.test import assign_segments, load_crashes
from pipeline.demand import L_KM, l_label
from pipeline.paths import OUTPUTS

SEED = 20261226
BLOCK_M = 10000.0
DRAWS = 800
TUNE = 800
CHAINS = 4
SAME_SIDE_L = 1.0


def l_prior() -> np.ndarray:
    dens = np.array([lognorm.pdf(l, s=0.5, scale=1.0) for l in L_KM], dtype=float)
    return dens / dens.sum()


def load_segments() -> pd.DataFrame:
    segs = pd.read_csv(OUTPUTS / "nh2_segments_500m.csv")
    demand = pd.read_csv(OUTPUTS / "demand_nh2.csv")
    rows = []
    for rec in segs.itertuples():
        part = demand[(demand["mid_m"] >= rec.start_m) & (demand["mid_m"] < rec.end_m)]
        row = {"segment_id": int(rec.segment_id)}
        for l_km in L_KM:
            label = l_label(l_km)
            row[f"crossing_L{label}"] = float(part[f"crossing_L{label}"].sum()) if len(part) else 0.0
            row[f"same_side_L{label}"] = float(part[f"same_side_L{label}"].sum()) if len(part) else 0.0
        rows.append(row)
    return segs.merge(pd.DataFrame(rows), on="segment_id", how="left")


def attach_counts(segs: pd.DataFrame, crashes: pd.DataFrame, mask) -> pd.DataFrame:
    counts = crashes[mask].groupby("segment_id").size()
    out = segs.copy()
    out["crashes"] = out["segment_id"].map(counts).fillna(0).astype(int)
    return out


def aggregate_1km(df: pd.DataFrame) -> pd.DataFrame:
    work = df.copy()
    work["segment_id"] = work["segment_id"] // 2
    agg = {
        "crashes": "sum",
        "pop_0_250": "sum",
        "pop_250_500": "sum",
        "pop_500_1000": "sum",
        "junctions": "sum",
        "town": "max",
        "share_across": "mean",
        "published_km": "mean",
        "start_m": "min",
        "end_m": "max",
        "mid_m": "mean",
    }
    for l_km in L_KM:
        label = l_label(l_km)
        agg[f"crossing_L{label}"] = "sum"
        agg[f"same_side_L{label}"] = "sum"
    return work.groupby("segment_id", as_index=False).agg(agg)


def raw_columns(df: pd.DataFrame, model: str, l_km: float) -> dict[str, np.ndarray]:
    raw: dict[str, np.ndarray] = {}
    if model == "M0":
        return raw
    for name in ("pop_0_250", "pop_250_500", "pop_500_1000"):
        raw[name] = np.log1p(df[name].astype(float).to_numpy())
    if model == "M1":
        return raw
    label_same = l_label(SAME_SIDE_L)
    raw["same_side"] = np.log1p(df[f"same_side_L{label_same}"].astype(float).to_numpy())
    raw["town"] = df["town"].astype(float).to_numpy()
    if model != "M2_no_junctions":
        raw["junctions"] = df["junctions"].astype(float).to_numpy()
    if model == "M3":
        raw["share_across"] = df["share_across"].astype(float).to_numpy()
    if model in ("M4", "M5"):
        raw["demand"] = np.log1p(df[f"crossing_L{l_label(l_km)}"].astype(float).to_numpy())
    return raw


def standardise(raw: dict[str, np.ndarray], stats: dict | None) -> tuple[np.ndarray, list[str], dict]:
    cols = list(raw)
    built = {} if stats is None else stats
    columns = []
    kept = []
    for name in cols:
        values = np.asarray(raw[name], dtype=float)
        if stats is None:
            sd = float(np.std(values))
            if sd < 1e-8:
                continue
            built[name] = {"mean": float(np.mean(values)), "sd": sd}
        elif name not in built:
            continue
        columns.append((values - built[name]["mean"]) / built[name]["sd"])
        kept.append(name)
    X = np.column_stack(columns) if columns else np.zeros((len(next(iter(raw.values()))) if raw else 0, 0))
    if not raw:
        X = np.zeros((0, 0))
    return X, kept, built


def design(df: pd.DataFrame, model: str, l_km: float, stats: dict | None):
    raw = raw_columns(df, model, l_km)
    if model == "M0":
        return np.zeros((len(df), 0)), [], {}
    X, cols, built = standardise(raw, stats)
    if X.shape[0] == 0:
        X = np.zeros((len(df), 0))
    return X, cols, built


def fit_model(df: pd.DataFrame, model: str, l_km: float = 1.0, estimate_l: bool = False, draws: int = DRAWS, tune: int = TUNE):
    y = df["crashes"].astype(int).to_numpy()
    km = df["mid_m"].astype(float).to_numpy() / 1000.0
    prior = l_prior()
    with pm.Model():
        alpha = pm.Normal("alpha", 0.0, 1.5)
        disp = pm.HalfNormal("disp", 2.0)
        eta = alpha
        stored = {"model": model, "estimate_l": estimate_l, "l_km": l_km}
        if estimate_l and model in ("M4", "M5"):
            base_X, base_cols, base_stats = design(df, "M2", SAME_SIDE_L, None)
            demand_cols = []
            by_l = {}
            for cand in L_KM:
                demand = np.log1p(df[f"crossing_L{l_label(cand)}"].astype(float).to_numpy())
                sd = float(np.std(demand)) or 1.0
                mean = float(np.mean(demand))
                by_l[str(cand)] = {"mean": mean, "sd": sd}
                demand_cols.append((demand - mean) / sd)
            demand_mat = np.column_stack(demand_cols)
            l_idx = pm.Categorical("l_idx", p=prior)
            beta = pm.Normal("beta", 0.0, 0.5, shape=base_X.shape[1] + 1)
            selected = demand_mat[:, 0]
            for i in range(1, len(L_KM)):
                selected = pm.math.switch(pm.math.eq(l_idx, i), demand_mat[:, i], selected)
            eta = alpha + pm.math.dot(base_X, beta[:-1]) + beta[-1] * selected
            stored.update({"cols": base_cols + ["demand"], "stats": base_stats, "by_l": by_l})
        elif model != "M0":
            X, cols, stats = design(df, model, l_km, None)
            if X.shape[1]:
                beta = pm.Normal("beta", 0.0, 0.5, shape=X.shape[1])
                eta = alpha + pm.math.dot(X, beta)
            stored.update({"cols": cols, "stats": stats})
        else:
            stored.update({"cols": [], "stats": {}})
        if model == "M5":
            ell = pm.LogNormal("ell", mu=math.log(4.0), sigma=0.7)
            amp = pm.HalfNormal("amp", 0.5)
            cov = amp**2 * pm.gp.cov.Matern32(1, ls=ell)
            gp = pm.gp.Latent(cov_func=cov)
            f = gp.prior("f", X=km[:, None])
            eta = eta + f
        mu = pm.math.exp(eta)
        pm.NegativeBinomial("y", mu=mu, alpha=disp, observed=y)
        idata = pm.sample(
            draws=draws,
            tune=tune,
            chains=CHAINS,
            cores=min(4, CHAINS),
            random_seed=SEED,
            progressbar=False,
            target_accept=0.9,
        )
    stored["idata"] = idata
    return stored


def health(idata) -> dict:
    names = [v for v in idata.posterior.data_vars if v != "f"]
    summary = az.summary(idata, var_names=names)
    rhat = float(summary["r_hat"].max())
    ess = float(summary["ess_bulk"].min())
    divergences = int(idata.sample_stats["diverging"].sum().values)
    ok = rhat < 1.01 and ess > 400 and divergences == 0
    return {"rhat_max": rhat, "ess_min": ess, "divergences": divergences, "ok": bool(ok)}


def demand_effect(fit: dict) -> dict:
    if fit["model"] not in ("M4", "M5") or "beta" not in fit["idata"].posterior:
        return {}
    beta = fit["idata"].posterior["beta"].values.reshape(-1, fit["idata"].posterior["beta"].shape[-1])
    draws = beta[:, -1]
    out = {
        "mean": float(np.mean(draws)),
        "p05": float(np.quantile(draws, 0.05)),
        "p95": float(np.quantile(draws, 0.95)),
        "p_above_zero": float(np.mean(draws > 0)),
    }
    if fit.get("estimate_l") and "l_idx" in fit["idata"].posterior:
        idx = fit["idata"].posterior["l_idx"].values.reshape(-1).astype(int)
        counts = np.bincount(idx, minlength=len(L_KM)).astype(float)
        out["L_posterior"] = {str(L_KM[i]): float(counts[i] / counts.sum()) for i in range(len(L_KM))}
        out["L_mode"] = float(L_KM[int(np.argmax(counts))])
    return out


def test_design(fit: dict, test: pd.DataFrame, l_km: float) -> np.ndarray:
    if fit["model"] == "M0":
        return np.zeros((len(test), 0))
    if fit.get("estimate_l"):
        base_X, _, _ = design(test, "M2", SAME_SIDE_L, fit["stats"])
        demand = np.log1p(test[f"crossing_L{l_label(l_km)}"].astype(float).to_numpy())
        scaled = (demand - fit["by_l"][str(l_km)]["mean"]) / fit["by_l"][str(l_km)]["sd"]
        return np.column_stack([base_X, scaled])
    X, _, _ = design(test, fit["model"], l_km, fit["stats"])
    return X


def predict(fit: dict, test: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    idata = fit["idata"]
    alpha = idata.posterior["alpha"].values.reshape(-1)
    disp = idata.posterior["disp"].values.reshape(-1)
    n = len(alpha)
    y = test["crashes"].astype(int).to_numpy()
    if fit["model"] == "M0":
        mu = np.exp(alpha)[:, None] * np.ones((1, len(test)))
    elif fit.get("estimate_l"):
        beta = idata.posterior["beta"].values.reshape(n, -1)
        l_idx = idata.posterior["l_idx"].values.reshape(-1).astype(int)
        mu = np.zeros((n, len(test)))
        for d in range(n):
            X = test_design(fit, test, L_KM[int(l_idx[d])])
            mu[d] = np.exp(alpha[d] + X @ beta[d])
    else:
        beta = idata.posterior["beta"].values.reshape(n, -1) if "beta" in idata.posterior else np.zeros((n, 0))
        X = test_design(fit, test, fit["l_km"])
        mu = np.exp(alpha[:, None] + (beta @ X.T if X.shape[1] else 0.0))
    dens = np.zeros((n, len(test)))
    for d in range(n):
        mu_d = np.clip(mu[d], 1e-9, 1e6)
        a = max(float(disp[d]), 1e-6)
        dens[d] = nbinom.logpmf(y, a, a / (a + mu_d))
    peak = dens.max(axis=0)
    logpd = peak + np.log(np.mean(np.exp(dens - peak), axis=0))
    return logpd, mu.mean(axis=0)


def block_ids(df: pd.DataFrame) -> np.ndarray:
    return (df["start_m"].astype(float) // BLOCK_M).astype(int).to_numpy()


def hidden_scores(df: pd.DataFrame, model: str, estimate_l: bool = False) -> dict:
    blocks = block_ids(df)
    rows = []
    health_ok = 0
    for block in sorted(set(blocks.tolist())):
        train = df.loc[blocks != block].reset_index(drop=True)
        test = df.loc[blocks == block].reset_index(drop=True)
        fit = fit_model(train, model, estimate_l=estimate_l and model in ("M4", "M5"))
        h = health(fit["idata"])
        health_ok += int(h["ok"])
        logpd, mu = predict(fit, test)
        order = np.argsort(-mu)
        n_top = max(1, int(math.ceil(0.2 * len(test))))
        crash_share = float(test["crashes"].to_numpy()[order[:n_top]].sum() / test["crashes"].sum()) if test["crashes"].sum() else float("nan")
        rows.append(
            {
                "model": model,
                "block": int(block),
                "n_segments": int(len(test)),
                "crashes": int(test["crashes"].sum()),
                "logpd_sum": float(np.sum(logpd)),
                "top20_crash_share": crash_share,
                "health_ok": bool(h["ok"]),
                "predicted": [float(x) for x in mu],
                "actual": [int(x) for x in test["crashes"]],
                "segment_id": [int(x) for x in test["segment_id"]],
            }
        )
    table = pd.DataFrame([{k: r[k] for k in r if k not in ("predicted", "actual", "segment_id")} for r in rows])
    weights = table["crashes"].clip(lower=0)
    top = table["top20_crash_share"]
    top_share = float(np.average(top[weights > 0], weights=weights[weights > 0])) if (weights > 0).any() else float("nan")
    return {
        "rows": rows,
        "logpd_sum": float(table["logpd_sum"].sum()),
        "top20_crash_share": top_share,
        "health_ok_blocks": int(health_ok),
        "n_blocks": int(len(table)),
    }


def resample_diff(m4_rows: list[dict], m2_rows: list[dict]) -> dict:
    a = {r["block"]: r["logpd_sum"] for r in m4_rows}
    b = {r["block"]: r["logpd_sum"] for r in m2_rows}
    keys = sorted(set(a) & set(b))
    diffs = np.array([a[k] - b[k] for k in keys], dtype=float)
    rng = np.random.default_rng(SEED)
    boots = np.array([rng.choice(diffs, size=len(diffs), replace=True).mean() for _ in range(4000)])
    return {
        "mean_diff": float(diffs.mean()),
        "p05": float(np.quantile(boots, 0.05)),
        "p95": float(np.quantile(boots, 0.95)),
        "n_blocks": int(len(diffs)),
        "m4_beats_m2": bool(diffs.mean() > 0),
    }


def mle_demand_coef(df: pd.DataFrame) -> float | None:
    raw = raw_columns(df, "M4", 1.0)
    X, cols, _ = standardise(raw, None)
    y = df["crashes"].astype(float)
    X = sm.add_constant(X, has_constant="add")
    try:
        fit = sm.NegativeBinomial(y, X, loglike_method="nb2").fit(disp=False, maxiter=200)
    except Exception:
        return None
    if not fit.mle_retvals.get("converged", False):
        return None
    # statsmodels puts the dispersion alpha last. Demand is the last regression coefficient.
    coefs = fit.params.drop(labels=["alpha"], errors="ignore")
    return float(coefs.iloc[-1])


def circular_shift(df: pd.DataFrame) -> dict:
    observed = mle_demand_coef(df)
    if observed is None:
        return {"p": None, "observed_coef": None, "shifts_valid": 0}
    counts = df["crashes"].to_numpy()
    more = 0
    valid = 0
    for shift in range(len(counts)):
        shifted = df.copy()
        shifted["crashes"] = np.roll(counts, shift)
        coef = mle_demand_coef(shifted)
        if coef is None:
            continue
        valid += 1
        if abs(coef) >= abs(observed) - 1e-12:
            more += 1
    return {
        "p": (more / valid) if valid else None,
        "observed_coef": observed,
        "shifts_valid": valid,
        "note": "Circular shift uses a maximum-likelihood negative binomial with the same predictors. The main effects use PyMC.",
    }


def posterior_predictive(fit: dict, df: pd.DataFrame) -> dict:
    idata = fit["idata"]
    alpha = idata.posterior["alpha"].values.reshape(-1)
    disp = idata.posterior["disp"].values.reshape(-1)
    beta = idata.posterior["beta"].values.reshape(len(alpha), -1)
    rng = np.random.default_rng(SEED)
    pick = rng.choice(len(alpha), size=min(200, len(alpha)), replace=False)
    zero_shares = []
    maxima = []
    for d in pick:
        if fit.get("estimate_l"):
            l_idx = int(idata.posterior["l_idx"].values.reshape(-1)[d])
            X = test_design(fit, df, L_KM[l_idx])
        else:
            X = test_design(fit, df, fit["l_km"])
        mu = np.clip(np.exp(alpha[d] + X @ beta[d]), 1e-9, 1e6)
        a = max(float(disp[d]), 1e-6)
        draw = rng.negative_binomial(a, a / (a + mu))
        zero_shares.append(float(np.mean(draw == 0)))
        maxima.append(float(np.max(draw)))
    actual = df["crashes"].to_numpy()
    return {
        "actual_zero_share": float(np.mean(actual == 0)),
        "simulated_zero_share_mean": float(np.mean(zero_shares)),
        "actual_max": int(actual.max()),
        "simulated_max_mean": float(np.mean(maxima)),
        "simulated_max_p95": float(np.quantile(maxima, 0.95)),
    }


def compare_models(df: pd.DataFrame, label: str, models: tuple[str, ...]) -> dict:
    scores = {}
    for model in models:
        print(f"{label} {model}", flush=True)
        scores[model] = hidden_scores(df, model, estimate_l=(model == "M4"))
    diff = resample_diff(scores["M4"]["rows"], scores["M2"]["rows"]) if "M4" in scores and "M2" in scores else {}
    return {"label": label, "scores": {m: {k: scores[m][k] for k in ("logpd_sum", "top20_crash_share", "health_ok_blocks", "n_blocks")} for m in scores}, "m4_minus_m2": diff, "rows": scores}


def decision(main: dict, without: dict) -> dict:
    diff = main["m4_minus_m2"]
    without_diff = without["m4_minus_m2"]
    direction_holds = bool(diff.get("mean_diff", 0) > 0 and without_diff.get("mean_diff", 0) > 0)
    passed = bool(diff.get("m4_beats_m2") and diff.get("p05", -1) > 0 and direction_holds)
    if passed:
        text = "Crossing demand predicted hidden pedestrian crashes better than population and activity alone."
    else:
        text = "Crossing demand did not predict crashes better than population and activity alone."
    return {
        "passed": passed,
        "direction_holds_without_490_500": direction_holds,
        "sentence": text,
        "rule": "Demand adds something only if M4 beats M2 on hidden blocks, the 90% interval is above zero, and the direction holds without km 490 to 500.",
    }


def main() -> None:
    OUTPUTS.mkdir(parents=True, exist_ok=True)
    segs = load_segments()
    crashes = assign_segments(load_crashes(), segs, float(segs["end_m"].max()))
    ped = attach_counts(segs, crashes, crashes["pedestrian"])
    models = ("M0", "M1", "M2", "M3", "M4")

    main_cmp = compare_models(ped, "pedestrian_500m", models)
    keep = ~ped["published_km"].between(490, 500)
    without = compare_models(ped.loc[keep].reset_index(drop=True), "without_490_500", ("M2", "M4"))
    rural = compare_models(ped.loc[ped["town"] == 0].reset_index(drop=True), "rural", ("M2", "M4"))
    one_km = compare_models(aggregate_1km(ped), "pedestrian_1km", ("M2", "M4"))
    no_junc = hidden_scores(ped, "M2_no_junctions")

    print("full fits", flush=True)
    fit_m4 = fit_model(ped, "M4", estimate_l=True)
    fit_m2 = fit_model(ped, "M2")
    # A latent Matern GP on this road did not finish a single fit in 16 minutes.
    # M5 is skipped and reported as too slow. M0 to M4 stay on PyMC.
    fit_m5 = None
    health_m4 = health(fit_m4["idata"])
    health_m5 = {"ok": False, "skipped": "M5 latent Gaussian process was too slow on this machine"}

    non_ped = attach_counts(segs, crashes, ~crashes["pedestrian"])
    contrast = compare_models(non_ped, "no_pedestrian", ("M2", "M4"))
    two = attach_counts(segs, crashes, crashes["two_wheeler"])
    two_wheeler = compare_models(two, "two_wheeler_exploratory", ("M2", "M4"))

    decided = decision(main_cmp, without)
    shift = circular_shift(ped)
    ppc = posterior_predictive(fit_m4, ped) if health_m4["ok"] else {"skipped": "M4 sampler health failed"}

    comparison_rows = []
    for bundle in (main_cmp, without, rural, one_km, contrast, two_wheeler):
        for model, score in bundle["scores"].items():
            comparison_rows.append({"label": bundle["label"], "model": model, **score})
    comparison_rows.append({"label": "pedestrian_500m", "model": "M2_no_junctions", "logpd_sum": no_junc["logpd_sum"], "top20_crash_share": no_junc["top20_crash_share"], "health_ok_blocks": no_junc["health_ok_blocks"], "n_blocks": no_junc["n_blocks"]})
    pd.DataFrame(comparison_rows).to_csv(OUTPUTS / "demand_model_comparison.csv", index=False)

    block_rows = []
    for bundle in (main_cmp, contrast):
        for model, score in bundle["rows"].items():
            for row in score["rows"]:
                block_rows.append({"label": bundle["label"], **{k: row[k] for k in row if k not in ("predicted", "actual", "segment_id")}})
    pd.DataFrame(block_rows).to_csv(OUTPUTS / "demand_model_blocks.csv", index=False)

    report = {
        "done_after_seeing_an_earlier_result": True,
        "earlier_crash_test": "not supported",
        "n_segments": int(len(ped)),
        "n_pedestrian_crashes": int(ped["crashes"].sum()),
        "main": {k: main_cmp[k] for k in ("label", "scores", "m4_minus_m2")},
        "without_490_500": {k: without[k] for k in ("label", "scores", "m4_minus_m2")},
        "rural": {k: rural[k] for k in ("label", "scores", "m4_minus_m2")},
        "one_km": {k: one_km[k] for k in ("label", "scores", "m4_minus_m2")},
        "contrast_no_pedestrian": {k: contrast[k] for k in ("label", "scores", "m4_minus_m2")},
        "two_wheeler_exploratory": {k: two_wheeler[k] for k in ("label", "scores", "m4_minus_m2")},
        "m2_without_junctions": {k: no_junc[k] for k in ("logpd_sum", "top20_crash_share", "health_ok_blocks", "n_blocks")},
        "effect_m4": demand_effect(fit_m4) if health_m4["ok"] else {"not_reported": health_m4},
        "effect_m5": {"not_reported": health_m5},
        "m5_skipped": True,
        "health_m4": health_m4,
        "health_m5": health_m5,
        "circular_shift": shift,
        "posterior_predictive": ppc,
        "decision": decided,
        "L_prior": {str(L_KM[i]): float(l_prior()[i]) for i in range(len(L_KM))},
        "same_side_L_km": SAME_SIDE_L,
        "note": "Same-side activity uses L = 1 km. Crossing demand in M4 and M5 estimates L on the Part A grid. Today's crossings are not used. No NH-16 crash prediction is made.",
    }
    (OUTPUTS / "demand_model.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({"decision": decided, "effect_m4": report["effect_m4"], "health_m4": health_m4, "health_m5": health_m5}, indent=2))


if __name__ == "__main__":
    main()
