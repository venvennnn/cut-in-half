import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_readme_headline_numbers_are_in_outputs():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    detail = (ROOT / "docs" / "detailed_results.md").read_text(encoding="utf-8")
    across = (ROOT / "outputs" / "across_summary.json").read_text(encoding="utf-8")
    planner = (ROOT / "outputs" / "planner_summary.json").read_text(encoding="utf-8")
    crash = (ROOT / "outputs" / "crash_test.json").read_text(encoding="utf-8")
    for token in ["107.6", "19,437", "98,835"]:
        assert token in readme
    for token in ["107.6", "137,184", "19,437", "98,835", "554,027"]:
        assert token in detail
    assert "107.565" not in readme + detail
    assert "19437" in across
    assert "9839" in planner
    assert "0.5428998233599241" in crash or "not supported" in crash
    assert "9,839" in readme
    assert "10,317" in readme
    assert "119.2" in readme
    assert "725" in readme
    assert "not been checked for underpasses" in readme
    assert "84%" in readme
    assert "44%" in readme
    assert "racing-aspen-io6dago.tmp.now" in readme or "Live site:" in readme


def test_readme_links_point_to_real_files():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    links = re.findall(r"\]\(([^)#][^)]*)\)", readme)
    local = [link for link in links if not link.startswith("http")]
    assert local
    for link in local:
        assert (ROOT / link).exists(), link
