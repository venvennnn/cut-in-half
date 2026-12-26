import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_safe_check_at_jankia_drops_that_site_from_the_plan():
    script = """
import { readFileSync } from "node:fs";
import { loadScene, sceneApi } from "./web/src/scene.js";
import { safeSkip, villagesForSite, freedVillages } from "./web/src/checks.ts";

const data = JSON.parse(readFileSync("./outputs/site.json", "utf8"));
loadScene(data);
const api = sceneApi();
const served = data.cut.map((row, i) => row.already_served ? i : -1).filter((i) => i >= 0);
const sel = api.CUT.findIndex((c) => c[0] === "Jankia");
const site = villagesForSite(api.CUT, sel);
const skip = [...new Set([...served, ...safeSkip(api.CUT, { Jankia: { village: "Jankia", answer: "safe", kind: "Underpass", saved_at: "now" } })])];
const before = api.plan(6, served);
const after = api.plan(6, skip);
const beforePeople = api.sum(before.flatMap((s) => s.m));
const afterPeople = api.sum(after.flatMap((s) => s.m));
const freed = freedVillages((k, extra) => api.plan(k, [...served, ...extra]), site, 6);
process.stdout.write(JSON.stringify({
  served: served.length,
  siteNames: site.map((i) => api.CUT[i][0]),
  beforePeople,
  afterPeople,
  afterHasJankia: after.flatMap((s) => s.m).some((i) => api.CUT[i][0] === "Jankia"),
  freedNames: freed.map((i) => api.CUT[i][0]),
}));
"""
    out = subprocess.check_output(
        ["node", "--experimental-strip-types", "--input-type=module", "-e", script],
        cwd=ROOT,
        text=True,
    )
    result = json.loads(out)
    assert result["served"] == 9
    assert result["siteNames"] == ["Jankia"]
    assert result["beforePeople"] == 9839
    assert result["afterHasJankia"] is False
    assert result["afterPeople"] != result["beforePeople"] or result["freedNames"]
