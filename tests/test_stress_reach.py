import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_stress_reports_fixed_site_reach_share():
    rows = list(csv.DictReader((ROOT / "outputs" / "stress.csv").open(encoding="utf-8")))
    assert rows
    for row in rows:
        assert row["reach_share_median"] != ""
        median = float(row["reach_share_median"])
        low = float(row["reach_share_p10"])
        high = float(row["reach_share_p90"])
        assert 0 <= low <= median <= high <= 1.0000001
    schools = next(row for row in rows if row["test"] == "remove_20pct_high_schools")
    moved = next(row for row in rows if row["test"] == "move_settlements_100m")
    assert float(schools["share_runs_same_top10"]) < 0.8
    assert float(moved["share_runs_same_top10"]) < 0.8
