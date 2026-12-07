# Milestones

Build in this order. Each milestone ends with its "done when" list proven by
command output or a screenshot, a reviewer pass, an updated `PROGRESS.md`, and
one commit.

The order puts the risk logic first because it carries the most weight and is
the easiest to prove with tests. Two delivery risks are dealt with early
instead of at the end: the API contract is fixed in milestone 4, and the
single-process production build is proven in milestone 5.

## 1. Rating and recommendation logic

SPEC sections 6, 7, 8, 11.

- Set up the Django project, pytest and ruff. Update `scripts/check.sh` if needed.
- `trips/domain/`: `levels.py`, `thresholds.py`, `types.py`, `rating.py`,
  `segments.py`, `recommendation.py`, as laid out in `docs/ARCHITECTURE.md`.
- Pure functions: classify wind, rain and snow; apply load rules; checkpoint
  level with reason; segment levels; route summary; ranking with reason sentence.
- Input is plain data (made-up weather). No network, no database.
- `tests/test_architecture.py`: fails if `domain/` imports anything outside
  the standard library.

Done when:
- Every SPEC section 11 test for sections 6, 7 and 8 exists and passes.
- `bash scripts/check.sh` passes, including `ruff format --check`.

## 2. Routes, checkpoints, arrival times

SPEC sections 1, 2, 3, 4.

- Input validation (SPEC 1) in `api/serializers.py`.
- TomTom geocoding and truck routing clients (backend only), shared `httpx`
  client with timeouts and one retry.
- Build the route's cumulative time profile from the router's own timing
  along the route where the response provides it; fall back to distance
  fraction only when it does not (SPEC 4).
- Route options (SPEC 2): fallback requests with `routeType=shortest`, then
  `avoid=motorways`; near-duplicate removal; slow-fallback removal;
  `fewer_routes` notice.
- Checkpoint placement for any interval; ETA for each checkpoint.
- Continuous driving notice above 11 hours (SPEC 4).

Done when:
- Placement and ETA tests pass, including the short final segment and the
  route shorter than the interval.
- Route option tests pass: near-duplicate dropped, fallbacks stop at 3 routes,
  fallback routes more than 25% slower dropped, notice when fewer than 3.
- A test confirms the router receives load + tare, capped, in kg.
- Provider clients are tested against recorded responses in `tests/fixtures/`.
- Live check: a real truck request with `routeType=shortest` and one with
  `avoid=motorways` are both accepted by the classic endpoint; show the
  output, and record in `PROGRESS.md` how many distinct routes each step added.

## 3. Weather

SPEC section 5.

Development runs on demo weather. The real client is built and tested here
against sample responses, and switched on in milestone 7.

- Demo weather source (`providers/demo_weather.py`) and the `WEATHER_SOURCE`
  switch, defaulting to `demo`; `demo_weather` notice.
- Open-Meteo client: batching, grid snapping, de-duplication across routes,
  60-minute caching, units, hour selection.
- Explicit window on every request: `start_hour` = departure rounded down,
  `end_hour` = latest arrival + 48 h rounded up.
- Sustained and gust both parsed; rated wind follows `WIND_BASIS`.
- Whole-request failure: retry once, then `ProviderError`. HTTP 429: no retry,
  raise `RateLimited`.

Done when:
- Hour-selection, window, wind basis, UNKNOWN and demo weather tests pass.
- Sample Open-Meteo responses (success, 429, server error) are checked by
  parser and failure tests. Samples follow the documented response format and
  are replaced by recorded live responses in milestone 7.

## 4. Trip endpoint and API contract

SPEC sections 1 to 8 joined; `docs/ARCHITECTURE.md` "API contract".

- `POST /api/trips/plan` and `GET /api/places`: thin views, presenters, one
  error handler, per-client throttling.
- One request with origin, destination, departure, load and interval returns
  all routes with checkpoints (sustained and gust), midpoint-owned segments,
  summaries, truck positions, notices, and the recommendation.
