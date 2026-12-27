from datetime import UTC, datetime, timedelta

from rest_framework import serializers

from .services.planner import TripRequest
from .services.timezones import to_utc


class PlaceSerializer(serializers.Serializer):
    label = serializers.CharField(max_length=200)
    lat = serializers.FloatField(min_value=-90, max_value=90)
    lon = serializers.FloatField(min_value=-180, max_value=180)


class PlanSerializer(serializers.Serializer):
    origin = PlaceSerializer()
    destination = PlaceSerializer()
    departure = serializers.RegexField(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$")
    load_lbs = serializers.FloatField(min_value=0, max_value=80_000)
    sample_miles = serializers.ChoiceField(choices=(10, 25, 50), default=25)
    include_breaks = serializers.BooleanField(default=True)
    height_ft = serializers.FloatField(min_value=8, max_value=16, default=13.5)
    hazmat = serializers.BooleanField(default=False)

    def validate(self, data):
        origin = (data["origin"]["lat"], data["origin"]["lon"])
        destination = (data["destination"]["lat"], data["destination"]["lon"])
        if origin == destination:
            raise serializers.ValidationError("Origin and destination are the same place.")
        try:
            departure = datetime.fromisoformat(data["departure"])
            departure_utc = to_utc(departure, origin)  # overflows at the edge of the calendar
        except (ValueError, OverflowError):
            raise serializers.ValidationError({"departure": "Enter a real date and time."}) from None
        if departure_utc < datetime.now(UTC) - timedelta(hours=1):
            raise serializers.ValidationError({"departure": "Departure time is in the past."})
        data["request"] = TripRequest(
            origin,
            destination,
            departure,
            data["load_lbs"],
            data["sample_miles"],
            data["include_breaks"],
            data["height_ft"],
            data["hazmat"],
        )
        return data
