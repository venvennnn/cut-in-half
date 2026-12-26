"""Geometry helpers. Distances are metres in EPSG:32645."""
from __future__ import annotations

import math
from typing import Iterable

from pyproj import Transformer
from shapely.geometry import LineString, Point
from shapely.ops import substring

from pipeline.paths import CRS_UTM, CRS_WGS84

TO_UTM = Transformer.from_crs(CRS_WGS84, CRS_UTM, always_xy=True)
TO_WGS = Transformer.from_crs(CRS_UTM, CRS_WGS84, always_xy=True)


def project_xy(lon: float, lat: float) -> tuple[float, float]:
    return TO_UTM.transform(lon, lat)


def unproject_xy(x: float, y: float) -> tuple[float, float]:
    return TO_WGS.transform(x, y)


def project_point(lon: float, lat: float) -> Point:
    x, y = project_xy(lon, lat)
    return Point(x, y)


def line_from_lonlat(coords: Iterable[tuple[float, float]]) -> LineString:
    return LineString([project_xy(lon, lat) for lon, lat in coords])


def local_heading(line: LineString, dist: float, window: float = 15.0) -> tuple[float, float]:
    a = line.interpolate(max(0.0, dist - window))
    b = line.interpolate(min(line.length, dist + window))
    dx, dy = b.x - a.x, b.y - a.y
    n = math.hypot(dx, dy) or 1.0
    return dx / n, dy / n


def side_of_line(line: LineString, point: Point, window: float = 15.0) -> tuple[int, float, float]:
    """Return (side, chainage_m, distance_m). Side is +1 left, -1 right, 0 on the line."""
    dist_along = line.project(point)
    nearest = line.interpolate(dist_along)
    distance = point.distance(nearest)
    hx, hy = local_heading(line, dist_along, window)
    vx, vy = point.x - nearest.x, point.y - nearest.y
    cross = hx * vy - hy * vx
    if abs(cross) < 1e-6 or distance < 0.5:
        side = 0
    else:
        side = 1 if cross > 0 else -1
    return side, dist_along, distance


def count_crossings(line: LineString, a: Point, b: Point) -> int:
    """Number of times the straight segment a-b crosses the centre line."""
    seg = LineString([(a.x, a.y), (b.x, b.y)])
    hit = seg.intersection(line)
    if hit.is_empty:
        return 0
    if hit.geom_type == "Point":
        return 1
    if hit.geom_type == "MultiPoint":
        return len(hit.geoms)
    if hit.geom_type == "GeometryCollection":
        n = 0
        for g in hit.geoms:
            if g.geom_type == "Point":
                n += 1
            elif g.geom_type == "MultiPoint":
                n += len(g.geoms)
            elif g.geom_type in ("LineString", "MultiLineString"):
                n += 1
        return n
    if hit.geom_type in ("LineString", "MultiLineString"):
        return 1
    return 1


def is_across(line: LineString, home: Point, place: Point) -> bool:
    return count_crossings(line, home, place) % 2 == 1


def densify_line(line: LineString, step: float) -> list[tuple[float, float, float]]:
    """Return (chainage_m, x, y) samples including the end."""
    if line.length == 0:
        return [(0.0, line.coords[0][0], line.coords[0][1])]
    n = max(1, int(math.ceil(line.length / step)))
    out = []
    for i in range(n + 1):
        d = min(line.length, i * step)
        p = line.interpolate(d)
        out.append((d, p.x, p.y))
        if d >= line.length:
            break
    return out


def slice_line(line: LineString, start_m: float, end_m: float) -> LineString:
    start_m = max(0.0, start_m)
    end_m = min(line.length, end_m)
    if end_m <= start_m:
        p = line.interpolate(start_m)
        return LineString([(p.x, p.y), (p.x + 0.01, p.y)])
    return substring(line, start_m, end_m)
