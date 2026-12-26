import csv
from pathlib import Path

from pipeline.quick_plan import best_plan, load

ROOT = Path(__file__).resolve().parent.parent


def test_trying_every_plan_matches_the_planner():
    served, left = load()
    assert (len(served), sum(v["people"] for v in served)) == (9, 9120)
    assert (len(left), sum(v["people"] for v in left)) == (13, 10317)
    with (ROOT / "outputs" / "planner_compare.csv").open(encoding="utf-8") as f:
        planner = {int(r["k"]): int(r["our_people"]) for r in csv.DictReader(f)}
    for k in range(1, 8):
        assert best_plan(left, k)[0] == planner[k]
