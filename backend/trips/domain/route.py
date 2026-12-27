"""A driven path with truck timing, and the checkpoints we sample along it."""

from bisect import bisect_left
from dataclasses import dataclass
from itertools import accumulate

from .geo import Point

METERS_PER_MILE = 1609.344


@dataclass(frozen=True)
class Route:
    points: list[Point]
    miles: list[float]  # cumulative miles at each point
    hours: list[float]  # cumulative driving hours at each point

    @property
    def distance_miles(self) -> float:
        return self.miles[-1]

    @property
    def drive_hours(self) -> float:
        return self.hours[-1]

    @classmethod
    def from_segments(cls, points, meters, seconds, max_mph: float) -> "Route":
        """Build from per-segment distance and car duration.

        Routing services time routes for cars. A loaded truck cannot hold those
        speeds, so no segment is driven faster than ``max_mph``.
        """
        seg_miles = [m / METERS_PER_MILE for m in meters]
        seg_hours = [max(s / 3600, d / max_mph) for s, d in zip(seconds, seg_miles, strict=True)]
        return cls(points, [0.0, *accumulate(seg_miles)], [0.0, *accumulate(seg_hours)])

    def position_at(self, mile: float) -> tuple[Point, float]:
        """Interpolated location and driving hours at a given mile."""
        mile = min(max(mile, 0.0), self.distance_miles)
        i = bisect_left(self.miles, mile)
        if i == 0:
            return self.points[0], 0.0
        start, end = self.miles[i - 1], self.miles[i]
        t = 0.0 if end == start else (mile - start) / (end - start)
        (lat1, lon1), (lat2, lon2) = self.points[i - 1], self.points[i]
        point = (lat1 + (lat2 - lat1) * t, lon1 + (lon2 - lon1) * t)
        return point, self.hours[i - 1] + (self.hours[i] - self.hours[i - 1]) * t


@dataclass(frozen=True)
class Checkpoint:
    mile: float
    point: Point
    drive_hours: float
    segment_miles: float  # the stretch of road this sample speaks for


def sample(route: Route, every_miles: float) -> list[Checkpoint]:
    """Checkpoints at a fixed spacing, always including both ends.

    Each checkpoint covers the road halfway to its neighbours, so the segment
    lengths add up to the route length and risk can be weighted by miles.
    """
    total = route.distance_miles
    marks = [i * every_miles for i in range(int(total // every_miles) + 1)]
    if total - marks[-1] > 0.5:
        marks.append(total)
    else:
        marks[-1] = total

    edges = [0.0, *((a + b) / 2 for a, b in zip(marks, marks[1:], strict=False)), total]
    checkpoints = []
    for index, mile in enumerate(marks):
        point, hours = route.position_at(mile)
        checkpoints.append(Checkpoint(mile, point, hours, edges[index + 1] - edges[index]))
    return checkpoints
