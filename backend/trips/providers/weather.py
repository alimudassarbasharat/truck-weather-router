"""Hourly forecasts from Open-Meteo, batched and cached.

Open-Meteo reports precipitation as the total for the hour *ending* at each
timestamp, so conditions at 14:20 are read from the 15:00 row.
"""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from django.conf import settings
from django.core.cache import cache

from ..domain.geo import Point
from ..domain.risk import Conditions
from ..errors import PlanningError, ProviderError
from .http import get_json

FORECAST_DAYS = 16
BATCH_SIZE = 100
PARALLEL_REQUESTS = 4
CACHE_SECONDS = 30 * 60
VARIABLES = ("wind_speed_10m", "wind_gusts_10m", "rain", "showers", "snowfall", "temperature_2m")


@dataclass(frozen=True)
class Weather:
    conditions: Conditions
    gust_mph: float
    temperature_f: float


@dataclass(frozen=True)
class Series:
    start: datetime
    rows: list[tuple]  # one tuple per hour, in VARIABLES order

    def at(self, moment: datetime) -> Weather:
        index = -int((self.start - moment).total_seconds() // 3600)  # ceiling
        if not 0 <= index < len(self.rows) or None in self.rows[index]:
            # Never treat missing data as good weather.
            raise PlanningError("The forecast does not cover the whole trip. Choose an earlier departure.")
        wind, gust, rain, showers, snow, temperature = self.rows[index]
        return Weather(Conditions(wind, rain + showers, snow), gust, temperature)


# The free tier allows about 600 locations a minute. Trips that need more are read on a
# coarser grid, rather than leaving the driver waiting for the limit to reset.
MAX_LOCATIONS = 550
GRID_DEGREES = (0.1, 0.2, 0.3, 0.4, 0.5)  # 0.1 is about 7 miles, close to the forecast models


def grid_key(point: Point, step: float = GRID_DEGREES[0]) -> Point:
    """The forecast cell a point falls in."""
    return round(round(point[0] / step) * step, 2), round(round(point[1] / step) * step, 2)


def grid_step(points: list[Point]) -> float:
    """The finest grid on which the whole trip fits in one request allowance."""
    for step in GRID_DEGREES:
        if len({grid_key(point, step) for point in points}) <= MAX_LOCATIONS:
            return step
    return GRID_DEGREES[-1]


@dataclass(frozen=True)
class Forecasts:
    step: float
    series: dict[Point, Series]  # by forecast cell

    def near(self, point: Point) -> Series:
        return self.series[grid_key(point, self.step)]


def check_horizon(end: datetime) -> None:
    if end > datetime.now(UTC) + timedelta(days=FORECAST_DAYS - 1):
        raise PlanningError(f"Forecasts only reach {FORECAST_DAYS} days ahead. Choose an earlier departure.")


def _cache_key(point: Point, window: str) -> str:
    return f"wx:{point[0]}:{point[1]}:{window}"


def fetch(points: list[Point], start: datetime, end: datetime) -> Forecasts:
    """A forecast for the cell around every point."""
    start = start.astimezone(UTC).replace(minute=0, second=0, microsecond=0)
    end = end.astimezone(UTC).replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
    window = f"{start:%Y%m%d%H}-{end:%Y%m%d%H}"

    step = grid_step(points)
    result, missing = {}, []
    for key in dict.fromkeys(grid_key(point, step) for point in points):
        cached = cache.get(_cache_key(key, window))
        if cached:
            result[key] = cached
        else:
            missing.append(key)

    # Long trips need several batches; fetching them side by side keeps the wait short.
    batches = [missing[i : i + BATCH_SIZE] for i in range(0, len(missing), BATCH_SIZE)]
    with ThreadPoolExecutor(max_workers=PARALLEL_REQUESTS) as pool:
        responses = pool.map(lambda batch: _request(batch, start, end), batches)
        for batch, series_list in zip(batches, responses, strict=True):
            for key, series in zip(batch, series_list, strict=True):
                cache.set(_cache_key(key, window), series, CACHE_SECONDS)
                result[key] = series
    return Forecasts(step, result)


def _request(keys: list[Point], start: datetime, end: datetime) -> list[Series]:
    params = {
        "latitude": ",".join(str(lat) for lat, _ in keys),
        "longitude": ",".join(str(lon) for _, lon in keys),
        "hourly": ",".join(VARIABLES),
        "wind_speed_unit": "mph",
        "precipitation_unit": "inch",
        "temperature_unit": "fahrenheit",
        "timeformat": "unixtime",
        "start_hour": f"{start:%Y-%m-%dT%H:%M}",
        "end_hour": f"{end:%Y-%m-%dT%H:%M}",
    }
    data = get_json(f"{settings.OPEN_METEO_URL}/v1/forecast", params, "weather")
    locations = data if isinstance(data, list) else [data]  # one location comes back unwrapped
    try:
        return [
            Series(
                datetime.fromtimestamp(item["hourly"]["time"][0], UTC),
                list(zip(*(item["hourly"][name] for name in VARIABLES), strict=True)),
            )
            for item in locations
        ]
    except (KeyError, IndexError) as exc:
        raise ProviderError("The weather service returned an unexpected response.") from exc
