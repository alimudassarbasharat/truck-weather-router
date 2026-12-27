from datetime import UTC, datetime
from functools import lru_cache
from zoneinfo import ZoneInfo

from timezonefinder import TimezoneFinder

from ..domain.geo import Point

_finder = TimezoneFinder()


@lru_cache(maxsize=4096)
def _zone_name(lat: float, lon: float) -> str:
    return _finder.timezone_at(lat=lat, lng=lon) or "UTC"


def zone_at(point: Point) -> ZoneInfo:
    return ZoneInfo(_zone_name(round(point[0], 2), round(point[1], 2)))


def to_utc(local: datetime, point: Point) -> datetime:
    """Read a wall-clock time as local time at ``point``."""
    return local.replace(tzinfo=zone_at(point)).astimezone(UTC)


def local_stamp(moment: datetime, point: Point) -> dict:
    local = moment.astimezone(zone_at(point))
    return {"iso": local.isoformat(timespec="minutes"), "zone": local.tzname()}
