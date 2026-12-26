"""Crossing demand along a highway. Relative, not a count of people or trips."""
from __future__ import annotations

import json
import math

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import rasterio
import shapely
from rasterio.mask import mask
from rasterio.transform import xy as transform_xy
from scipy.ndimage import gaussian_filter1d
from shapely.geometry import LineString, Point, mapping
from shapely.strtree import STRtree

from pipeline.across import load_line
from pipeline.geo import TO_UTM, TO_WGS, side_of_line, slice_line
from pipeline.paths import CRS_UTM, OUTPUTS, PROCESSED, WORLDPOP_TIF
from pipeline.road_model import foresight_line

KINDS = ["high school", "college", "health", "market", "bus stop"]
L_KM = (0.3, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 5.0)
HOME_M = 5000.0
PLACE_M = 5000.0
GROUP_M = 250.0
STEP_M = 100.0
SMOOTH_M = 250.0
PLACE_SEARCH_M = 10000.0
_ROAD_INDEX: dict[tuple, tuple[list[LineString], STRtree]] = {}


def _to_wgs(coords):
    x, y = TO_WGS.transform(coords[:, 0], coords[:, 1])
    return np.column_stack([x, y])


def l_label(l_km: float) -> str:
    text = f"{l_km:g}"
    return text.replace(".", "p")


def worldpop_homes(line: LineString) -> pd.DataFrame:
    """WorldPop cells within 5 km, grouped to 250 m. Settlements are not added."""
    if not WORLDPOP_TIF.exists():
        raise FileNotFoundError("WorldPop raster is missing")
    buf = shapely.transform(line.buffer(HOME_M + 500.0), _to_wgs)
    with rasterio.open(WORLDPOP_TIF) as src:
        out, transform = mask(src, [mapping(buf)], crop=True, filled=False)
        band = out[0]
        data = np.array(np.ma.filled(band, 0.0), dtype=float)
        if np.ma.isMaskedArray(band):
            data[np.ma.getmaskarray(band)] = 0.0
    data[~np.isfinite(data)] = 0.0
    data[data < 0] = 0.0
    rows, cols = np.where(data > 0)
    print(f"  worldpop cells {len(rows)}", flush=True)
    if len(rows) == 0:
        return pd.DataFrame(columns=["x", "y", "population"])
    lons, lats = transform_xy(transform, rows, cols, offset="center")
    xs, ys = TO_UTM.transform(np.asarray(lons, dtype=float), np.asarray(lats, dtype=float))
    xs = np.asarray(xs, dtype=float)
    ys = np.asarray(ys, dtype=float)
    pops = data[rows, cols]
    pts = shapely.points(xs, ys)
    # dwithin is much faster than distance() against a long centre line.
    keep = shapely.dwithin(pts, line, HOME_M)
    xs, ys, pops = xs[keep], ys[keep], pops[keep]
    gx = np.floor(xs / GROUP_M).astype(int)
    gy = np.floor(ys / GROUP_M).astype(int)
    frame = pd.DataFrame({"gx": gx, "gy": gy, "wx": xs * pops, "wy": ys * pops, "population": pops})
    grouped = frame.groupby(["gx", "gy"], as_index=False)[["wx", "wy", "population"]].sum()
    grouped["x"] = grouped["wx"] / grouped["population"]
    grouped["y"] = grouped["wy"] / grouped["population"]
    return grouped[["x", "y", "population"]]


