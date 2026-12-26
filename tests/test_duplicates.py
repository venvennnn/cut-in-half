import geopandas as gpd
from shapely.geometry import Point

from pipeline.clean_places import drop_near_duplicates
from pipeline.geo import project_point
from pipeline.paths import CRS_UTM


def _row(uid, hab_id, name, pop, lon, lat):
    return {
        "uid": uid,
        "hab_id": hab_id,
        "name": name,
        "population": pop,
        "state": "Odisha",
        "geometry": project_point(lon, lat),
    }


def test_kesapur_keshapur_becomes_one():
    # Coordinates from the PMGSY file, about 243 m apart, same population.
    rows = [
        _row("Odisha:535155", 535155, "Keshapur", 5938, 85.05, 19.70),
        _row("Odisha:1294137", 1294137, "Kesapur", 5938, 85.051, 19.701),
    ]
    gdf = gpd.GeoDataFrame(rows, geometry="geometry", crs=CRS_UTM)
    # Force them within 1.5 km regardless of the dummy lon/lat above.
    gdf.loc[0, "geometry"] = Point(300000, 2200000)
    gdf.loc[1, "geometry"] = Point(300200, 2200100)
    cleaned, log = drop_near_duplicates(gdf)
    assert len(cleaned) == 1
    assert len(log) == 1
    assert set(log.iloc[0][["kept_name", "removed_name"]]) == {"Keshapur", "Kesapur"}


def test_same_population_far_apart_stay_two():
    rows = [
        _row("Odisha:1", 1, "Alpha", 1000, 85.0, 19.7),
        _row("Odisha:2", 2, "Alpha", 1000, 85.2, 19.9),
    ]
    gdf = gpd.GeoDataFrame(rows, geometry="geometry", crs=CRS_UTM)
    gdf.loc[0, "geometry"] = Point(300000, 2200000)
    gdf.loc[1, "geometry"] = Point(310000, 2210000)
    cleaned, log = drop_near_duplicates(gdf)
    assert len(cleaned) == 2
    assert len(log) == 0
