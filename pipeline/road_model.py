"""Build one centre line per highway from divided carriageways."""
from __future__ import annotations

import json
import math

import geopandas as gpd
import numpy as np
from shapely.geometry import LineString, Point

from pipeline.geo import densify_line, unproject_xy
from pipeline.osm_extract import load_nh_ways
from pipeline.paths import CRS_UTM, CRS_WGS84, OUTPUTS, PROCESSED, REFERENCE

HIGHWAYS = {
    "NH16": {
        "refs": {"NH16", "NH-16", "16"},
        "states": ["Odisha"],
        "label": "NH-16",
        "start": "south",
    },
    "NH16_WB": {
        "refs": {"NH16", "NH-16", "16"},
        "states": ["West_Bengal"],
        "label": "NH-16 West Bengal",
        "start": "south",
    },
    "NH2": {
        "refs": {"NH2", "NH-2", "2", "NH19", "NH-19", "19"},
        "states": ["Jharkhand", "West_Bengal"],
        "label": "NH-2/NH-19",
        "start": "near_barwadda",
        # Clip to the crash-file stretch. OSM place nodes:
        # Barwadda suburb 86.42897, 23.83717; Panagarh 87.45827, 23.44315.
        "bbox_lonlat": (86.30, 23.35, 87.60, 23.95),
        "clip_ends_lonlat": ((86.42897, 23.83717), (87.45827, 23.44315)),
    },
}


def _carriageway_points(ways: gpd.GeoDataFrame, step: float = 15.0) -> np.ndarray:
    pts = []
    for geom, oneway, highway in zip(ways.geometry, ways["oneway"], ways["highway"]):
        if highway in {"motorway_link", "trunk_link"}:
            continue
        if geom is None or geom.is_empty or geom.length < 5:
            continue
        n = max(2, int(geom.length / step) + 1)
        for i in range(n):
            p = geom.interpolate(i / (n - 1), normalized=True)
            pts.append((p.x, p.y, 1.0 if oneway == "yes" else 0.0))
    if not pts:
        return np.zeros((0, 3))
    return np.array(pts)


def _start_index(xy: np.ndarray, start: str) -> int:
    if start == "near_barwadda":
        from pipeline.geo import project_xy

        bx, by = project_xy(86.42897, 23.83717)
        return int(np.argmin((xy[:, 0] - bx) ** 2 + (xy[:, 1] - by) ** 2))
    if start == "west":
        return int(np.argmin(xy[:, 0]))
    return int(np.argmin(xy[:, 1]))


def _best_heading(xy: np.ndarray, origin: np.ndarray) -> float:
    best = None
    for ang in np.linspace(0, 2 * math.pi, 36, endpoint=False):
        d = np.array([math.cos(ang), math.sin(ang)])
        v = xy - origin
        proj = v @ d
        lat = np.abs(v[:, 0] * d[1] - v[:, 1] * d[0])
        score = int(((proj > 20) & (proj < 400) & (lat < 80)).sum())
        if best is None or score > best[0]:
            best = (score, ang)
    return best[1]


def _walk(xy: np.ndarray, origin: np.ndarray, heading: float, step: float) -> list:
    center = origin.copy()
    path = [center.copy()]
    for _ in range(40000):
        d = np.array([math.cos(heading), math.sin(heading)])
        nrm = np.array([-d[1], d[0]])
        v = xy - center
        proj = v @ d
        lat = v @ nrm
        mask = (proj > 5) & (proj < 90) & (np.abs(lat) < 70)
        if mask.sum() < 4:
            mask = (proj > 5) & (proj < 180) & (np.abs(lat) < 90)
        if mask.sum() < 3:
            mask = (proj > 5) & (proj < 400) & (np.abs(lat) < 120)
        if mask.sum() < 3:
            ahead = proj > 10
            if ahead.any():
                j = int(np.argmin(np.where(ahead, np.hypot(v[:, 0], v[:, 1]), 1e18)))
                if np.hypot(*(xy[j] - center)) < 800:
                    center = xy[j].copy()
                    path.append(center.copy())
                    continue
            break
        new = xy[mask].mean(axis=0)
        vec = new - center
        dist = float(np.linalg.norm(vec))
        if dist < 1:
            break
        heading = math.atan2(vec[1], vec[0])
        center = center + (vec / dist) * min(step, dist)
        center = 0.35 * center + 0.65 * new
        path.append(center.copy())
    return path


