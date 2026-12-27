from itertools import pairwise

import pytest

from trips.domain.geo import distance_miles
from trips.domain.hos import elapsed_hours
from trips.domain.route import METERS_PER_MILE, Route, sample
from trips.providers.routing import doubles_back


def straight_route(miles: int, car_mph: float = 70, max_mph: float = 60) -> Route:
    points = [(40.0, -90.0 + i * 0.019) for i in range(miles + 1)]
    return Route.from_segments(points, [METERS_PER_MILE] * miles, [3600 / car_mph] * miles, max_mph)


def test_truck_speed_is_capped():
    assert straight_route(120).drive_hours == pytest.approx(2.0)


def test_slow_roads_keep_their_own_time():
    assert straight_route(120, car_mph=30).drive_hours == pytest.approx(4.0)


@pytest.mark.parametrize("every", [10, 25, 50])
def test_segments_add_up_to_the_route(every):
    stops = sample(straight_route(137), every)
    assert stops[0].mile == 0
    assert stops[-1].mile == pytest.approx(137)
    assert sum(s.segment_miles for s in stops) == pytest.approx(137)


def test_no_duplicate_checkpoint_at_the_destination():
    assert [round(s.mile) for s in sample(straight_route(100), 25)] == [0, 25, 50, 75, 100]


@pytest.mark.parametrize(
    "driving,elapsed", [(0, 0), (8, 8), (9, 9.5), (11, 11.5), (12, 22.5), (20, 31.0), (22, 33.0)]
)
def test_hours_of_service(driving, elapsed):
    assert elapsed_hours(driving) == pytest.approx(elapsed)


def test_spots_a_detour_that_doubles_back():
    def road(points):
        miles = [distance_miles(a, b) * 1609.344 for a, b in pairwise(points)]
        return Route.from_segments(points, miles, [60] * len(miles), 60)

    straight = road([(40.0, -90.0), (40.0, -92.0), (40.0, -94.0)])
    there_and_back = road([(40.0, -90.0), (40.0, -92.0), (41.5, -92.0), (40.05, -92.05), (40.0, -94.0)])

    assert not doubles_back(straight)
    assert doubles_back(there_and_back)
