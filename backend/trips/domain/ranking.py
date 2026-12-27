"""Route comparison, in the order the brief asks for."""

from collections.abc import Iterable
from dataclasses import dataclass

from .risk import RiskLevel


@dataclass(frozen=True)
class RiskSummary:
    miles_by_level: dict[RiskLevel, float]
    average_risk: float  # 0 (low) to 4 (no travel), weighted by miles
    worst: RiskLevel

    @property
    def viable(self) -> bool:
        return self.worst < RiskLevel.NO_TRAVEL


def summarise(segments: Iterable[tuple[RiskLevel, float]]) -> RiskSummary:
    miles = {level: 0.0 for level in RiskLevel}
    for level, length in segments:
        miles[level] += length
    total = sum(miles.values())
    average = sum(level * length for level, length in miles.items()) / total if total else 0.0
    worst = max((level for level, length in miles.items() if length > 0), default=RiskLevel.LOW)
    return RiskSummary(miles, average, worst)


def sort_key(summary: RiskSummary, hours: float) -> tuple:
    """Lower is better.

    A route that crosses a No Travel zone is never preferred over one that does
    not. The brief's four criteria follow. Values are rounded so that noise,
    such as a tenth of a mile, cannot outvote hours of extra driving.
    """
    return (
        round(summary.miles_by_level[RiskLevel.NO_TRAVEL]),
        round(summary.miles_by_level[RiskLevel.SEVERE]),
        round(summary.miles_by_level[RiskLevel.HIGH]),
        round(summary.average_risk, 2),
        hours,
    )
