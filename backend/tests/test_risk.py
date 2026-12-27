import pytest

from trips.domain.risk import Conditions, RiskLevel, assess, rain_level, snow_level, wind_level

L, M, H, S, N = RiskLevel


@pytest.mark.parametrize("mph,expected", [(24.9, L), (25, M), (34.9, M), (35, H), (45, S), (54.9, S), (55, N)])
def test_wind_bands(mph, expected):
    assert wind_level(mph) is expected


@pytest.mark.parametrize("rate,expected", [(0.09, L), (0.10, M), (0.25, H), (0.50, S), (1.00, S), (1.01, N)])
def test_rain_bands(rate, expected):
    assert rain_level(rate) is expected


@pytest.mark.parametrize("rate,expected", [(0.4, L), (0.5, M), (1.0, H), (2.0, S), (3.0, S), (3.1, N)])
def test_snow_bands(rate, expected):
    assert snow_level(rate) is expected


@pytest.mark.parametrize(
    "wind,load,expected",
    [
        (45, 30_000, S),  # the limit is "more than" 30,000 lb
        (45, 30_001, N),
        (35, 40_000, H),
        (35, 40_001, S),
        (55, 0, N),
    ],
)
def test_load_rules(wind, load, expected):
    assert assess(Conditions(wind, 0, 0), load).level is expected


def test_reports_every_reason_for_the_worst_level():
    verdict = assess(Conditions(wind_mph=36, rain_in_hr=0.3, snow_in_hr=0), 10_000)
    assert verdict.level is H
    assert verdict.reasons == ("wind 36 mph", "rain 0.30 in/hr")


def test_calm_weather_has_no_reasons():
    assert assess(Conditions(5, 0, 0), 79_000).reasons == ()
