"""Input validation only (SPEC 1)."""

from datetime import UTC, datetime, timedelta

from rest_framework import serializers

from trips.domain import thresholds as t
from trips.domain.geometry import haversine_miles
from trips.domain.types import LatLng, Place, TripRequest


class PlaceSerializer(serializers.Serializer):
    label = serializers.CharField(max_length=300)
    position = serializers.ListField(child=serializers.FloatField(), min_length=2, max_length=2)

    def validate_position(self, value):
        lng, lat = value
        if not (-180 <= lng <= 180 and -90 <= lat <= 90):
            raise serializers.ValidationError("Must be [longitude, latitude].")
        return value

    def to_place(self, data) -> Place:
        lng, lat = data["position"]
        return Place(data["label"], LatLng(lat, lng))


class TripInputSerializer(serializers.Serializer):
    origin = PlaceSerializer()
    destination = PlaceSerializer()
    departure_at = serializers.DateTimeField()
    load_lb = serializers.IntegerField(min_value=t.MIN_LOAD_LB, max_value=t.MAX_LOAD_LB)

    default_error_messages = {"same_place": "Choose a destination different from the origin."}

    def validate_departure_at(self, value: datetime) -> datetime:
        value = value.astimezone(UTC)
        now = datetime.now(UTC)
        if value < now - timedelta(seconds=t.DEPARTURE_GRACE_SECONDS):
            raise serializers.ValidationError(
                "Departure is in the past. Choose a time from now on."
            )
        if value > now + timedelta(days=t.MAX_DEPARTURE_DAYS_AHEAD):
            raise serializers.ValidationError(
                f"Departure must be within {t.MAX_DEPARTURE_DAYS_AHEAD} days from now."
            )
        return value

    def validate(self, attrs):
        o, d = attrs["origin"]["position"], attrs["destination"]["position"]
        if haversine_miles(LatLng(o[1], o[0]), LatLng(d[1], d[0])) < t.SAME_PLACE_MILES:
            raise serializers.ValidationError({"destination": self.error_messages["same_place"]})
        return attrs

    def to_request(self, interval_miles: int = t.DEFAULT_INTERVAL_MILES) -> TripRequest:
        data = self.validated_data
        return TripRequest(
            origin=PlaceSerializer().to_place(data["origin"]),
            destination=PlaceSerializer().to_place(data["destination"]),
            departure=data["departure_at"],
            load_lb=data["load_lb"],
            interval_miles=interval_miles,
        )


class PlanInputSerializer(TripInputSerializer):
    interval_miles = serializers.ChoiceField(
        choices=t.INTERVALS_MILES, default=t.DEFAULT_INTERVAL_MILES
    )

    def to_request(self, interval_miles: int | None = None) -> TripRequest:
        return super().to_request(int(self.validated_data["interval_miles"]))
