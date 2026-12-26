"""Rebuild the crossing plan in a few seconds, with no downloads and no packages.

    python3 -m pipeline.quick_plan          # plans for 1 to 7 crossings
    python3 -m pipeline.quick_plan --k 3    # one plan, with its villages

It reads two small files that are already in the repository, drops the villages
that an underpass already serves, and tries every possible set of sites. That is
slower than the planner's dynamic programme, but it is a separate check of it.
"""
from __future__ import annotations

import argparse
import csv
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STRETCHES = ROOT / "outputs" / "planner_village_stretches.csv"
UNDERPASSES = ROOT / "review" / "underpasses_seen.csv"
ROUND_KM = 0.06  # stretches are stored to 0.1 km


def load(stretches: Path = STRETCHES, underpasses: Path = UNDERPASSES) -> tuple[list[dict], list[dict]]:
    """Return (villages already served by an underpass, villages still cut off)."""
    with underpasses.open(encoding="utf-8") as f:
        seen = [float(r["km_along_stretch"]) for r in csv.DictReader(f)]
    served, left = [], []
    with stretches.open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            v = {
                "name": r["village"],
                "people": int(r["population"]),
                "lo": float(r["stretch_lo_km"]),
                "hi": float(r["stretch_hi_km"]),
            }
            has_one = any(v["lo"] - ROUND_KM <= km <= v["hi"] + ROUND_KM for km in seen)
            (served if has_one else left).append(v)
    return served, left


def helped(villages: list[dict], sites: tuple[float, ...]) -> list[dict]:
    return [v for v in villages if any(v["lo"] <= km <= v["hi"] for km in sites)]


def best_plan(villages: list[dict], k: int) -> tuple[int, tuple[float, ...]]:
    """Try every set of k sites. A best site can always sit at the end of some village's stretch."""
    spots = sorted({v["hi"] for v in villages})
    plans = combinations(spots, min(k, len(spots)))
    return max(((sum(v["people"] for v in helped(villages, p)), p) for p in plans), key=lambda x: x[0])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--k", type=int, help="number of new crossings")
    args = parser.parse_args()
    if args.k is not None and args.k < 1:
        parser.error("--k must be 1 or more")
    served, left = load()
    total = sum(v["people"] for v in left)
    print(f"{len(served) + len(left)} villages have their nearest high school across the highway.")
    print(f"{len(served)} already have an underpass. {len(left)} are still cut off ({total:,} people).\n")
    if args.k is None:
        print("Crossings  People helped  Sites (km along the stretch)")
        for k in range(1, 8):
            people, sites = best_plan(left, k)
            print(f"{k:>9}  {people:>13,}  {', '.join(f'{s:.1f}' for s in sites)}")
        return
    people, sites = best_plan(left, args.k)
    print(f"Best {len(sites)} site(s): {people:,} of {total:,} people get a short way to high school.")
    for s in sites:
        print(f"  km {s:.1f}: " + ", ".join(f"{v['name']} ({v['people']:,})" for v in helped(left, (s,))))


if __name__ == "__main__":
    main()
