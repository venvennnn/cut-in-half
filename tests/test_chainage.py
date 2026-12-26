from crashtest.chainage import parse_km


def test_km_mark_formats():
    assert parse_km("491.3") == 491.3
    assert parse_km("491+300") == 491.3
    assert parse_km("491300") == 491.3
    assert parse_km("478+00") == 478.0
    assert parse_km("") is None
    assert parse_km(" ") is None
    assert parse_km("junk") is None
    assert parse_km("km 12") is None