- Failed or rate-limited weather: every checkpoint UNKNOWN, `weather_unavailable`
  warning, HTTP 200.
- `DatabaseCache` configured; `createcachetable` documented.
- `contracts/`: one sample of each response and of the error shape. API tests
  assert against them.

Done when:
- An end-to-end test with recorded provider responses passes.
- Error tests cover `invalid_input`, `no_route` and `provider_unavailable`.
- Rate-limited and failed-weather end-to-end tests return a plan with the
  right warning, not an error.
- Changing only the interval makes no new routing call (cache test).
- A live request (real routes, demo weather) returns a full result; show a trimmed sample.

## 5. Map, route cards and production build

SPEC section 9. Use the `map-ui` skill.

- Vite, TypeScript strict, ESLint, Prettier, Vitest. Dev server proxies `/api`.
- `src/api/types.ts` checked against `contracts/` in a Vitest test.
- Trip form with suggestions and validation messages; the departure field
  shows the browser's time zone label.
- Routes coloured by segment, checkpoints with details (sustained wind and
  gust), route cards, recommended route emphasised, legend, notices and
  warnings (including the always-visible demo weather notice), loading and
  error states.
- OpenFreeMap base map (no key).
- Map attribution: "Routes © TomTom", "Weather data by Open-Meteo.com",
  OpenFreeMap and OpenStreetMap.
- README "Run locally" section: environment variables, `createcachetable`,
  backend and frontend dev servers, production build. Kept current from here on.
- Interval selector (10 / 25 / 50) wired to the endpoint.
- Django serves `frontend/dist` through WhiteNoise.

Done when:
- A screenshot of a real trip shows all of the above.
- Type check, lint and Vitest pass.
- `npm run build` followed by the Django server alone serves the working app
  at one URL; show the evidence.

## 6. Heatmap and slider

SPEC section 10. Use the `map-ui` skill.

- `POST /api/heatmap` takes the trip inputs, reuses the cached routes and the
  plan's forecast window, and returns the corridor grid (lattice points within
  50 miles of any route, at most 250) with levels for hours 0 to 48 in one response.
- Failed or rate-limited weather returns `status: "unavailable"` with HTTP 200.
- Heatmap layer, hour slider, truck markers, unavailable message.

Done when:
- Moving the slider triggers no network request (show the evidence).
- Moving the slider does not recreate any map source or layer (show the evidence).
- Screenshots at two different hours show the heatmap and truck markers changing.
- A long trip (over 1,500 miles) stays within 250 points and renders.
- A heatmap request right after a plan makes no routing call (cache test).
- With weather failing, the map still shows routes and trucks, the warning
  and the heatmap message; show a screenshot.

## 7. Finish

SPEC sections 12, 13.

- Switch to real weather (`WEATHER_SOURCE=open_meteo`):
  - confirm the snowfall unit and the `start_hour`/`end_hour` parameters
    against a live response; record the findings in a code comment
  - replace the sample Open-Meteo responses with recorded live ones
  - measure locations used per trip (short and long trip, 10-mile interval)
    against the daily quota; record the numbers in `PROGRESS.md` and settle
    the open quota and heatmap-spacing items listed there
- Apply the planned improvements listed in `PROGRESS.md` that are marked for
  this milestone.
- Run the full SPEC section 13 checklist and fix any gap.
- README: what it does, how to run it, the assumptions in SPEC section 12,
  future work (rest stops).
- Prepare hosting configuration (including `createcachetable` and
  `WEATHER_SOURCE=open_meteo`) and write the steps into
  `.claude/skills/deploy/SKILL.md`. Do not deploy without being asked.
- Write `docs/DEMO.md`: a 5 to 10 minute product demo script.

Done when:
- One live trip with real weather returns wind, rain and snow at its
  checkpoints and a heatmap; show the output.
- The production configuration cannot start on demo weather (show the check).
- Every box in SPEC section 13 that can be checked from the code is checked.
- A fresh clone can be run by following the README alone.
