import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_gap_is_exported_as_no_crossing():
    script = """
import { reviewCsv } from "./web/src/reviewCsv.ts";
const csv = reviewCsv([
  { village: "Chandeswar", answer: "gap" },
  { village: "Other", answer: "safe" },
  { village: "Third", answer: "no" },
]);
process.stdout.write(csv);
"""
    out = subprocess.check_output(
        ["node", "--experimental-strip-types", "--input-type=module", "-e", script],
        cwd=ROOT,
        text=True,
    )
    lines = out.strip().splitlines()
    assert lines[0] == "name,crossing_seen,notes"
    assert lines[1] == "Chandeswar,no,gap in the median"
    assert "Chandeswar,yes" not in out
    assert lines[2] == "Other,yes,safe"
    assert lines[3] == "Third,no,no"
