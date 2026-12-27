"""The whole request cycle with the two third party services faked."""

from datetime import UTC, datetime, timedelta

import pytest
from django.core.cache import cache
from django.test import Client

from trips.errors import ProviderError
from trips.providers import routing, valhalla, weather

CHICAGO = {"label": "Chicago", "lat": 41.88, "lon": -87.63}
ST_LOUIS = {"label": "St. Louis", "lat": 38.63, "lon": -90.20}


def osrm_route(bend: float, miles: int = 300) -> dict:
    """A line from Chicago to St. Louis that bows east or west by ``bend`` degrees."""
    count = 60
    coords = []
    for i in range(count + 1):
        t = i / count
        coords.append([-87.63 + (-90.20 + 87.63) * t + bend * 4 * t * (1 - t), 41.88 + (38.63 - 41.88) * t])
    meters = [miles * 1609.344 / count] * count
    seconds = [miles / 65 * 3600 / count] * count
    return {
        "geometry": {"coordinates": coords},
        "legs": [{"annotation": {"distance": meters, "duration": seconds}}],
    }


def forecast(params: dict, wind_for) -> list[dict]:
    start = datetime.fromisoformat(params["start_hour"]).replace(tzinfo=UTC)
    end = datetime.fromisoformat(params["end_hour"]).replace(tzinfo=UTC)
    hours = int((end - start).total_seconds() // 3600) + 1
    times = [int((start + timedelta(hours=h)).timestamp()) for h in range(hours)]
    result = []
    lats, lons = (map(float, params[key].split(",")) for key in ("latitude", "longitude"))
    for lat, lon in zip(lats, lons, strict=True):
        hourly = {name: [0.0] * hours for name in weather.VARIABLES}
        hourly["wind_speed_10m"] = [wind_for(lat, lon)] * hours
        result.append({"hourly": {"time": times, **hourly}})
    return result


@pytest.fixture
def fake_services(monkeypatch):
    def install(wind_for=lambda lat, lon: 5.0, bends=(0.0, 1.0, -1.0)):
        cache.clear()

        def truck_router_down(url, params, service):
            raise ProviderError("down")

        monkeypatch.setattr(valhalla, "get_json", truck_router_down)
        monkeypatch.setattr(
            routing,
            "get_json",
            lambda url, params, service: {"code": "Ok", "routes": [osrm_route(b) for b in bends]},
        )
        monkeypatch.setattr(weather, "get_json", lambda url, params, service: forecast(params, wind_for))

    return install


def post_plan(**overrides):
    tomorrow = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%dT08:00")
    body = {
        "origin": CHICAGO,
        "destination": ST_LOUIS,
        "departure": tomorrow,
        "load_lbs": 35_000,
        "sample_miles": 25,
        **overrides,
    }
    return Client().post("/api/plan", body, content_type="application/json")


def test_returns_three_ranked_routes(fake_services):
    fake_services()
    body = post_plan().json()
    assert [r["rank"] for r in body["routes"]] == [1, 2, 3]
    assert body["recommended_id"] == body["routes"][0]["id"]
    assert len(body["heatmap"][0]["risk"]) == 49
    assert body["departure"]["zone"] in {"CST", "CDT"}


def test_avoids_a_storm_on_the_direct_route(fake_services):
    def storm(lat, lon):
        return 60.0 if 40.0 < lat < 40.5 and -89.5 < lon < -88.4 else 5.0

    fake_services(wind_for=storm)
    body = post_plan(sample_miles=10).json()
    by_name = {route["name"]: route for route in body["routes"]}
    assert not by_name["Route A"]["viable"]  # the straight line crosses the storm
    assert body["routes"][0]["viable"]
    assert body["routes"][0]["name"] != "Route A"
    assert "Route A crosses a No Travel zone" in body["recommendation"]


def test_suggests_waiting_when_a_storm_is_passing(fake_services, monkeypatch):
    fake_services()

    def clearing(url, params, service):
        data = forecast(params, lambda lat, lon: 5.0)
        for location in data:
            winds = location["hourly"]["wind_speed_10m"]
            winds[:14] = [48.0] * 14  # windy for the first half day only
        return data

    monkeypatch.setattr(weather, "get_json", clearing)
    body = post_plan().json()
    assert body["routes"][0]["hazard"]["from_mile"] == 0
    assert body["departure_options"][0]["safer_than_now"] is False
    assert any(option["safer_than_now"] for option in body["departure_options"])


def test_says_do_not_travel_when_every_route_is_blocked(fake_services):
    fake_services(wind_for=lambda lat, lon: 60.0)
    body = post_plan().json()
    assert body["recommended_id"] is None
    assert body["recommendation"].startswith("Do not travel")


def test_missing_forecast_is_an_error_not_good_weather(fake_services, monkeypatch):
    fake_services()
    monkeypatch.setattr(weather, "get_json", lambda url, params, service: forecast(params, lambda lat, lon: None))
    response = post_plan()
    assert response.status_code == 422


@pytest.mark.parametrize(
    "overrides",
    [
        {"departure": "2020-01-01T08:00"},
        {"departure": "2027-13-01T08:00"},
        {"load_lbs": -1},
        {"sample_miles": 7},
        {"destination": CHICAGO},
    ],
)
def test_rejects_bad_input(overrides):
    assert post_plan(**overrides).status_code == 400


def test_far_future_departure_is_explained(fake_services):
    fake_services()
    later = (datetime.now() + timedelta(days=40)).strftime("%Y-%m-%dT08:00")
    response = post_plan(departure=later)
    assert response.status_code == 422
    assert "days ahead" in response.json()["detail"]


def test_departure_at_the_edge_of_the_calendar_is_refused():
    response = post_plan(departure="9999-12-31T23:00")
    assert response.status_code == 400
