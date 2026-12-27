"""Three distinct road routes, checked for trucks where possible.

Valhalla's truck router is tried first. Long trips, or a failure there, fall back
to OSRM, a car router, and the driver is told. Either often returns a single path
for long trips. When that happens we ask for
routes through a waypoint pushed to either side of the straight line, and keep
only those that are reasonably short and actually different.
"""

import logging

from django.conf import settings
from django.core.cache import cache

from ..domain.geo import Point, bearing, destination_point, distance_miles
from ..domain.route import Route
from ..errors import PlanningError, ProviderError
from . import valhalla
from .http import get_json

logger = logging.getLogger(__name__)

WANTED_ROUTES = 3
DETOUR_OFFSETS = (0.15, -0.15, 0.3, -0.3)
MAX_DETOUR_RATIO = 1.5
MAX_SHARED_FRACTION = 0.8
# A road that returns this close to where it was this much driving earlier has doubled back.
LOOP_GAP_MILES = 10
LOOP_LENGTH_MILES = 40
CACHE_SECONDS = 60 * 60  # roads do not change while a driver tries other times and loads


def _car_request(waypoints: list[Point], alternatives: bool) -> list[Route]:
    coordinates = ";".join(f"{lon:.6f},{lat:.6f}" for lat, lon in waypoints)
    params = {"overview": "full", "geometries": "geojson", "annotations": "distance,duration"}
    if alternatives:
        params["alternatives"] = WANTED_ROUTES
    else:
        params["continue_straight"] = "true"
    data = get_json(f"{settings.OSRM_URL}/route/v1/driving/{coordinates}", params, "routing")
    if data.get("code") != "Ok":
        return []
    return [_parse(item) for item in data["routes"]]


def _parse(item: dict) -> Route:
    points = [(lat, lon) for lon, lat in item["geometry"]["coordinates"]]
    meters, seconds = [], []
    for leg in item["legs"]:
        meters += leg["annotation"]["distance"]
        seconds += leg["annotation"]["duration"]
    return Route.from_segments(points, meters, seconds, settings.TRUCK_MAX_MPH)


def _cells(route: Route) -> set[tuple[float, float]]:
    """Coarse footprint of a route (about 3 mile cells), used to spot duplicates."""
    step = max(route.distance_miles / 200, 1.0)
    count = int(route.distance_miles // step) + 1
    cells = set()
    for i in range(count):
        (lat, lon), _ = route.position_at(i * step)
        cells.add((round(lat * 20) / 20, round(lon * 20) / 20))
    return cells


def doubles_back(route: Route) -> bool:
    """True for a detour that drives out to its waypoint and more or less retraces its steps."""
    step = LOOP_GAP_MILES / 2
    points = [route.position_at(i * step)[0] for i in range(int(route.distance_miles // step) + 1)]
    apart = int(LOOP_LENGTH_MILES // step)
    return any(
        distance_miles(point, later) < LOOP_GAP_MILES
        for i, point in enumerate(points)
        for later in points[i + apart :]
    )


def is_distinct(cells: set, others: list[set]) -> bool:
    return all(len(cells & other) / len(cells) < MAX_SHARED_FRACTION for other in others)


def find_routes(origin: Point, destination: Point, vehicle: valhalla.Vehicle) -> tuple[list[Route], bool]:
    """Up to three routes, and whether truck limits were checked for them."""
    key = "routes:{:.4f},{:.4f};{:.4f},{:.4f};".format(*origin, *destination) + str(vehicle.costing())
    key = key.replace(" ", "")
    if found := cache.get(key):
        return found
    found = _truck_or_car(origin, destination, vehicle)
    # A short list may mean a detour request failed, so it is not remembered.
    if len(found[0]) == WANTED_ROUTES:
        cache.set(key, found, CACHE_SECONDS)
    return found


def _truck_or_car(origin: Point, destination: Point, vehicle: valhalla.Vehicle) -> tuple[list[Route], bool]:
    if distance_miles(origin, destination) <= valhalla.MAX_STRAIGHT_MILES:
        try:
            return _search(origin, destination, lambda points, alt: valhalla.request(points, vehicle, alt)), True
        except ProviderError:
            logger.warning("Truck routing failed, using car routing", exc_info=True)
    return _search(origin, destination, _car_request), False


def _search(origin: Point, destination: Point, request) -> list[Route]:
    direct = request([origin, destination], True)
    if not direct:
        raise PlanningError("No drivable road route was found between these two places.")

    chosen: list[Route] = []
    footprints: list[set] = []  # one per chosen route, so each is worked out once
    limit = min(r.distance_miles for r in direct) * MAX_DETOUR_RATIO

    def consider(route: Route) -> None:
        if (
            len(chosen) < WANTED_ROUTES
            and route.distance_miles <= limit
            and is_distinct(cells := _cells(route), footprints)
        ):
            chosen.append(route)
            footprints.append(cells)

    for route in direct:
        consider(route)

    span = distance_miles(origin, destination)
    heading = bearing(origin, destination)
    midpoint = destination_point(origin, heading, span / 2)
    looping: list[Route] = []  # used only if nothing tidier makes up the numbers
    for offset in DETOUR_OFFSETS:
        if len(chosen) >= WANTED_ROUTES:
            break
        via = destination_point(midpoint, heading + 90, span * offset)
        try:
            detours = request([origin, via, destination], False)
        except ProviderError:
            continue  # an extra option is nice to have, not worth failing the plan
        for route in detours:
            if doubles_back(route):
                looping.append(route)
            else:
                consider(route)

    for route in looping:
        consider(route)

    return chosen
