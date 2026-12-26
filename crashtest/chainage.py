"""Parse NH-2 kilometre marks and place crashes on the centre line."""
from __future__ import annotations

import re

_PLUS = re.compile(r"^(\d+)\+(\d+)$")
_NUM = re.compile(r"^\d+(\.\d+)?$")


def parse_km(value) -> float | None:
    if value is None:
        return None
    s = str(value).strip()
    if not s:
        return None
    m = _PLUS.match(s)
    if m:
        whole = int(m.group(1))
        frac = m.group(2)
        if len(frac) <= 3:
            metres = int(frac.ljust(3, "0"))
            return whole + metres / 1000.0
        return None
    if not _NUM.match(s):
        return None
    v = float(s)
    if v > 10000:
        return v / 1000.0
    return v


def published_chainage_m(km: float, line_length_m: float, start_km: float = 398.24, published_km: float = 122.88) -> float:
    return (km - start_km) / published_km * line_length_m


def write_km_check() -> dict:
    """Compare published km marks with named places projected onto our NH-2 line."""
    import json

    import geopandas as gpd

    from pipeline.across import load_line
    from pipeline.paths import OUTPUTS, PROCESSED

    line = load_line("NH2")
    places = gpd.read_file(PROCESSED / "osm_places.gpkg")
    settlements = gpd.read_file(PROCESSED / "settlements.gpkg")

    def nearest_named(frame, name, max_dist=4000):
        hit = frame[frame["name"].fillna("").str.fullmatch(name, case=False)].copy()
        if hit.empty:
            hit = frame[frame["name"].fillna("").str.contains(name, case=False)].copy()
        if hit.empty:
            return None
        hit = hit[hit.distance(line) <= max_dist]
        if hit.empty:
            return None
        hit = hit.assign(dist=hit.distance(line)).sort_values("dist")
        row = hit.iloc[0]
        return {
            "name": row["name"],
            "dist_m": round(float(row["dist"]), 1),
            "chain_km": round(float(line.project(row.geometry)) / 1000, 3),
        }

    marks = []
    gob = nearest_named(places, "Gobindpur")
    marks.append(
        {
            "place": "Gobindpur",
            "published": "km 406+100 to 411+150, flyover at Gobindpur",
            "source": "https://datalakeg.nhai.gov.in/nhai/MISC/ProjectDetailsAdvance?key=U2FsdGVkX18pVL+9S06657mAcZ0BxbM2Wf8zQ6h8rpDPFUCt4i7LHzw4r2Cy4I9+",
            "observed": gob,
            "published_chain_km": [
                round(published_chainage_m(406.100, line.length) / 1000, 3),
                round(published_chainage_m(411.150, line.length) / 1000, 3),
            ],
            "inside_published_range": bool(
                gob
                and published_chainage_m(406.100, line.length) / 1000
                <= gob["chain_km"]
                <= published_chainage_m(411.150, line.length) / 1000
            ),
            "note": "The published mark is a 5.05 km range. The OSM town point is not a surveyed km stone.",
        }
    )
    nirsa = nearest_named(places, "Nirsa")
    marks.append(
        {
            "place": "Nirsa",
            "published": "km 426+230 to 430+500, flyover at Nirsa",
            "source": "https://datalakeg.nhai.gov.in/nhai/MISC/ProjectDetailsAdvance?key=U2FsdGVkX18INNVaKvRAkYDDrAjKqk+4BQwnkD3wYHMlGwS72+ZvnlXtI2Nqx+49",
            "observed": nirsa,
            "published_chain_km": [
                round(published_chainage_m(426.230, line.length) / 1000, 3),
                round(published_chainage_m(430.500, line.length) / 1000, 3),
            ],
            "inside_published_range": bool(
                nirsa
                and published_chainage_m(426.230, line.length) / 1000
                <= nirsa["chain_km"]
                <= published_chainage_m(430.500, line.length) / 1000
            ),
            "note": "The published mark is a 4.27 km range. The OSM town point is not a surveyed km stone.",
        }
    )
    for name, km, source in (
        (
            "Beliyad",
            438.500,
            "https://indiacode.ecourtsindia.com/rules/4102b467/",
        ),
        (
            "Banskopa",
            507.000,
            "https://indiacode.ecourtsindia.com/rules/4102b467/",
        ),
    ):
        obs = nearest_named(settlements, name)
        expected = published_chainage_m(km, line.length) / 1000
        marks.append(
            {
                "place": name,
                "published": f"km {km:.3f}, toll plaza near {name}",
                "source": source,
                "observed": obs,
                "published_chain_km": round(expected, 3),
                "error_km": None if obs is None else round(obs["chain_km"] - expected, 3),
                "note": "The settlement point is not the toll plaza itself.",
            }
        )

    panagarh = nearest_named(settlements, "Panagarh", max_dist=5000)
    report = {
        "line_km": round(line.length / 1000, 3),
        "published_km": 122.88,
        "length_minus_published_km": round(line.length / 1000 - 122.88, 3),
        "placement": "crash km marks are scaled from 398.24-521.12 onto our line",
        "marks": marks,
        "panagarh_settlement": panagarh,
        "panagarh_bypass": {
            "published": "bypass length 8.12 km, taking off at km 513.00 and merging at km 520.230",
            "source": "https://indiacode.ecourtsindia.com/rules/4102b467/",
            "osm_way_names_last_11_km": "blank on the NH19 ways used here",
            "decision": "The map does not say whether our line follows the bypass or the town road. The line ends at the Panagarh clip point. No chainage was invented for the bypass.",
        },
        "surveyed_km_stones": "not found",
    }
    OUTPUTS.mkdir(parents=True, exist_ok=True)
    (OUTPUTS / "nh2_km_check.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    import json

    print(json.dumps(write_km_check(), indent=2))
