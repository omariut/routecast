from django.conf import settings
from django.http import Http404, HttpRequest, HttpResponse
from django.urls import include, path, re_path


def frontend(request: HttpRequest) -> HttpResponse:
    """Serve the built single-page app; WhiteNoise serves its assets."""
    index = settings.FRONTEND_DIST / "index.html"
    if not index.is_file():
        raise Http404("Frontend not built. Run `npm run build` in frontend/.")
    return HttpResponse(index.read_text(), content_type="text/html")


urlpatterns = [
    path("api/", include("trips.api.urls")),
    re_path(r"^(?!api/).*$", frontend),
]
