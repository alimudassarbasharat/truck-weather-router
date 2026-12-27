from trips.domain.ranking import sort_key, summarise
from trips.domain.risk import RiskLevel

L, M, H, S, N = RiskLevel


def key(segments, hours=10):
    return sort_key(summarise(segments), hours)


def test_no_travel_is_never_preferred():
    brief_block = key([(N, 5), (L, 495)])
    long_severe = key([(S, 300), (L, 200)])
    assert long_severe < brief_block


def test_priority_order():
    assert key([(H, 400)]) < key([(S, 10), (L, 390)])  # severe miles first
    assert key([(M, 400)]) < key([(H, 10), (L, 390)])  # then high miles
    assert key([(L, 400)], hours=15) < key([(M, 400)], hours=8)  # then average risk
    assert key([(L, 400)], hours=8) < key([(L, 400)], hours=9)  # then time


def test_average_is_weighted_by_miles():
    assert summarise([(L, 300), (S, 100)]).average_risk == 0.75


def test_tiny_differences_do_not_outvote_travel_time():
    assert key([(H, 10.2), (L, 390)], hours=8) < key([(H, 9.9), (L, 390.3)], hours=14)
