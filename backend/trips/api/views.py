"""Thin views: validate, call one service, present."""

from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from trips.services.heatmap import build_heatmap
from trips.services.places import search_places
from trips.services.plan_trip import plan_trip

from .presenters import present_heatmap, present_places, present_plan
from .serializers import PlanInputSerializer, TripInputSerializer

MIN_QUERY_LENGTH = 2


class PlacesView(APIView):
    def get(self, request: Request) -> Response:
        query = request.query_params.get("q", "").strip()
        if len(query) < MIN_QUERY_LENGTH:
            return Response(present_places([]))
        return Response(present_places(search_places(query)))


class PlanView(APIView):
    def post(self, request: Request) -> Response:
        serializer = PlanInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(present_plan(plan_trip(serializer.to_request())))


class HeatmapView(APIView):
    def post(self, request: Request) -> Response:
        serializer = TripInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(present_heatmap(build_heatmap(serializer.to_request())))
