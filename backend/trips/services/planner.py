"""Turns a trip request into ranked, weather-assessed routes."""

from dataclasses import dataclass
from datetime import datetime, timedelta

from ..domain import hazard, hos, ranking
from ..domain.geo import Point
from ..domain.risk import RiskLevel, assess, risk_level
from ..domain.route import Checkpoint, Route, sample
from ..providers import routing, weather
from ..providers.valhalla import Vehicle
from . import heatmap
from .timezones import local_stamp, to_utc

DEPARTURE_OFFSETS = (0, 3, 6, 9, 12, 18, 24)
GEOMETRY_POINTS = 1500


@dataclass(frozen=True)
class TripRequest:
    origin: Point
    destination: Point
    departure_local: datetime  # wall-clock time at the origin
    load_lbs: float
    sample_miles: int
    include_breaks: bool
    height_ft: float = Vehicle.height_ft
    hazmat: bool = False


@dataclass
class Evaluation:
    checkpoints: list[dict]
    summary: ranking.RiskSummary
    hazard: dict | None


def describe_hazard(rows: list[dict], segments) -> dict | None:
    run = hazard.worst_stretch(segments)
    if run is None:
        return None
    first, last = run
    start_mile = sum(length for _, length in segments[:first])
    end_mile = start_mile + sum(length for _, length in segments[first : last + 1])
    return {
        "level": rows[first]["level"],
        "from_mile": round(start_mile),
        "to_mile": round(end_mile),
        "eta": rows[first]["eta"],
        "reason": ", ".join(rows[first]["reasons"]),
    }


def route_name(index: int) -> str:
    return f"Route {'ABC'[index]}"


