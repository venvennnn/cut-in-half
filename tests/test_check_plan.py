import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_safe_check_at_chandeswar_drops_that_site_from_the_plan():
    script = """
import { readFileSync } from "node:fs";
import { loadScene, sceneApi } from "./web/src/scene.js";
import { safeSkip, villagesForSite, freedVillages } from "./web/src/checks.ts";

const data = JSON.parse(readFileSync("./outputs/site.json", "utf8"));
loadScene(data);
const api = sceneApi();
const sel = api.CUT.findIndex((c) => c[0] === "Chandeswar");
const site = villagesForSite(api.CUT, sel);
const skip = safeSkip(api.CUT, { Chandeswar: { village: "Chandeswar", answer: "safe", kind: "Underpass", saved_at: "now" } });
const before = api.plan(10, []);
const after = api.plan(10, skip);
const beforePeople = api.sum(before.flatMap((s) => s.m));
const afterPeople = api.sum(after.flatMap((s) => s.m));
const freed = freedVillages(api.plan, site, 10);
process.stdout.write(JSON.stringify({
  sel,
  siteNames: site.map((i) => api.CUT[i][0]),
  skipNames: skip.map((i) => api.CUT[i][0]),
  beforePeople,
  afterPeople,
  afterHasChandeswar: after.flatMap((s) => s.m).some((i) => api.CUT[i][0] === "Chandeswar"),
  freedNames: freed.map((i) => api.CUT[i][0]),
  freedPeople: api.sum(freed),
}));
"""
    out = subprocess.check_output(
        ["node", "--experimental-strip-types", "--input-type=module", "-e", script],
        cwd=ROOT,
        text=True,
    )
    result = json.loads(out)
    assert result["siteNames"] == ["Chandeswar", "Sanakusumi", "Nachhipur"]
    assert set(result["skipNames"]) == {"Chandeswar", "Sanakusumi", "Nachhipur"}
    assert result["afterHasChandeswar"] is False
    assert result["afterPeople"] != result["beforePeople"] or result["freedNames"]
