from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FORBIDDEN = ["27474", "27,474", "107.7", "Thirty-one", "31 villages"]


def test_website_does_not_hardcode_headline_figures():
    text = ""
    for path in (ROOT / "web" / "src").rglob("*"):
        if path.suffix in {".tsx", ".ts", ".js", ".css", ".html"}:
            text += path.read_text(encoding="utf-8")
    for item in FORBIDDEN:
        assert item not in text, item


def test_crash_loader_matches_checked_counts():
    import sys

    sys.path.insert(0, str(ROOT))
    from crashtest.test import load_crashes

    rows = load_crashes()
    assert len(rows) == 1848
    assert int(rows.pedestrian.sum()) == 250
    assert int(rows.two_wheeler.sum()) == 592