class Planner:
    def __init__(self, request: TripRequest):
        self.request = request
        self.departure = to_utc(request.departure_local, request.origin)

    def elapsed(self, drive_hours: float) -> float:
        return hos.elapsed_hours(drive_hours) if self.request.include_breaks else drive_hours

    def plan(self) -> dict:
        vehicle = Vehicle(self.request.height_ft, self.request.load_lbs, self.request.hazmat)
        routes, truck_checked = routing.find_routes(self.request.origin, self.request.destination, vehicle)
        samples = [sample(route, self.request.sample_miles) for route in routes]
        corridor = heatmap.corridor_points(routes)

        # One forecast window covers every route, departure option and slider hour.
        longest = max(self.elapsed(route.drive_hours) for route in routes)
        end = self.departure + timedelta(hours=max(longest + DEPARTURE_OFFSETS[-1], heatmap.HOURS))
        weather.check_horizon(end)
        points = [c.point for stops in samples for c in stops] + corridor
        forecasts = weather.fetch(points, self.departure, end)

        evaluations = [self._evaluate(stops, forecasts) for stops in samples]
        ranked = sorted(
            range(len(routes)),
            key=lambda i: ranking.sort_key(evaluations[i].summary, self.elapsed(routes[i].drive_hours)),
        )
        ordered = [self._describe(i, routes[i], evaluations[i], rank) for rank, i in enumerate(ranked, start=1)]

        best = ordered[0] if ordered[0]["viable"] else None
        return {
            "departure": local_stamp(self.departure, self.request.origin),
            "routes": ordered,
            "recommended_id": best["id"] if best else None,
            "recommendation": explain(best, ordered),
            "departure_options": self._departure_options(routes, samples, forecasts),
            "heatmap": heatmap.build(corridor, forecasts, self.departure, self.request.load_lbs),
            "warnings": self._warnings(routes, forecasts.step, truck_checked),
        }

    def _arrivals(self, stops: list[Checkpoint], forecasts, departure: datetime):
        """When the truck reaches each checkpoint, and the weather it meets there."""
        for stop in stops:
            eta = departure + timedelta(hours=self.elapsed(stop.drive_hours))
            yield stop, eta, forecasts.near(stop.point).at(eta)

    def _summarise(self, stops: list[Checkpoint], forecasts, departure: datetime) -> ranking.RiskSummary:
        return ranking.summarise(
            (risk_level(forecast.conditions, self.request.load_lbs), stop.segment_miles)
            for stop, _, forecast in self._arrivals(stops, forecasts, departure)
        )

    def _evaluate(self, stops: list[Checkpoint], forecasts) -> Evaluation:
        rows, segments = [], []
        for stop, eta, forecast in self._arrivals(stops, forecasts, self.departure):
            verdict = assess(forecast.conditions, self.request.load_lbs)
            segments.append((verdict.level, stop.segment_miles))
            rows.append(
                {
                    "mile": round(stop.mile, 1),
                    "lat": round(stop.point[0], 5),
                    "lon": round(stop.point[1], 5),
                    "eta": local_stamp(eta, stop.point),
                    "level": int(verdict.level),
                    "reasons": list(verdict.reasons),
                    "wind_mph": round(forecast.conditions.wind_mph),
                    "gust_mph": round(forecast.gust_mph),
                    "rain_in_hr": round(forecast.conditions.rain_in_hr, 2),
                    "snow_in_hr": round(forecast.conditions.snow_in_hr, 2),
                    "temperature_f": round(forecast.temperature_f),
                }
            )
        return Evaluation(rows, ranking.summarise(segments), describe_hazard(rows, segments))

    def _describe(self, index: int, route: Route, evaluation: Evaluation, rank: int) -> dict:
        total_hours = self.elapsed(route.drive_hours)
        summary = evaluation.summary
        step = -(-len(route.points) // GEOMETRY_POINTS)  # rounded up, to stay within the limit
        line = route.points[::step]
        if line[-1] != route.points[-1]:
            line = [*line, route.points[-1]]
        return {
            "id": f"route-{index + 1}",
            "name": route_name(index),
            "rank": rank,
            "distance_miles": round(route.distance_miles, 1),
            "drive_hours": round(route.drive_hours, 2),
            "total_hours": round(total_hours, 2),
            "arrival": local_stamp(self.departure + timedelta(hours=total_hours), self.request.destination),
            "geometry": [[round(lon, 5), round(lat, 5)] for lat, lon in line],
            "checkpoints": evaluation.checkpoints,
            "miles_by_level": [round(summary.miles_by_level[level], 1) for level in RiskLevel],
            "average_risk": round(summary.average_risk, 2),
            "worst_level": int(summary.worst),
            "viable": summary.viable,
            "hazard": evaluation.hazard,
        }

    def _departure_options(self, routes, samples, forecasts) -> list[dict]:
        """Would leaving later be safer? Uses forecasts already downloaded."""
        options = []
        now_key = None
        for offset in DEPARTURE_OFFSETS:
            departure = self.departure + timedelta(hours=offset)
            candidates = []
            for index, (route, stops) in enumerate(zip(routes, samples, strict=True)):
                summary = self._summarise(stops, forecasts, departure)
                candidates.append((ranking.sort_key(summary, self.elapsed(route.drive_hours)), index, summary))
            key, index, summary = min(candidates, key=lambda c: c[0])
            safety = key[:-1]  # drop travel time: "safer" is about weather only
            now_key = safety if now_key is None else now_key
            options.append(
                {
                    "offset_hours": offset,
                    "safer_than_now": safety < now_key,
                    "departure": local_stamp(departure, self.request.origin),
                    "route_name": route_name(index),
                    "viable": summary.viable,
                    "severe_miles": round(summary.miles_by_level[RiskLevel.SEVERE]),
                    "high_miles": round(summary.miles_by_level[RiskLevel.HIGH]),
                    "average_risk": round(summary.average_risk, 2),
                }
            )
        return options

    def _warnings(self, routes: list[Route], grid_degrees: float, truck_checked: bool) -> list[str]:
        warnings = []
        if len(routes) < routing.WANTED_ROUTES:
            warnings.append(f"Only {len(routes)} sensibly different road route(s) exist for this trip.")
        if grid_degrees > weather.GRID_DEGREES[0]:
            warnings.append(f"Long trip: forecasts are read on a grid of about {grid_degrees * 69:.0f} miles.")
        warnings.append(
            "Routes avoid the truck height, weight and hazmat limits recorded in OpenStreetMap. "
            "Limits missing from the map cannot be checked."
            if truck_checked
            else "Truck height, weight and hazmat limits are NOT checked for this trip: it uses car routing."
        )
        return warnings


def explain(best: dict | None, ordered: list[dict]) -> str:
    if best is None:
        return "Do not travel at this time. Every route crosses a No Travel zone; check the later departures."
    miles = best["miles_by_level"]
    text = (
        f"It has {miles[RiskLevel.SEVERE]:.0f} severe and "
        f"{miles[RiskLevel.HIGH]:.0f} high-risk miles, average risk {best['average_risk']:.2f}."
    )
    blocked = [r["name"] for r in ordered if not r["viable"]]
    if blocked:
        text += f" {', '.join(blocked)} crosses a No Travel zone."
    extra = best["total_hours"] - min(r["total_hours"] for r in ordered)
    if extra >= 0.1:
        text += f" It takes {extra:.1f} h longer than the fastest route in exchange for lower risk."
    else:
        text += " It is also the fastest."
    return text
