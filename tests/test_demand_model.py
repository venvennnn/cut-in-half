"""Made-up crash data. The model should recover a demand effect, and should not invent one."""
import numpy as np
import pandas as pd

from crashtest.demand_model import demand_effect, fit_model, health


def _frame(n: int, demand: np.ndarray, pop: np.ndarray, crashes: np.ndarray) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "segment_id": np.arange(n),
            "crashes": crashes,
            "pop_0_250": pop,
            "pop_250_500": pop * 0.5,
            "pop_500_1000": pop * 0.8,
            "junctions": np.zeros(n),
            "town": np.zeros(n),
            "share_across": np.zeros(n),
            "same_side_L1": pop,
            "crossing_L0p3": demand,
            "crossing_L0p5": demand,
            "crossing_L0p75": demand,
            "crossing_L1": demand,
            "crossing_L1p5": demand,
            "crossing_L2": demand,
            "crossing_L3": demand,
            "crossing_L5": demand,
            "same_side_L0p3": pop,
            "same_side_L0p5": pop,
            "same_side_L0p75": pop,
            "same_side_L1p5": pop,
            "same_side_L2": pop,
            "same_side_L3": pop,
            "same_side_L5": pop,
            "start_m": np.arange(n) * 500.0,
            "mid_m": np.arange(n) * 500.0 + 250.0,
            "published_km": np.arange(n) * 0.5,
        }
    )


def test_known_demand_effect_is_found():
    rng = np.random.default_rng(20261226)
    n = 80
    demand = rng.uniform(0.2, 4.0, n)
    pop = rng.uniform(50, 400, n)
    mu = np.exp(-0.4 + 0.9 * (np.log1p(demand) - np.log1p(demand).mean()) / np.log1p(demand).std())
    crashes = rng.poisson(mu)
    df = _frame(n, demand, pop, crashes)
    fit = fit_model(df, "M4", estimate_l=False, draws=400, tune=400)
    effect = demand_effect(fit)
    assert effect["mean"] > 0.2
    assert effect["p05"] > 0


def test_population_only_does_not_invent_demand():
    rng = np.random.default_rng(7)
    n = 80
    pop = rng.uniform(50, 400, n)
    demand = rng.uniform(0.2, 4.0, n)
    mu = np.exp(-0.2 + 0.004 * pop)
    crashes = rng.poisson(mu)
    df = _frame(n, demand, pop, crashes)
    fit = fit_model(df, "M4", estimate_l=False, draws=400, tune=400)
    effect = demand_effect(fit)
    assert effect["p05"] < 0 < effect["p95"]
    assert health(fit["idata"])["divergences"] == 0
