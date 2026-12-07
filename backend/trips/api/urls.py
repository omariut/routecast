from django.urls import path

from .views import HeatmapView, PlacesView, PlanView

urlpatterns = [
    path("places", PlacesView.as_view()),
    path("trips/plan", PlanView.as_view()),
    path("heatmap", HeatmapView.as_view()),
]
