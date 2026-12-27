"""The stretch of road a driver should know about before leaving."""

from collections.abc import Sequence

from .risk import RiskLevel


def worst_stretch(segments: Sequence[tuple[RiskLevel, float]]) -> tuple[int, int] | None:
    """First and last index of the longest unbroken run at the worst level.

    ``segments`` are (level, miles) in driving order. None if the whole route is low risk.
    """
    worst = max((level for level, _ in segments), default=RiskLevel.LOW)
    if worst == RiskLevel.LOW:
        return None
    best, best_miles, start, miles = None, 0.0, None, 0.0
    for index, (level, length) in enumerate(segments):
        if level != worst:
            start, miles = None, 0.0
            continue
        start = index if start is None else start
        miles += length
        if best is None or miles > best_miles:
            best, best_miles = (start, index), miles
    return best
