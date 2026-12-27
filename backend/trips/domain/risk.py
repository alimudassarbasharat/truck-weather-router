"""Weather and load risk rules.

Pure functions with no I/O, so every threshold can be tested directly.
The assessment brief gives ranges that share their edges (0.10-0.25,
0.25-0.50). A value that sits exactly on a shared edge is classed in the
higher band: when in doubt, warn the driver.
"""

from dataclasses import dataclass
from enum import IntEnum


class RiskLevel(IntEnum):
    LOW = 0
    MODERATE = 1
    HIGH = 2
    SEVERE = 3
    NO_TRAVEL = 4


@dataclass(frozen=True)
class Conditions:
    wind_mph: float
    rain_in_hr: float
    snow_in_hr: float


@dataclass(frozen=True)
class Assessment:
    level: RiskLevel
    reasons: tuple[str, ...]


WIND_BANDS = ((55, RiskLevel.NO_TRAVEL), (45, RiskLevel.SEVERE), (35, RiskLevel.HIGH), (25, RiskLevel.MODERATE))

HIGH_WIND_LOAD_LBS = 30_000
MEDIUM_WIND_LOAD_LBS = 40_000


def wind_level(mph: float) -> RiskLevel:
    for floor, level in WIND_BANDS:
        if mph >= floor:
            return level
    return RiskLevel.LOW


def _precipitation_level(rate: float, moderate: float, high: float, severe: float, no_travel: float) -> RiskLevel:
    # The brief says "No Travel" is strictly above the last value, so that edge stays Severe.
    if rate > no_travel:
        return RiskLevel.NO_TRAVEL
    if rate >= severe:
        return RiskLevel.SEVERE
    if rate >= high:
        return RiskLevel.HIGH
    if rate >= moderate:
        return RiskLevel.MODERATE
    return RiskLevel.LOW


def rain_level(rate: float) -> RiskLevel:
    return _precipitation_level(rate, 0.10, 0.25, 0.50, 1.00)


def snow_level(rate: float) -> RiskLevel:
    return _precipitation_level(rate, 0.5, 1.0, 2.0, 3.0)


def load_level(wind_mph: float, load_lbs: float) -> RiskLevel:
    """Extra restriction for heavy trailers in crosswind conditions."""
    if wind_mph >= 55:
        return RiskLevel.NO_TRAVEL
    if wind_mph >= 45 and load_lbs > HIGH_WIND_LOAD_LBS:
        return RiskLevel.NO_TRAVEL
    if wind_mph >= 35 and load_lbs > MEDIUM_WIND_LOAD_LBS:
        return RiskLevel.SEVERE
    return RiskLevel.LOW


def risk_level(conditions: Conditions, load_lbs: float) -> RiskLevel:
    """The level alone, for the heatmap and later departures, which show no reasons."""
    return max(
        wind_level(conditions.wind_mph),
        rain_level(conditions.rain_in_hr),
        snow_level(conditions.snow_in_hr),
        load_level(conditions.wind_mph, load_lbs),
    )


def assess(conditions: Conditions, load_lbs: float) -> Assessment:
    """The worst of all rules wins, and we keep the reasons behind it."""
    worst = risk_level(conditions, load_lbs)
    if worst is RiskLevel.LOW:  # most of the road: skip writing reasons nobody reads
        return Assessment(worst, ())
    findings = (
        (wind_level(conditions.wind_mph), f"wind {conditions.wind_mph:.0f} mph"),
        (rain_level(conditions.rain_in_hr), f"rain {conditions.rain_in_hr:.2f} in/hr"),
        (snow_level(conditions.snow_in_hr), f"snow {conditions.snow_in_hr:.1f} in/hr"),
        (
            load_level(conditions.wind_mph, load_lbs),
            f"{load_lbs:,.0f} lb load in {conditions.wind_mph:.0f} mph wind",
        ),
    )
    return Assessment(worst, tuple(text for level, text in findings if level == worst))
