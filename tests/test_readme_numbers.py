from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_readme_headline_numbers_are_in_outputs():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    across = (ROOT / "outputs" / "across_summary.json").read_text(encoding="utf-8")
    planner = (ROOT / "outputs" / "planner_summary.json").read_text(encoding="utf-8")
    crash = (ROOT / "outputs" / "crash_test.json").read_text(encoding="utf-8")
    for token in ["107.6", "137,184", "19,437", "98,835", "554,027"]:
        assert token in readme
    assert "107.565" not in readme
    assert "19437" in across
    assert "18959" in planner
    assert "0.5428998233599241" in crash or "not supported" in crash
    assert "18,959" in readme
    assert "119.2" in readme
    assert "2,287" in readme
    assert "84%" in readme
    assert "44%" in readme
    assert "racing-aspen-io6dago.tmp.now" in readme or "Live site:" in readme
