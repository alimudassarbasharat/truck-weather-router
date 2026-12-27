import json

from trips.providers import valhalla

CHICAGO, GARY = (41.8781, -87.6298), (41.5934, -87.3464)


def encode(points):
    """The reverse of valhalla.decode, to build test responses."""
    out, previous = [], (0, 0)
    for point in points:
        current = tuple(round(value * 1e6) for value in point)
        for new, old in zip(current, previous, strict=True):
            value = (new - old) << 1
            value = ~value if value < 0 else value
            while value >= 0x20:
                out.append(chr((0x20 | (value & 0x1F)) + 63))
                value >>= 5
            out.append(chr(value + 63))
        previous = current
    return "".join(out)


def test_decodes_what_the_server_sends():
    assert valhalla.decode(encode([CHICAGO, GARY])) == [CHICAGO, GARY]


def test_vehicle_adds_the_empty_truck_and_converts_units():
    assert valhalla.Vehicle(13.5, 35_000, True).costing() == {"height": 4.11, "weight": 31.8, "hazmat": True}
    assert valhalla.Vehicle(load_lbs=80_000).costing()["weight"] == 36.3  # capped at the legal gross


def test_reads_distance_time_and_alternatives(monkeypatch):
    trip = {
        "legs": [
            {
                "shape": encode([CHICAGO, GARY]),
                "maneuvers": [{"begin_shape_index": 0, "end_shape_index": 1, "length": 30, "time": 3600}],
            }
        ]
    }
    sent = {}

    def fake(url, params, service):
        assert " " not in params["json"]  # the real server answers 400 to these
        sent.update(json.loads(params["json"]))
        return {"trip": trip, "alternates": [{"trip": trip}]}

    monkeypatch.setattr(valhalla, "get_json", fake)
    routes = valhalla.request([CHICAGO, GARY], valhalla.Vehicle(), alternatives=True)

    assert len(routes) == 2
    assert round(routes[0].distance_miles) == 30
    assert round(routes[0].drive_hours, 2) == 1.0
    assert sent["costing"] == "truck"


def test_joins_two_halves_and_drops_the_spur_between_them():
    a, b, c, spur = (40.0, -90.0), (40.0, -91.0), (40.0, -92.0), (40.5, -91.0)
    first = valhalla.Path([a, b, spur], [10, 3], [100, 30])
    second = valhalla.Path([spur, b, c], [3, 20], [30, 200])

    assert valhalla.join(first, second) == valhalla.Path([a, b, c], [10, 20], [100, 200])


def test_a_long_detour_is_asked_for_in_two_halves(monkeypatch):
    asked = []

    def fake(waypoints, vehicle, alternatives):
        asked.append(waypoints)
        return [valhalla.Path(list(waypoints), [1609.344], [60])]

    monkeypatch.setattr(valhalla, "_paths", fake)
    far = [(41.88, -87.63), (42.8, -96.4), (39.74, -104.99)]
    routes = valhalla.request(far, valhalla.Vehicle(), alternatives=False)

    assert asked == [far[:2], far[1:]]
    assert round(routes[0].distance_miles) == 2
