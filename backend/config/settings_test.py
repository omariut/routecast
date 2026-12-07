"""Settings for the test suite: development defaults, no live keys needed."""

import os

os.environ.setdefault("DJANGO_DEBUG", "true")
os.environ["WEATHER_SOURCE"] = "demo"
os.environ.setdefault("TOMTOM_API_KEY", "test-key")

from .settings import *  # noqa: E402,F403

CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
REST_FRAMEWORK = {**REST_FRAMEWORK, "DEFAULT_THROTTLE_CLASSES": []}  # noqa: F405
