# Architecture

How the code is organised and why. SPEC.md says what the app does; this file
says where each piece lives. If a change does not fit this structure, raise it
before bending the structure.

## Principles

1. **Rules are data, logic is small.** Every risk threshold lives in
   one table. One generic function reads the tables. Changing a rule is a
   one-line edit plus a test.
2. **The core is pure.** Rating, checkpoints, summaries and ranking take plain
   values and return plain values: no Django, no network, no clock, no
   randomness. That is what makes them trivially testable and trustworthy.
3. **One direction of dependency.** `api -> services -> domain`, and
   `services -> providers`. Nothing points the other way. `domain` imports only
   the standard library.
4. **Vendors stay at the edge.** Only `providers/` knows TomTom or Open-Meteo
   exist. They translate vendor JSON into domain types and vendor units into
   ours. Swapping a vendor touches one file.
5. **The server decides, the browser displays.** The frontend never computes a
   risk level, a ranking or an ETA. It formats and draws what it is given.
6. **Nothing speculative.** No database tables, task queue, global store,
   UI kit or abstraction layer until a requirement in SPEC.md needs one.
7. **Units in names.** `distance_miles`, `duration_seconds`, `wind_mph`. A
   bare `distance` or `speed` is a review failure.

## Technology

| Concern | Choice | Why |
|---|---|---|
| Backend | Python 3.12+, Django, Django REST Framework | Project standard; DRF for input validation, throttling, error handling |
| Persistence | None. No domain tables. | No requirement needs saved data. Django's SQLite database holds only the cache table. |
| Caching | Django cache framework, `DatabaseCache` on the SQLite database (`python manage.py createcachetable`) | Shared by every server process and thread, so the heatmap finds the plan's routes and throttling counts correctly; no extra service to run |
| Outbound HTTP | `httpx`, one shared client, explicit timeouts, one retry | Small, typed, easy to fake in tests |
| Domain types | Frozen dataclasses and `IntEnum` | Immutable, comparable, no framework coupling |
| Backend quality | `pytest`, `ruff` (lint and format), type hints on every function | Fast feedback, one tool for style |
| Frontend | React, TypeScript (strict), Vite | Project standard; strict types catch contract drift |
| Server state | TanStack Query | Caching, cancellation, loading and error states without hand-rolled effects |
| UI state | React state lifted to `App` | Three values (selected route, selected checkpoint, slider hour) do not need a store |
| Map | MapLibre GL JS, used directly | GPU rendering for smooth pan and slider; no wrapper between us and the performance-critical calls |
| Base map | OpenFreeMap vector style | Free, no key and no quota, so no key ever reaches the browser |
| Styling | CSS modules plus CSS variables | No build-time framework; level colours defined once as tokens |
| Dates and numbers | `Intl` formatters | No date library needed |
| Frontend quality | `tsc -b` (strict), oxlint, Prettier, Vitest for `lib/` and the contract | Types are the main safety net; unit tests only where there is logic |
| Delivery | Frontend on Vercel; Django on a VPS (Docker, gunicorn, behind the host's nginx for HTTPS). Vercel rewrites `/api/*` to the backend | Same origin for the browser, so no CORS; provider keys never leave the backend |

Use the latest stable release of each at build time and pin exact versions in
`requirements.txt` and `package-lock.json`.

## Repository

```
.
├── SPEC.md  CLAUDE.md  PROGRESS.md  README.md
├── docs/                 ARCHITECTURE.md, MILESTONES.md, BUILD_LOG.md
├── contracts/            sample API responses shared by backend and frontend tests
├── scripts/              check.sh, preflight.sh
├── deploy/               docker-compose.yml, nginx/ site file, .env.example (backend host)
├── backend/
│   ├── manage.py  requirements.txt  pyproject.toml  .env.example  Dockerfile
│   ├── config/           settings.py, urls.py, wsgi.py
│   └── trips/            the only Django app
│       ├── domain/       pure rules and calculations
│       ├── providers/    TomTom and Open-Meteo clients
│       ├── services/     use cases that orchestrate domain + providers
│       ├── api/          HTTP layer
│       └── tests/        mirrors the four folders above, plus fixtures/
└── frontend/
    ├── package.json  vite.config.ts  vercel.json  tsconfig.json  index.html
    └── src/
        ├── api/          client, contract types, query hooks
        ├── features/     trip-form, results, map, slider
        ├── lib/          formatting and level display helpers
        ├── theme/        tokens.css
        └── App.tsx  main.tsx
```

## Backend

### `trips/domain/`: the core

| File | Owns | Key functions |
|---|---|---|
| `levels.py` | `RiskLevel` (`IntEnum` LOW=0 .. NO_TRAVEL=4). Unknown is `None`, never a level. | |
| `thresholds.py` | Every rule number: band tables, load rules, `WIND_BASIS`, `AVG_RISK_PRECISION`, `MAX_LOAD_LB`, `TARE_LB`, intervals, `CONTINUOUS_DRIVING_NOTICE_SECONDS`, `FALLBACK_MAX_SLOWDOWN_FRACTION`, `DUPLICATE_OVERLAP_FRACTION`, `DUPLICATE_PROXIMITY_MILES`, `HEATMAP_CORRIDOR_MILES`, `HEATMAP_LATTICE_STEPS_DEGREES`, `HEATMAP_MAX_POINTS`, `HEATMAP_HOURS`, `FORECAST_CACHE_SECONDS` | data only |
| `types.py` | Frozen dataclasses: `LatLng`, `Route`, `Checkpoint`, `Conditions`, `Rating`, `Segment`, `RouteSummary`, `Recommendation`, `Notice`, `TripPlan`, `Heatmap` | data only |
| `rating.py` | SPEC 5 rated wind, SPEC 6 | `rated_wind_mph(conditions)`, `classify(value, bands)`, `apply_load_rules(wind_level, wind_mph, load_lb)`, `rate(conditions, load_lb) -> Rating` |
| `geometry.py` | Distance along a line | `haversine_miles`, `cumulative_miles`, `point_at_mile`, `slice_between_miles`, `distance_to_line_miles` |
| `routes.py` | SPEC 2 option selection | `is_near_duplicate(candidate, kept)`, `is_too_slow(fallback, fastest)`, `add_distinct(kept, candidates, limit, is_fallback)` |
| `checkpoints.py` | SPEC 3 and 4 | `place_checkpoints(route, interval_miles)`, `eta_at_mile(route, mile, departure)` |
| `forecast.py` | SPEC 5 window and hour rule | `forecast_window(departure, arrivals)`, `forecast_hour_for(eta)`, `conditions_at(series, eta)` |
| `segments.py` | SPEC 7 | `build_segments(route, checkpoints, ratings)` (midpoint ownership), `summarize(route, segments)` |
| `notices.py` | SPEC 2, 4, 5 notice rules | `trip_notices(routes, summaries, weather_rate_limited)` |
| `recommendation.py` | SPEC 8 | `rank_key(summary)`, `recommend(summaries)`, `reason(winner, others)` |
| `grid.py` | SPEC 10 area and spacing | `corridor_points(routes, corridor_miles, steps_degrees, max_points)` |
| `units.py` | The only conversions | `meters_to_miles`, `lb_to_kg` |

Rules as data, in `thresholds.py`:

```python
@dataclass(frozen=True)
class Band:
    lower: float
    level: RiskLevel
    inclusive: bool = True      # value >= lower, or value > lower

WIND_BANDS = (Band(25, MODERATE), Band(35, HIGH), Band(45, SEVERE), Band(55, NO_TRAVEL))
RAIN_BANDS = (Band(0.10, MODERATE), Band(0.25, HIGH), Band(0.50, SEVERE),
              Band(1.00, NO_TRAVEL, inclusive=False))
SNOW_BANDS = (Band(0.5, MODERATE), Band(1.0, HIGH), Band(2.0, SEVERE),
              Band(3.0, NO_TRAVEL, inclusive=False))

@dataclass(frozen=True)
class LoadRule:
    wind_level: RiskLevel       # applies when wind alone is this level
    load_over_lb: int           # strict greater-than
    becomes: RiskLevel

LOAD_RULES = (LoadRule(SEVERE, 30_000, NO_TRAVEL), LoadRule(HIGH, 40_000, SEVERE))

WIND_BASIS: Literal["gust", "sustained"] = "gust"   # gust = max(sustained, gust)
```

`Conditions` holds `wind_sustained_mph`, `wind_gust_mph`, `rain_in_per_hr` and
`snow_in_per_hr`, each possibly `None`. `rated_wind_mph` applies `WIND_BASIS`
and is the only place the basis is read.

`build_segments` splits the route at the midpoint between consecutive
checkpoints. Each segment carries the index and level of the checkpoint that
owns it, and its own slice of the geometry.

`corridor_points` tries each lattice step from finest to coarsest, keeps
lattice nodes (whole multiples of the step) within the corridor distance of
any route, and returns the first result at or under the cap. Distance is
measured against route geometry thinned to a few miles between points, which
is ample for a 50-mile corridor. Every step is a multiple of the 0.1 degree
forecast grid, so heatmap points and checkpoints share cached forecasts.

`classify` is one loop over a band table and is the only place a threshold is
compared. `rating.py` contains no numbers.

A `Rating` carries `level`, `driver` (`wind`, `rain` or `snow`) and `reason`
text, so the explanation is produced where the decision is made and nowhere else.

The recommendation is one tuple, `rank_key`, in SPEC 8 order. Sorting and the
reason sentence both read that tuple, so they cannot disagree.

### `trips/providers/`

| File | Does | Returns |
|---|---|---|
| `http.py` | Shared `httpx` client, timeouts, one retry, maps failures to `ProviderError`; HTTP 429 maps to `RateLimited` (a `ProviderError`) without retry | |
| `tomtom.py` | `search_places(query)`, `truck_routes(origin, destination, departure, gross_weight_kg, route_type=None, avoid=None)` | `list[Place]`, `list[Route]` |
| `open_meteo.py` | `hourly_forecast(points, start_hour, end_hour)`; always sends the explicit window; batching and grid snapping | `dict[LatLng, HourlySeries]` |
| `demo_weather.py` | Same `hourly_forecast` signature; deterministic generated series from a hash of grid cell and hour, with slow-moving weather systems so the slider shows change. Its shaping constants live here because they are not rules. | `dict[LatLng, HourlySeries]` |
| `weather.py` | `weather_source()`: returns `open_meteo` or `demo_weather` from the `WEATHER_SOURCE` setting. Services import only this. | |

A `Route` leaves the provider already in miles and seconds, with its geometry
and a cumulative time profile along it. Nothing downstream sees vendor JSON.
Caching wraps provider calls here, keyed on normalised inputs:

| Cached | Key | Time to live |
|---|---|---|
| Place search | query | 24 hours |
| Kept routes (after fallbacks and de-duplication) | origin, destination, departure, load | 60 minutes |
| Hourly forecast | grid cell, window start, window end | 60 minutes |

Changing the interval therefore costs no routing call and few weather calls,
and the heatmap reuses the plan's routes and window.

### `trips/services/`

- `trip_routes.py`: `trip_routes(request) -> list[Route]`. The cached route
  set: default request, then the SPEC 2 fallbacks while
  `domain.routes.add_distinct` keeps fewer than three.
- `plan_trip.py`: `plan_trip(request) -> TripPlan`. Routes, then checkpoints
  for all routes, then the forecast window, then one batched forecast call,
  then rate, segment, summarise, notices, recommend. If the forecast call
  fails (`RateLimited` or another `ProviderError`) every checkpoint is UNKNOWN
  and the matching weather warning is added. It contains sequencing only; any
  `if` about weather belongs in `domain`.
- `heatmap.py`: `build_heatmap(request) -> Heatmap`. Same routes and window
  as the plan, corridor grid, one batched forecast call, `rate` for every point
  and hour. If the forecast call fails it returns an unavailable heatmap.

Both use the same `rate` function, so the heatmap and checkpoints cannot drift.

### `trips/api/`

| File | Does |
|---|---|
| `serializers.py` | Input validation only (SPEC 1) |
| `presenters.py` | Domain dataclasses to response dictionaries. The only place field names of the API are written. |
| `views.py` | Thin: validate, call one service, present |
| `errors.py` | One exception handler producing the error shape below |
| `urls.py` | Three routes |

Views are throttled per client to protect the provider keys.

### Tests

- `tests/domain/`: the bulk. Table-driven with `pytest.mark.parametrize`; one
  row per boundary in SPEC 11.
- `tests/providers/`: parse recorded vendor responses from `tests/fixtures/`.
- `tests/services/`: providers replaced by fakes returning domain types.
- `tests/api/`: request in, response shape out, checked against `contracts/`.
- `tests/test_architecture.py`: fails if anything under `domain/` imports
  Django, DRF, `httpx`, or another `trips` layer.

## API contract

All times are ISO 8601 UTC. Coordinates are `[longitude, latitude]`. Levels are
`"LOW" | "MODERATE" | "HIGH" | "SEVERE" | "NO_TRAVEL" | null` (null = unknown).

### `GET /api/places?q=<text>`

```json
{ "places": [ { "label": "Denver, CO", "position": [-104.99, 39.74] } ] }
```

### `POST /api/trips/plan`

Request:

```json
{
  "origin": { "label": "Denver, CO", "position": [-104.99, 39.74] },
  "destination": { "label": "Kansas City, MO", "position": [-94.58, 39.10] },
  "departure_at": "2026-12-08T14:00:00Z",
  "load_lb": 42000,
  "interval_miles": 50
}
```

Response:

```json
{
  "status": "ok",
  "recommended_route_id": "B",
  "reason": "No Severe miles (Route A has 25); 25 minutes faster than Route C.",
  "bounds": [[-105.5, 38.4], [-94.0, 40.5]],
  "notices": [
    { "code": "continuous_driving", "route_id": "C", "severity": "info",
      "message": "Driving time exceeds 11 hours. Arrival times assume continuous driving with no rest stops." }
  ],
  "routes": [
    {
      "id": "A",
      "rank": 3,
      "summary": {
        "distance_miles": 603.2,
        "duration_seconds": 31200,
        "arrival_at": "2026-12-08T22:40:00Z",
        "miles_by_level": { "LOW": 478.2, "MODERATE": 100, "HIGH": 0, "SEVERE": 25, "NO_TRAVEL": 0 },
        "unknown_miles": 0,
        "average_risk": 0.4,
        "worst_checkpoint_index": 7
      },
      "checkpoints": [
        {
          "index": 7,
          "position": [-99.3, 38.9],
          "mile": 350,
          "eta": "2026-12-08T19:05:00Z",
          "wind_sustained_mph": 31,
          "wind_gust_mph": 47,
          "wind_mph": 47,
          "rain_in_per_hr": 0.02,
          "snow_in_per_hr": 0,
          "level": "NO_TRAVEL",
          "driver": "wind",
          "reason": "No Travel: gusts 47 mph with 42,000 lb load"
        }
      ],
      "segments": [
        { "checkpoint_index": 7, "from_mile": 325, "to_mile": 375, "miles": 50,
          "level": "NO_TRAVEL", "geometry": [[-99.8, 38.9], [-99.3, 38.9], [-98.9, 38.9]] }
      ],
      "truck_positions": [[-104.99, 39.74], [-104.1, 39.7]],
      "truck_miles": [0, 52.4]
    }
  ]
}
```

- `status` is `"ok"` or `"do_not_depart"`. In the second case
  `recommended_route_id` is null and `least_bad_route_id` is set.
- `segments[]` is the stretch owned by one checkpoint (midpoint to midpoint);
  `geometry` is that slice of the route, so the frontend draws one line layer
  coloured by `level`.
- `wind_mph` is the rated wind under `WIND_BASIS`; `wind_sustained_mph` and
  `wind_gust_mph` are always both present (null when missing).
- `notices[]` codes: `fewer_routes`, `continuous_driving` (with `route_id`),
  `weather_unavailable` (message says whether the limit was reached),
  `demo_weather`. Each also has `severity`: `"info"` or `"warning"`
  (`weather_unavailable` is a warning). The backend writes the message; the
  frontend shows it.
- `truck_positions` and `truck_miles` have 49 entries each, one per slider
  hour, computed on the server from the route's time profile. `truck_miles`
  places the truck on the road strip in the route card.
- `bounds` is used by the frontend to fit the map.

### `POST /api/heatmap`

Requested in parallel after the plan arrives, so routes appear without
waiting for it. The body is the trip inputs; the server reuses the cached
routes and the same forecast window as the plan.

```json
{
  "origin": { "label": "Denver, CO", "position": [-104.99, 39.74] },
  "destination": { "label": "Kansas City, MO", "position": [-94.58, 39.10] },
  "departure_at": "2026-12-08T14:00:00Z",
  "load_lb": 42000
}
```

```json
{
  "status": "ok",
  "cell_size_degrees": 0.5,
  "points": [[-105.5, 38.5], [-105.0, 38.5]],
  "levels_by_hour": ["0012", "0013"]
}
```

`levels_by_hour` has 49 strings. Character `i` of string `h` is the level
value of `points[i]` at hour `h` (`0` to `4`, `x` for unknown). Compact enough
to send all hours at once. `points` has at most 250 entries, each a whole
multiple of `cell_size_degrees`.

When the weather request fails the response is still HTTP 200:

```json
{ "status": "unavailable", "message": "Heatmap temporarily unavailable." }
```

In demo mode a successful response also carries
`"notice": "Demo weather: generated sample data, not a real forecast."`.

### Errors

```json
{ "error": { "code": "invalid_input", "message": "Departure time is in the past.",
             "fields": { "departure_at": "Must be in the future." } } }
```

| Code | HTTP | When |
|---|---|---|
| `invalid_input` | 400 | SPEC 1 validation |
| `no_route` | 422 | Router found nothing |
| `provider_unavailable` | 502 | Router or geocoder failed after retry |

A weather failure, including rate limiting, is not an error: affected
checkpoints come back with `level: null`, the plan carries a
`weather_unavailable` warning, and the heatmap returns `status: "unavailable"`.

`contracts/` holds one sample of each response. Backend API tests assert
against them; `frontend/src/api/types.ts` is checked against them in a Vitest
test. That is the whole contract mechanism.

## Frontend

```
src/
├── api/
│   ├── client.ts         fetch wrapper; throws ApiError with code, message, fields
│   ├── types.ts          the contract above, as TypeScript types
│   └── queries.ts        usePlaceSearch, usePlanTrip, useHeatmap
├── features/
│   ├── trip-form/        TripForm, PlaceInput (debounced suggestions), validation
│   ├── results/          RecommendationBanner, Notices, RouteList, RouteCard, CheckpointDetails
│   ├── map/
│   │   ├── MapView.tsx       owns the single map instance
│   │   ├── useMapInstance.ts create once, dispose on unmount
│   │   └── layers/           routes.ts, checkpoints.ts, heatmap.ts, trucks.ts
│   └── slider/           HourSlider
├── lib/
│   ├── format.ts         miles, durations, times with zone label
│   └── levels.ts         level to label and colour token, in one place
├── theme/tokens.css      level colours, spacing, type scale
└── App.tsx               holds trip input, selected route, selected checkpoint, hour
```

Rules:

- A feature folder imports from `api/`, `lib/` and `theme/`, never from another feature. `App` wires features together.
- Components are presentational where possible: props in, events out.
- Each file in `map/layers/` exports `add(map)` and `update(map, data)`. React
  calls `update`; it never recreates a source or layer.
- No `any`. API data is typed at `client.ts` and trusted after that.

### Rendering for smoothness

| Layer | Technique |
|---|---|
| Routes | One GeoJSON source of segment lines; colour is a data-driven expression on `level`; the recommended route is a second, thicker layer filtered by route id |
| Checkpoints | One circle layer; selection through feature state, not re-adding data |
| Heatmap | One fill layer of grid cells built once, each a square of `cell_size_degrees` centred on its point. Each cell carries its 49 hourly values as properties. Moving the slider changes only the paint expression to read the property for that hour: no data upload, no network, no React render of the map. When the heatmap is unavailable the layer stays empty and a short message replaces it. |
| Trucks | One small source of three points, updated from `truck_positions[hour]` |

Slider input is applied in an animation frame, so dragging stays at display refresh rate.

The map's attribution control carries "Routes © TomTom" and "Weather data by
Open-Meteo.com" (linked to https://open-meteo.com/), alongside the
OpenFreeMap style's own OpenFreeMap and OpenStreetMap credits.

## Configuration and delivery

- Settings come from environment variables read in `config/settings.py`:
  `TOMTOM_API_KEY`, `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `ALLOWED_HOSTS`,
  `WEATHER_SOURCE` (`demo` by default, `open_meteo` in production),
  `SQLITE_PATH`, `API_THROTTLE_RATE`, and `API_NUM_PROXIES` (proxies in front
  of Django, so the throttle reads the visitor from `X-Forwarded-For`).
  Settings refuse to start when `DJANGO_DEBUG` is false and `WEATHER_SOURCE`
  is `demo`, so a hosted build cannot serve demo weather.
- `python manage.py createcachetable` runs once on setup and on each deploy.
- Development: Vite dev server proxies `/api` to Django. No CORS setup.
- Production:
  - Frontend: Vercel builds `frontend/` (`npm run build`) and serves `dist`.
    `frontend/vercel.json` rewrites `/api/*` to the backend host, so the
    browser calls one origin and needs no CORS or backend address.
  - Backend: `deploy/docker-compose.yml` on a VPS. The `backend/Dockerfile`
    image runs gunicorn and creates the cache table on start; SQLite lives in
    a volume. The container listens on `127.0.0.1:8095` only. The host's nginx
    (`deploy/nginx/`) terminates HTTPS with a certbot certificate, so the VPS
    can keep serving its other sites on the same ports.
  - Requests reach Django through two proxies (Vercel, then nginx), hence
    `API_NUM_PROXIES=2`.
  - Hostnames: frontend `routecast.duckdns.org` (Vercel), backend
    `routecast-api.duckdns.org` (VPS).
- Local production check: after `npm run build`, Django also serves
  `frontend/dist` through WhiteNoise, so one process runs the whole app.

## Deliberately left out

| Not included | Reason |
|---|---|
| Saved trips, user accounts, database tables | Not a requirement |
| Background jobs, websockets, async views | At most three routing calls and one batched forecast call per request are fast enough |
| Redux or another global store | Three pieces of UI state |
| Component library | A form, cards and a slider |
| Generated API clients | Three endpoints; a typed file and shared samples are cheaper and clearer |
| Rest-stop scheduling | Future work (SPEC 12) |