def follow_corridor(points: np.ndarray, step: float = 25.0, start: str = "south") -> LineString:
    if len(points) < 4:
        raise RuntimeError("Not enough carriageway points to build a centre line")
    xy = points[:, :2]
    origin = xy[_start_index(xy, start)].copy()
    heading = _best_heading(xy, origin)
    path = _walk(xy, origin, heading, step)
    if start == "near_barwadda":
        back = _walk(xy, origin, heading + math.pi, step)
        path = list(reversed(back))[:-1] + path
    if len(path) < 2:
        raise RuntimeError("Centre line follower stopped immediately")
    return LineString(path)


def mark_divided(line: LineString, points: np.ndarray, step: float = 50.0) -> list[dict]:
    xy = points[:, :2]
    oneway = points[:, 2]
    rows = []
    samples = densify_line(line, step)
    for i, (chain, x, y) in enumerate(samples):
        if i + 1 < len(samples):
            hx = samples[min(i + 1, len(samples) - 1)][1] - x
            hy = samples[min(i + 1, len(samples) - 1)][2] - y
        else:
            hx = x - samples[i - 1][1]
            hy = y - samples[i - 1][2]
        n = math.hypot(hx, hy) or 1.0
        hx, hy = hx / n, hy / n
        dx = xy[:, 0] - x
        dy = xy[:, 1] - y
        dist = np.hypot(dx, dy)
        near = dist < 55
        if not near.any():
            rows.append({"chainage_m": chain, "divided": False, "left": 0, "right": 0, "oneway_share": 0.0})
            continue
        cross = hx * dy[near] - hy * dx[near]
        left = int((cross > 4).sum())
        right = int((cross < -4).sum())
        share = float(oneway[near].mean())
        divided = left >= 1 and right >= 1 and share >= 0.5
        rows.append(
            {
                "chainage_m": chain,
                "divided": bool(divided),
                "left": left,
                "right": right,
                "oneway_share": round(share, 3),
            }
        )
    return rows


def excluded_ranges(marks: list[dict]) -> list[dict]:
    ranges = []
    start = None
    for m in marks:
        if not m["divided"]:
            if start is None:
                start = m["chainage_m"]
            end = m["chainage_m"]
        elif start is not None:
            ranges.append({"start_m": start, "end_m": end, "length_m": end - start})
            start = None
    if start is not None:
        ranges.append({"start_m": start, "end_m": marks[-1]["chainage_m"], "length_m": marks[-1]["chainage_m"] - start})
    return ranges


def line_to_wgs_geojson(line: LineString, props: dict) -> dict:
    coords = [list(unproject_xy(x, y)) for x, y in line.coords]
    return {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": props,
                "geometry": {"type": "LineString", "coordinates": coords},
            }
        ],
    }


def foresight_line() -> LineString:
    import json as _json
    from pipeline.geo import line_from_lonlat

    data = _json.loads((REFERENCE / "nh16_line_from_foresight.geojson").read_text())
    feats = sorted(
        data["features"],
        key=lambda f: f["properties"].get("dist_start_m", 0),
    )
    coords = []
    for f in feats:
        for x, y, *_ in f["geometry"]["coordinates"]:
            if not coords or math.dist(coords[-1], (x, y)) > 1e-9:
                coords.append((x, y))
    return line_from_lonlat(coords)


def _clip_points_bbox(points: np.ndarray, bbox_lonlat) -> np.ndarray:
    from pipeline.geo import project_xy

    west, south, east, north = bbox_lonlat
    x0, y0 = project_xy(west, south)
    x1, y1 = project_xy(east, north)
    xmin, xmax = min(x0, x1), max(x0, x1)
    ymin, ymax = min(y0, y1), max(y0, y1)
    mask = (points[:, 0] >= xmin) & (points[:, 0] <= xmax) & (points[:, 1] >= ymin) & (points[:, 1] <= ymax)
    return points[mask]