def nearby_places(line: LineString, facilities: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    places = facilities[facilities["kind"].isin(KINDS)].copy()
    places = places[places.geometry.notna() & places.geometry.is_valid & ~places.geometry.is_empty]
    places = places[places.distance(line) <= PLACE_SEARCH_M].copy()
    return places.reset_index(drop=True)


def road_index(line: LineString) -> tuple[list[LineString], STRtree]:
    key = (round(line.length, 3), len(line.coords), tuple(line.coords[0]), tuple(line.coords[-1]))
    cached = _ROAD_INDEX.get(key)
    if cached is not None:
        return cached
    coords = list(line.coords)
    segs = [LineString([coords[i], coords[i + 1]]) for i in range(len(coords) - 1)]
    tree = STRtree(segs)
    _ROAD_INDEX[key] = (segs, tree)
    return segs, tree


def intersection_points(line: LineString, home: Point, place: Point) -> list[Point]:
    segs, tree = road_index(line)
    trip = LineString([(home.x, home.y), (place.x, place.y)])
    found: dict[tuple[float, float], Point] = {}
    for i in tree.query(trip):
        hit = trip.intersection(segs[int(i)])
        if hit.is_empty:
            continue
        pieces = []
        if hit.geom_type == "Point":
            pieces = [hit]
        elif hit.geom_type == "MultiPoint":
            pieces = list(hit.geoms)
        elif hit.geom_type in ("LineString", "MultiLineString"):
            parts = list(hit.geoms) if hit.geom_type == "MultiLineString" else [hit]
            pieces = [part.interpolate(0.5, normalized=True) for part in parts]
        elif hit.geom_type == "GeometryCollection":
            for geom in hit.geoms:
                if geom.geom_type == "Point":
                    pieces.append(geom)
        for pt in pieces:
            found[(round(pt.x, 3), round(pt.y, 3))] = pt
    return list(found.values())


def shares_for_places(distances_m: np.ndarray, l_m: float) -> np.ndarray:
    if len(distances_m) == 0:
        return np.array([], dtype=float)
    weights = np.exp(-distances_m / l_m)
    total = weights.sum()
    if total <= 0:
        return np.zeros_like(weights)
    return weights / total


def _bin_index(chainage_m: float, n_bins: int) -> int:
    i = int(chainage_m // STEP_M)
    if i < 0:
        return 0
    if i >= n_bins:
        return n_bins - 1
    return i


def empty_bins(line: LineString) -> tuple[int, np.ndarray]:
    n_bins = max(1, int(math.ceil(line.length / STEP_M)))
    mids = np.minimum(line.length, (np.arange(n_bins) + 0.5) * STEP_M)
    mids[-1] = min(line.length, (n_bins - 0.5) * STEP_M)
    return n_bins, mids


def accumulate_home(
    line: LineString,
    home: Point,
    population: float,
    places_by_kind: dict[str, gpd.GeoDataFrame],
    trees: dict[str, STRtree],
    n_bins: int,
    crossing: dict[float, np.ndarray],
    same_side: dict[float, np.ndarray],
    by_type: dict[tuple[str, float], np.ndarray] | None = None,
    share_errors: list[float] | None = None,
) -> None:
    _, home_chain, _ = side_of_line(line, home)
    home_bin = _bin_index(home_chain, n_bins)
    for kind in KINDS:
        places = places_by_kind[kind]
        if places.empty:
            continue
        idx = trees[kind].query(home.buffer(PLACE_M))
        chosen = []
        dists = []
        for i in idx:
            place = places.geometry.iloc[int(i)]
            d = home.distance(place)
            if d <= PLACE_M:
                chosen.append(place)
                dists.append(d)
        if not chosen:
            continue
        dists_arr = np.asarray(dists, dtype=float)
        pair_info = []
        for place in chosen:
            hits = intersection_points(line, home, place)
            across = len(hits) % 2 == 1
            chains = [line.project(pt) for pt in hits] if across else []
            pair_info.append((across, chains))
        for l_km in L_KM:
            shares = shares_for_places(dists_arr, l_km * 1000.0)
            if share_errors is not None and l_km == 1.0:
                share_errors.append(abs(float(shares.sum()) - 1.0))
            for share, (across, chains) in zip(shares, pair_info):
                amount = population * float(share)
                if across and chains:
                    piece = amount / len(chains)
                    for chain in chains:
                        crossing[l_km][_bin_index(chain, n_bins)] += piece
                        if by_type is not None:
                            by_type[(kind, l_km)][_bin_index(chain, n_bins)] += piece
                else:
                    same_side[l_km][home_bin] += amount


def smooth(values: np.ndarray) -> np.ndarray:
    sigma = SMOOTH_M / STEP_M
    return gaussian_filter1d(values, sigma=sigma, mode="nearest")


def demand_table(
    line: LineString,
    homes: pd.DataFrame,
    places: gpd.GeoDataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    n_bins, mids = empty_bins(line)
    crossing = {l_km: np.zeros(n_bins) for l_km in L_KM}
    same_side = {l_km: np.zeros(n_bins) for l_km in L_KM}
    by_type = {(kind, l_km): np.zeros(n_bins) for kind in KINDS for l_km in L_KM}
    places_by_kind = {kind: places[places["kind"] == kind].reset_index(drop=True) for kind in KINDS}
    trees = {
        kind: STRtree(places_by_kind[kind].geometry.values) if len(places_by_kind[kind]) else None
        for kind in KINDS
    }
    share_errors: list[float] = []
    homes_used = 0
    for rec in homes.itertuples():
        home = Point(float(rec.x), float(rec.y))
        if home.distance(line) > HOME_M:
            continue
        homes_used += 1
        if homes_used % 5000 == 0:
            print(f"  processed {homes_used} homes", flush=True)
        accumulate_home(
            line,
            home,
            float(rec.population),
            places_by_kind,
            trees,
            n_bins,
            crossing,
            same_side,
            by_type=by_type,
            share_errors=share_errors,
        )

    rows = {
        "bin": np.arange(n_bins),
        "start_m": np.arange(n_bins) * STEP_M,
        "end_m": np.minimum(line.length, (np.arange(n_bins) + 1) * STEP_M),
        "mid_m": mids,
        "km": mids / 1000.0,
    }
    type_rows = {
        "bin": np.arange(n_bins),
        "km": mids / 1000.0,
    }
    for l_km in L_KM:
        label = l_label(l_km)
        rows[f"crossing_L{label}"] = smooth(crossing[l_km])
        rows[f"same_side_L{label}"] = smooth(same_side[l_km])
        rows[f"crossing_raw_L{label}"] = crossing[l_km]
        for kind in KINDS:
            kind_key = kind.replace(" ", "_")
            type_rows[f"{kind_key}_L{label}"] = smooth(by_type[(kind, l_km)])
    table = pd.DataFrame(rows)
    type_table = pd.DataFrame(type_rows)
    checks = {
        "homes": int(homes_used),
        "people": float(homes["population"].sum()) if len(homes) else 0.0,
        "places": int(len(places)),
        "share_checks": int(len(share_errors)),
        "max_share_error": float(max(share_errors) if share_errors else 0.0),
        "shares_add_to_one": bool((max(share_errors) if share_errors else 0.0) < 1e-9),
        "length_m": float(line.length),
        "bins": int(n_bins),
        "note": "Relative demand. Not a count of people or trips. Today's crossings are not used.",
    }
    return table, type_table, checks


def swap_check() -> dict:
    """Made-up road: one place, home moved to the other side. Distances stay the same."""
    line = LineString([(0.0, 0.0), (4000.0, 0.0)])
    places = gpd.GeoDataFrame(
        {"kind": ["high school"], "geometry": [Point(2000.0, -400.0)]},
        crs=CRS_UTM,
    )
    places_by_kind = {kind: places.iloc[0:0] for kind in KINDS}
    places_by_kind["high school"] = places
    trees = {
        kind: STRtree(frame.geometry.values) if len(frame) else None
        for kind, frame in places_by_kind.items()
    }
    n_bins, _ = empty_bins(line)

    def totals(point: Point) -> tuple[float, float]:
        crossing = {l_km: np.zeros(n_bins) for l_km in L_KM}
        same_side = {l_km: np.zeros(n_bins) for l_km in L_KM}
        accumulate_home(line, point, 100.0, places_by_kind, trees, n_bins, crossing, same_side)
        return float(crossing[1.0].sum()), float(same_side[1.0].sum())

    north_cross, north_same = totals(Point(2000.0, 200.0))
    south_cross, south_same = totals(Point(2000.0, -200.0))
    ok = (
        abs(north_cross - 100.0) < 1e-6
        and abs(north_same) < 1e-6
        and abs(south_cross) < 1e-6
        and abs(south_same - 100.0) < 1e-6
    )
    return {
        "ok": bool(ok),
        "north_crossing": north_cross,
        "north_same_side": north_same,
        "south_crossing": south_cross,
        "south_same_side": south_same,
        "note": "Made-up check. One place stays put. Moving the home across the road swaps crossing demand and same-side activity.",
    }


def write_chart(table: pd.DataFrame, path, title: str) -> None:
    fig, ax = plt.subplots(figsize=(10, 3.6))
    ax.plot(table["km"], table["crossing_L1"], color="#c9a227", linewidth=1.4)
    ax.set_xlabel("Km along our map line")
    ax.set_ylabel("Crossing demand, L = 1 km")
    ax.set_title(title)
    ax.text(
        0.0,
        -0.28,
        "Relative measure. Estimated from where people live and where places are. Not a count.",
        transform=ax.transAxes,
        fontsize=8,
    )
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)


def reference_line(nh16: LineString) -> LineString:
    fs = foresight_line()
    start = nh16.project(Point(fs.coords[0]))
    end = nh16.project(Point(fs.coords[-1]))
    if start > end:
        start, end = end, start
    return slice_line(nh16, start, end)


def run_one(name: str, line: LineString, facilities: gpd.GeoDataFrame, csv_name: str, chart_name: str | None) -> dict:
    print(f"  homes for {name}", flush=True)
    homes = worldpop_homes(line)
    print(f"  {len(homes)} homes", flush=True)
    places = nearby_places(line, facilities)
    print(f"  {len(places)} places", flush=True)
    table, type_table, checks = demand_table(line, homes, places)
    print(f"  demand table ready", flush=True)
    table.to_csv(OUTPUTS / csv_name, index=False)
    type_table.to_csv(OUTPUTS / csv_name.replace(".csv", "_by_type.csv"), index=False)
    checks["swap"] = swap_check()
    if chart_name:
        write_chart(table, OUTPUTS / chart_name, f"Crossing demand along {name}")
    return checks


def main() -> None:
    OUTPUTS.mkdir(parents=True, exist_ok=True)
    facilities = gpd.read_file(PROCESSED / "facilities.gpkg")
    nh16 = load_line("NH16")
    nh2 = load_line("NH2")
    ref = reference_line(nh16)
    summary = {"L_km": list(L_KM), "kinds": KINDS, "worldpop": str(WORLDPOP_TIF.name)}
    print("demand NH-16 Odisha", flush=True)
    summary["nh16_odisha"] = run_one("NH-16 Odisha", nh16, facilities, "demand_nh16.csv", "demand_nh16.png")
    print("demand NH-16 reference", flush=True)
    summary["nh16_reference"] = run_one(
        "NH-16 reference stretch",
        ref,
        facilities,
        "demand_nh16_reference.csv",
        "demand_nh16_reference.png",
    )
    print("demand NH-2", flush=True)
    summary["nh2"] = run_one("NH-2", nh2, facilities, "demand_nh2.csv", "demand_nh2.png")
    (OUTPUTS / "demand_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps({k: summary[k] for k in ("nh16_odisha", "nh16_reference", "nh2")}, indent=2))


if __name__ == "__main__":
    main()
