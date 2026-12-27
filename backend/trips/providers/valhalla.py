"""Truck routes from the public Valhalla server.

Unlike a car router it avoids roads whose recorded height or weight limit the
vehicle breaks, and hazmat bans. It can only know what OpenStreetMap records.
"""

import json
from dataclasses import dataclass
from itertools import pairwise
from typing import NamedTuple

from django.conf import settings

from ..domain.geo import Point, distance_miles
from ..domain.route import METERS_PER_MILE, Route
from .http import get_json

# The public server refuses trips longer than 1,500 km in a straight line.
MAX_STRAIGHT_MILES = 930
MAX_ALTERNATES = 2

FEET_TO_METERS = 0.3048
POUNDS_PER_TONNE = 2204.62
EMPTY_TRUCK_LBS = 35_000  # a tractor and dry van; the driver enters only the load
LEGAL_GROSS_LBS = 80_000


@dataclass(frozen=True)
class Vehicle:
    height_ft: float = 13.5
    load_lbs: float = 0.0
    hazmat: bool = False

    def costing(self) -> dict:
        gross = min(self.load_lbs + EMPTY_TRUCK_LBS, LEGAL_GROSS_LBS)
        return {
            "height": round(self.height_ft * FEET_TO_METERS, 2),
            "weight": round(gross / POUNDS_PER_TONNE, 1),
            "hazmat": self.hazmat,
        }


class Path(NamedTuple):
    points: list[Point]
    meters: list[float]  # one per segment, as are the seconds
    seconds: list[float]


def request(waypoints: list[Point], vehicle: Vehicle, alternatives: bool) -> list[Route]:
    if len(waypoints) == 3 and sum(distance_miles(a, b) for a, b in pairwise(waypoints)) > MAX_STRAIGHT_MILES:
        # The limit counts the whole detour, so each half is asked for on its own.
        first, second = (_paths(list(half), vehicle, False)[0] for half in pairwise(waypoints))
        paths = [join(first, second)]
    else:
        paths = _paths(waypoints, vehicle, alternatives)
    return [Route.from_segments(*path, settings.TRUCK_MAX_MPH) for path in paths]


def _paths(waypoints: list[Point], vehicle: Vehicle, alternatives: bool) -> list[Path]:
    body = {
        "locations": [{"lat": round(lat, 6), "lon": round(lon, 6)} for lat, lon in waypoints],
        "costing": "truck",
        "costing_options": {"truck": vehicle.costing()},
        "alternates": MAX_ALTERNATES if alternatives else 0,
        "units": "miles",
    }
    # Pass through a detour point without stopping or turning round there.
    for location in body["locations"][1:-1]:
        location["type"] = "through"
    # No spaces: they travel as "+", which this server cannot parse.
    query = {"json": json.dumps(body, separators=(",", ":"))}
    data = get_json(f"{settings.VALHALLA_URL}/route", query, "truck routing")
    return [parse(item["trip"]) for item in (data, *data.get("alternates", []))]


def join(first: Path, second: Path) -> Path:
    """One path from two that meet, without the out-and-back where they meet."""
    end, start = len(first.points) - 1, 0
    while end > 0 and start < len(second.points) - 2 and first.points[end - 1] == second.points[start + 1]:
        end, start = end - 1, start + 1
    return Path(
        first.points[: end + 1] + second.points[start + 1 :],
        first.meters[:end] + second.meters[start:],
        first.seconds[:end] + second.seconds[start:],
    )


def decode(shape: str) -> list[Point]:
    """Google's polyline format with six decimal places."""
    points, lat, lon, index = [], 0, 0, 0
    while index < len(shape):
        deltas = []
        for _ in range(2):
            value, shift, chunk = 0, 0, 0x20
            while chunk >= 0x20:
                chunk = ord(shape[index]) - 63
                value |= (chunk & 0x1F) << shift
                shift += 5
                index += 1
            deltas.append(~(value >> 1) if value & 1 else value >> 1)
        lat, lon = lat + deltas[0], lon + deltas[1]
        points.append((lat / 1e6, lon / 1e6))
    return points


def parse(trip: dict) -> Path:
    points: list[Point] = []
    meters: list[float] = []
    seconds: list[float] = []
    for leg in trip["legs"]:
        shape = decode(leg["shape"])
        for step in leg["maneuvers"]:
            stretch = shape[step["begin_shape_index"] : step["end_shape_index"] + 1]
            lengths = [distance_miles(a, b) for a, b in pairwise(stretch)]
            total = sum(lengths) or 1.0
            # Time and length are given per manoeuvre, so share them out along its points.
            meters += [step["length"] * METERS_PER_MILE * part / total for part in lengths]
            seconds += [step["time"] * part / total for part in lengths]
        points += shape[1:] if points else shape
    return Path(points, meters, seconds)