def _clip_line_to_ends(line: LineString, ends_lonlat) -> LineString:
    from pipeline.geo import project_point, slice_line

    a = project_point(*ends_lonlat[0])
    b = project_point(*ends_lonlat[1])
    da, db = line.project(a), line.project(b)
    return slice_line(line, min(da, db), max(da, db))


def build_one(key: str) -> dict:
    spec = HIGHWAYS[key]
    ways = load_nh_ways(spec["states"], spec["refs"])
    ways = ways[~ways["highway"].isin(["motorway_link", "trunk_link"])].copy()
    pts = _carriageway_points(ways)
    if spec.get("bbox_lonlat"):
        pts = _clip_points_bbox(pts, spec["bbox_lonlat"])
    line = follow_corridor(pts, start=spec.get("start", "south"))
    if spec.get("clip_ends_lonlat"):
        line = _clip_line_to_ends(line, spec["clip_ends_lonlat"])
    marks = mark_divided(line, pts)
    excluded = excluded_ranges(marks)
    divided_m = sum(
        (marks[i + 1]["chainage_m"] - marks[i]["chainage_m"])
        for i in range(len(marks) - 1)
        if marks[i]["divided"]
    )
    props = {
        "highway": spec["label"],
        "length_m": round(line.length, 2),
        "length_km": round(line.length / 1000, 3),
        "divided_km": round(divided_m / 1000, 3),
        "n_ways": int(len(ways)),
        "n_points": int(len(line.coords)),
    }
    out_dir = PROCESSED / "roads"
    out_dir.mkdir(parents=True, exist_ok=True)
    gpd.GeoDataFrame([props], geometry=[line], crs=CRS_UTM).to_file(out_dir / f"{key}_utm.gpkg", driver="GPKG")
    (OUTPUTS / f"{key}_centreline.geojson").write_text(
        json.dumps(line_to_wgs_geojson(line, props)), encoding="utf-8"
    )
    pd_marks = __import__("pandas").DataFrame(marks)
    pd_marks.to_csv(OUTPUTS / f"{key}_divided_marks.csv", index=False)
    __import__("pandas").DataFrame(excluded).to_csv(OUTPUTS / f"{key}_excluded_km.csv", index=False)
    ways.to_file(out_dir / f"{key}_ways.gpkg", driver="GPKG")
    return {"key": key, "line": line, "marks": marks, "excluded": excluded, "props": props, "ways": ways}


def compare_foresight(nh16_line: LineString) -> dict:
    fs = foresight_line()
    start = Point(fs.coords[0])
    end = Point(fs.coords[-1])
    start_d = start.distance(nh16_line)
    end_d = end.distance(nh16_line)
    a = nh16_line.project(start)
    b = nh16_line.project(end)
    return {
        "foresight_km": round(fs.length / 1000, 3),
        "osm_project_start_km": round(a / 1000, 3),
        "osm_project_end_km": round(b / 1000, 3),
        "osm_span_km": round(abs(b - a) / 1000, 3),
        "start_offset_m": round(start_d, 2),
        "end_offset_m": round(end_d, 2),
        "span_minus_foresight_km": round(abs(b - a) / 1000 - fs.length / 1000, 3),
    }


def main() -> None:
    PROCESSED.mkdir(parents=True, exist_ok=True)
    OUTPUTS.mkdir(parents=True, exist_ok=True)
    summary = {}
    nh16 = build_one("NH16")
    summary["NH16"] = nh16["props"]
    summary["NH16"]["excluded_km"] = round(sum(r["length_m"] for r in nh16["excluded"]) / 1000, 3)
    summary["NH16"]["foresight_compare"] = compare_foresight(nh16["line"])
    nh2 = build_one("NH2")
    summary["NH2"] = nh2["props"]
    summary["NH2"]["excluded_km"] = round(sum(r["length_m"] for r in nh2["excluded"]) / 1000, 3)
    summary["NH2"]["expected_km"] = 122.88
    summary["NH2"]["length_minus_expected_km"] = round(nh2["line"].length / 1000 - 122.88, 3)
    (OUTPUTS / "road_model_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
