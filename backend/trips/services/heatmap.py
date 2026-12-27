"""Risk across the trip corridor, hour by hour, for the map slider."""

from datetime import datetime, timedelta

from ..domain.geo import Point, bearing, destination_point
from ..domain.risk import risk_level
from ..domain.route import Route
from ..providers.weather import Forecasts

HOURS = 49  # departure through +48
ALONG_MILES = 30
ACROSS_MILES = (-30, 0, 30)
CELL_DEGREES = 0.35
MAX_POINTS = 250  # each point is a billable forecast location


def corridor_points(routes: list[Route]) -> list[Point]:
    cells: dict[tuple[int, int], Point] = {}
    for route in routes:
        for i in range(int(route.distance_miles // ALONG_MILES) + 1):
            here, _ = route.position_at(i * ALONG_MILES)
            ahead, _ = route.position_at(i * ALONG_MILES + 5)
            heading = bearing(here, ahead)
            for offset in ACROSS_MILES:
                point = destination_point(here, heading + 90, offset)
                cells.setdefault((round(point[0] / CELL_DEGREES), round(point[1] / CELL_DEGREES)), point)
    points = list(cells.values())
    step = max(1, -(-len(points) // MAX_POINTS))
    return points[::step]


def build(points: list[Point], forecasts: Forecasts, departure: datetime, load_lbs: float) -> list[dict]:
    hours = [departure + timedelta(hours=h) for h in range(HOURS)]
    return [
        {
            "lat": round(lat, 3),
            "lon": round(lon, 3),
            "risk": [int(risk_level(series.at(t).conditions, load_lbs)) for t in hours],
        }
        for lat, lon in points
        for series in (forecasts.near((lat, lon)),)  # looked up once per point, not per hour
    ]
