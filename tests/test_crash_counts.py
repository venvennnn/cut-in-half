import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_nh2_crash_counts_match_checked_table():
    out = subprocess.check_output([sys.executable, str(ROOT / "checks" / "nh2_crash_counts.py")], text=True)
    assert "NH-2 rows after exact duplicates removed 1848" in out
    assert "pedestrian 250 deaths 38" in out
    assert "two-wheeler 592 deaths 73" in out
    assert "wrong-side (7e) 6" in out
