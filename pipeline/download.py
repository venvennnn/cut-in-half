"""Download OSM extracts and WorldPop, and record Overpass attempts.

Overpass (fetch_roads.py) is tried first. If tiles fail, the Geofabrik/OSM.fr
state extracts from download.openstreetmap.fr are used instead.
"""
from __future__ import annotations

import json
import ssl
import time
import urllib.request
from pathlib import Path

from pipeline.paths import (
    OSM_DIR,
    OSM_EXTRACTS,
    OSM_URLS,
    OUTPUTS,
    RAW,
    ROOT,
    WORLDPOP_DIR,
    WORLDPOP_TIF,
    WORLDPOP_URL,
)

UA = "CutInHalf/0.1 (road safety hackathon; one-off research run)"


def _ssl():
    try:
        import certifi

        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        return ssl.create_default_context()


def download_file(url: str, dest: Path, timeout: int = 600) -> dict:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 0:
        return {
            "url": url,
            "path": str(dest.relative_to(ROOT)),
            "bytes": dest.stat().st_size,
            "status": "already_present",
            "downloaded_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
    tmp = dest.with_suffix(dest.suffix + ".part")
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=timeout, context=_ssl()) as r, open(tmp, "wb") as out:
        while True:
            chunk = r.read(1024 * 1024)
            if not chunk:
                break
            out.write(chunk)
    tmp.replace(dest)
    return {
        "url": url,
        "path": str(dest.relative_to(ROOT)),
        "bytes": dest.stat().st_size,
        "status": "downloaded",
        "seconds": round(time.time() - t0, 1),
        "downloaded_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }


def try_overpass() -> dict:
    """Run fetch_roads.py once. Record the outcome; do not fail the pipeline."""
    import subprocess
    import sys

    log = OUTPUTS / "overpass_fetch.log"
    OUTPUTS.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    proc = subprocess.run(
        [sys.executable, str(ROOT / "fetch_roads.py")],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=120,
    )
    log.write_text(proc.stdout + "\n" + proc.stderr, encoding="utf-8")
    info_path = ROOT / "info.json"
    info = json.loads(info_path.read_text()) if info_path.exists() else {}
    tiles_ok = int(info.get("tiles_ok") or 0)
    expected = int(info.get("tiles_expected") or 0)
    return {
        "attempted_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "seconds": round(time.time() - t0, 1),
        "returncode": proc.returncode,
        "tiles_ok": tiles_ok,
        "tiles_expected": expected,
        "failed": info.get("failed", []),
        "ok": tiles_ok == expected and expected > 0,
        "log": str(log.relative_to(ROOT)),
    }


def main(skip_overpass: bool = False) -> None:
    OUTPUTS.mkdir(parents=True, exist_ok=True)
    OSM_DIR.mkdir(parents=True, exist_ok=True)
    WORLDPOP_DIR.mkdir(parents=True, exist_ok=True)
    record = {
        "started_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "overpass": None,
        "extracts": [],
        "worldpop": None,
        "source_used": None,
    }
    if not skip_overpass:
        try:
            record["overpass"] = try_overpass()
        except Exception as exc:
            record["overpass"] = {"ok": False, "error": str(exc)}
    overpass_ok = bool(record["overpass"] and record["overpass"].get("ok"))
    if overpass_ok:
        record["source_used"] = "overpass"
    else:
        record["source_used"] = "osm_state_extracts"
        for state, url in OSM_URLS.items():
            record["extracts"].append({"state": state, **download_file(url, OSM_EXTRACTS[state])})
    try:
        record["worldpop"] = download_file(WORLDPOP_URL, WORLDPOP_TIF, timeout=1800)
    except Exception as exc:
        record["worldpop"] = {"ok": False, "error": str(exc), "url": WORLDPOP_URL}
    record["finished_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    (OUTPUTS / "download_log.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
    print(json.dumps(record, indent=2))


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser()
    p.add_argument("--skip-overpass", action="store_true")
    args = p.parse_args()
    main(skip_overpass=args.skip_overpass)
