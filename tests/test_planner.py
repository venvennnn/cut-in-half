from pipeline.planner import coverage, plan_dp, plan_pulp


def test_tiny_hand_case():
    villages = [
        {"population": 10, "lo": 0, "hi": 100},
        {"population": 20, "lo": 50, "hi": 150},
        {"population": 5, "lo": 300, "hi": 400},
    ]
    people, sites = plan_dp(villages, 1)
    assert people == 30
    assert coverage(villages, sites)[0] == 30
    people2, sites2 = plan_dp(villages, 2)
    assert people2 == 35


def test_adding_crossing_never_hurts():
    villages = [
        {"population": 10, "lo": 0, "hi": 80},
        {"population": 7, "lo": 40, "hi": 120},
        {"population": 3, "lo": 200, "hi": 260},
    ]
    prev = 0
    for k in range(0, 4):
        people, _ = plan_dp(villages, k)
        assert people >= prev
        prev = people


def test_dp_and_pulp_agree():
    villages = [
        {"population": 10, "lo": 0, "hi": 100},
        {"population": 20, "lo": 50, "hi": 150},
        {"population": 5, "lo": 300, "hi": 400},
        {"population": 8, "lo": 90, "hi": 180},
    ]
    candidates = list(range(0, 401, 10))
    for k in range(0, 5):
        dp_people, _ = plan_dp(villages, k)
        pu_people, _, status = plan_pulp(villages, candidates, k)
        assert status == "Optimal"
        assert dp_people == pu_people
