from shapely.geometry import LineString, Point

from pipeline.geo import count_crossings, is_across, side_of_line


def test_side_left_right_and_on_line():
    line = LineString([(0, 0), (100, 0)])  # eastbound
    left = Point(50, 10)
    right = Point(50, -10)
    on = Point(50, 0)
    assert side_of_line(line, left)[0] == 1
    assert side_of_line(line, right)[0] == -1
    assert side_of_line(line, on)[0] == 0


def test_side_reversed_road():
    line = LineString([(100, 0), (0, 0)])  # westbound
    # Point north of the road is on the right when travelling west
    north = Point(50, 10)
    south = Point(50, -10)
    assert side_of_line(line, north)[0] == -1
    assert side_of_line(line, south)[0] == 1


def test_bend_across_counts_odd_crossings():
    # U-shaped road: home inside the U, place outside, straight line crosses twice -> same side by odd/even
    line = LineString([(0, 0), (0, 100), (100, 100), (100, 0)])
    home = Point(50, 50)
    place = Point(50, 150)
    n = count_crossings(line, home, place)
    assert n == 1
    assert is_across(line, home, place)

    place_same = Point(-20, 50)
    assert is_across(line, home, place_same)


def test_point_on_line_side_zero():
    line = LineString([(0, 0), (0, 50), (40, 50)])
    side, _, dist = side_of_line(line, Point(0, 25))
    assert dist < 0.5
    assert side == 0
