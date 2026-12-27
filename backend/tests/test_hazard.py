from trips.domain.hazard import worst_stretch
from trips.domain.risk import RiskLevel

L, M, H, S, N = RiskLevel


def test_clear_route_has_no_hazard():
    assert worst_stretch([(L, 25), (L, 25)]) is None


def test_picks_the_longest_run_of_the_worst_level():
    segments = [(H, 10), (L, 25), (H, 25), (H, 25), (M, 100)]
    assert worst_stretch(segments) == (2, 3)


def test_worse_level_beats_a_longer_run():
    assert worst_stretch([(H, 300), (S, 5)]) == (1, 1)
