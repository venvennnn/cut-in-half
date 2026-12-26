"""The planner must reproduce the checked first-count table on that data.

This test uses the published first-count stretches from the design file only as
a fixture. Those numbers are the already-checked section 3 table, not a new result.
"""
from pipeline.planner import plan_dp

# lo, hi, people from the checked first count, without the 3 unclear villages.
VILLAGES = [
    {"lo": 43.1, "hi": 44.1, "population": 839},
    {"lo": 43.7, "hi": 44.8, "population": 1103},
    {"lo": 49.7, "hi": 50.5, "population": 250},
    {"lo": 49.8, "hi": 52.4, "population": 264},
    {"lo": 53.2, "hi": 54.6, "population": 1685},
    {"lo": 54.2, "hi": 55.8, "population": 594},
    {"lo": 54.4, "hi": 56.3, "population": 429},
    {"lo": 57.6, "hi": 59.7, "population": 1058},
    {"lo": 57.7, "hi": 59.4, "population": 297},
    {"lo": 58.1, "hi": 59.5, "population": 401},
    {"lo": 59.1, "hi": 60.0, "population": 513},
    {"lo": 59.0, "hi": 60.3, "population": 85},
    {"lo": 60.3, "hi": 61.9, "population": 1376},
    {"lo": 61.6, "hi": 62.8, "population": 952},
    {"lo": 62.0, "hi": 63.5, "population": 895},
    {"lo": 69.5, "hi": 70.7, "population": 259},
    {"lo": 69.8, "hi": 70.8, "population": 1875},
    {"lo": 72.4, "hi": 74.4, "population": 1054},
    {"lo": 74.0, "hi": 75.3, "population": 189},
    {"lo": 83.9, "hi": 84.9, "population": 3278},
    {"lo": 84.4, "hi": 85.6, "population": 846},
    {"lo": 84.5, "hi": 87.2, "population": 51},
    {"lo": 88.2, "hi": 90.4, "population": 437},
    {"lo": 90.2, "hi": 91.7, "population": 838},
    {"lo": 93.5, "hi": 95.5, "population": 416},
    {"lo": 95.1, "hi": 96.1, "population": 1439},
    {"lo": 104.7, "hi": 106.4, "population": 478},
    {"lo": 107.2, "hi": 107.6, "population": 1266},
]


def test_first_count_planner_table_without_unclear_villages():
    expected = {1: 4175, 3: 9237, 5: 13699, 10: 21280, 13: 23167, 16: 23167}
    for k, people in expected.items():
        got, _sites = plan_dp(VILLAGES, k)
        assert got == people, (k, got, people)
