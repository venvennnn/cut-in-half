import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_underpass_file_keeps_confirmation_blank():
    rows = list(csv.DictReader((ROOT / "review" / "underpasses_seen.csv").open(encoding="utf-8")))
    assert len(rows) == 4
    assert "looked_at_by" in rows[0]
    assert "confirmed_by_person" in rows[0]
    assert all(row["confirmed_by_person"] == "" for row in rows)
    assert all(row["looked_at_by"] for row in rows)


def test_plan_after_underpass_check_matches_the_table():
    before = json.loads((ROOT / "outputs" / "planner_summary_before_check.json").read_text(encoding="utf-8"))
    after = json.loads((ROOT / "outputs" / "planner_summary.json").read_text(encoding="utf-8"))
    before_compare = list(csv.DictReader((ROOT / "outputs" / "planner_compare_before_check.csv").open(encoding="utf-8")))
    assert before["headline_villages"] == 22
    assert before["headline_people"] == 19437
    assert after["headline_villages"] == 22
    assert after["headline_people"] == 19437
    assert after["already_served_villages"] == 9
    assert after["already_served_people"] == 9120
    assert after["still_need_villages"] == 13
    assert after["still_need_people"] == 10317
    k3_before = next(row for row in before_compare if row["k"] == "3")
    assert int(k3_before["our_people"]) == 9017
    assert after["k3"]["our_people"] == 6784
    assert after["k6"]["our_people"] == 9839
    assert after["k_reaches_everyone_left"] == 7
    assert after["k6"]["biggest_village_people"] == 7865
    assert after["k6"]["even_spacing_people"] == 725
    assert after["k6"]["even_spacing_low"] == 0
    assert after["k6"]["even_spacing_high"] == 3983
    assert after["k6"]["sites_km"] == [44.0, 50.4, 54.6, 70.7, 90.4, 107.5]
    assert after["dp_pulp_all_match"] is True
