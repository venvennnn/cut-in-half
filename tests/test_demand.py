"""Made-up checks for crossing demand. No real crash data."""
from shapely.geometry import LineString, Point
import geopandas as gpd
import numpy as np

from pipeline.demand import (
    accumulate_home,
    empty_bins,
    shares_for_places,
)
from pipeline.paths import CRS_UTM
from shapely.strtree import STRtree


def test_shares_add_to_one():
    distances = np.array([200.0, 800.0, 1500.0, 4000.0])
    for l_m in (300.0, 1000.0, 5000.0):
        shares = shares_for_places(distances, l_m)
        assert abs(float(shares.sum()) - 1.0) < 1e-12
        assert shares[0] > shares[-1]


def test_moving_home_to_the_other_side_swaps_demand():
    line = LineString([(0.0, 0.0), (4000.0, 0.0)])
    places = gpd.GeoDataFrame(
        {
            "kind": ["high school"],
            "geometry": [Point(2000.0, -400.0)],
        },
        crs=CRS_UTM,
    )
    # Other kinds have no places, so they add nothing.
    places_by_kind = {
        "high school": places,
        "college": places.iloc[0:0],
        "health": places.iloc[0:0],
        "market": places.iloc[0:0],
        "bus stop": places.iloc[0:0],
    }
    trees = {
        kind: STRtree(frame.geometry.values) if len(frame) else None
        for kind, frame in places_by_kind.items()
    }
    n_bins, _ = empty_bins(line)
    from pipeline.demand import L_KM

    def totals(home: Point) -> tuple[float, float]:
        crossing = {l_km: np.zeros(n_bins) for l_km in L_KM}
        same_side = {l_km: np.zeros(n_bins) for l_km in L_KM}
        accumulate_home(
            line,
            home,
            100.0,
            places_by_kind,
            trees,
            n_bins,
            crossing,
            same_side,
        )
        return float(crossing[1.0].sum()), float(same_side[1.0].sum())

    north_cross, north_same = totals(Point(2000.0, 200.0))
    south_cross, south_same = totals(Point(2000.0, -200.0))
    # The only place stays put. Moving the home across the road swaps the two totals.
    assert abs(north_cross - 100.0) < 1e-6
    assert abs(north_same - 0.0) < 1e-6
    assert abs(south_cross - 0.0) < 1e-6
    assert abs(south_same - 100.0) < 1e-6
