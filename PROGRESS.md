# Progress

Updated by `/next-milestone`. The first unchecked item is the next one to build.

- [x] 1. Rating and recommendation logic
- [x] 2. Routes, checkpoints, arrival times
- [x] 3. Weather
- [x] 4. Trip endpoint and API contract
- [x] 5. Map, route cards and production build
- [x] 6. Heatmap and slider
- [x] 7. Finish

## Notes

Decisions, deviations and open questions go here, newest first, with the milestone number.

### Milestone 7 (finish): evidence and notes

- **Live trip on real weather** through the production stack (gunicorn,
  `DJANGO_DEBUG=false`, `WEATHER_SOURCE=open_meteo`).
  - Trip: Denver to Kansas City, 42,000 lb, 25-mile interval, 2026-12-09.
  - Result: three routes, every checkpoint with sustained wind, gust, rain and
    snow (all Low on a calm night), no unknown miles.
  - Heatmap: 136 points at 0.5°, 49 hours, no demo notice.
  - Route C (39% slower) came from TomTom's default request, which SPEC 2
    never drops.
- **Production refuses demo weather:** `DJANGO_DEBUG=false` with
  `WEATHER_SOURCE=demo` raises `ImproperlyConfigured`.
- **Open-Meteo re-checked live (2026-12-08).**
  - Units and the explicit window are unchanged.
  - New: an `end_hour` past the 16-day forecast range rejects the whole request
    (HTTP 400) instead of returning nulls. The provider now caps the window at
    23:00 GMT on today + 15 days. Later hours have no row and are UNKNOWN,
    which is SPEC 5's rule; without the cap they would have failed every
    checkpoint.
  - The recorded forecast fixture (2026-12-07) is a live response.
- **Weather quota, measured and settled.** Free tier: 600 locations per minute,
  10,000 per day. Counts are locations per trip, plan plus heatmap:

  | Trip | 50 mi | 25 mi | 10 mi |
  |---|---|---|---|
  | Denver to Kansas City | 157 | 183 | 255 |
  | Los Angeles to New York | 375 | 555 | 1,085 |

  - Decision: keep the SPEC rules and document the limit in the README. A
    coast-to-coast trip at 10 miles exceeds the per-minute limit on its own
    and shows Unknown with the "limit reached" warning.
  - Heatmap spacing on long trips is accepted (1.0° for Los Angeles to New York).
- **Drawn geometry simplified** for presentation only (Douglas-Peucker,
  `DRAWN_GEOMETRY_TOLERANCE_MILES = 0.005`, about 8 m).
  - Los Angeles to New York plan: about 2.7 MB to about 0.46 MB.
  - Denver to Kansas City at 25 miles: 98 KB.
  - Calculations use the full geometry.
- **Hosting.** The frontend is on Vercel (`routecast.duckdns.org`) and the
  backend on a VPS with Docker and gunicorn behind the host's nginx
  (`routecast-api.duckdns.org`). Caddy was planned, but the VPS's nginx
  already serves other sites on ports 80 and 443, so the backend uses an
  nginx site file and a certbot certificate, as those sites do. Vercel rewrites `/api/*`, so the browser
  stays on one origin. ARCHITECTURE "Configuration and delivery" is updated.
  - Added: `gunicorn`, `backend/Dockerfile`, `deploy/` and
    `frontend/vercel.json`.
  - `API_NUM_PROXIES` lets the throttle read the visitor through both proxies.
  - Steps are in `.claude/skills/deploy/SKILL.md`. Not deployed.
  - The Docker image was not built locally (no Docker daemon on the
    development machine); the same commands were run under gunicorn directly.
- **Spec review fixes.**
  - The near-duplicate check now widens its index lookup with latitude, so
    points up to 0.5 mile east or west are found north of about 44°N. A test
    at 47°N failed before the fix.
  - Route cards show any unknown or level miles; values under 0.5 mile read
    "<1 mi". SPEC 8's warning was hidden below 0.5 mile.
- **Fresh copy run from the README alone:** backend installed and tested,
  frontend built, and Django served the app. Place search needs the TomTom
  key, which the README lists as required.
- **Known and accepted.**
  - The form limits (80,000 lb, intervals) and the slider maximum (48) are
    repeated in the frontend for input controls. The backend validates
    independently.
  - A forecast cached just before midnight GMT can leave the newly added hours
    Unknown for up to 60 minutes.
- **Deployed (2026-12-09).**
  - Frontend: https://routecast.duckdns.org (Vercel).
  - Backend: https://routecast-api.duckdns.org (VPS, nginx with a certbot
    certificate).
  - Live check through the public URL: Denver to Kansas City, 42,000 lb,
    50-mile interval, real weather. Two routes with the fewer-routes notice,
    real wind values (gust 24.4 mph at mile 150), heatmap of 130 points over
    49 hours, no demo notice.
  - The same trip was planned in the browser UI: routes, checkpoints,
    recommendation, heatmap and slider all appear.
- **Not yet verified:** that throttling identifies visitors individually
  through the Vercel and nginx proxies (`API_NUM_PROXIES=2`).
- **Still to do.** Capture the screenshots listed under milestones 5-6 and
  record the demo.

### Milestones 5-6 (frontend): evidence and notes

- Type check (strict), oxlint, 11 Vitest tests (formatting, levels, contract
  against `contracts/`) and `scripts/check.sh` pass.
- Production build served by Django alone: `/` returns the app, `/assets/*`
  the bundle, `/api/*` the API, from one process (checked with curl on
  127.0.0.1:8010).
- Real trip checked in the browser (Denver to Chicago, 42,000 lb, 50-mile
  interval, demo weather): three routes coloured by segment, checkpoints,
  recommendation and reason, notices, route cards with road strips,
  checkpoint popover and list, legend, attribution, heatmap and slider.
- Dragging the slider from 0 to +24 h made no `/api/` request (browser network
  log) and the heatmap and truck markers changed. Slider updates go through
  `setPaintProperty`/`setFilter`/`setData` only; no source or layer is created
  after the map loads.
- Not yet captured: screenshots of the error, loading and "heatmap
  unavailable" states, and the narrow-screen layout.
- MapLibre 6 locates its worker next to its own module, which breaks after
  bundling; the bundled worker URL is set explicitly with `setWorkerUrl`.
- Port 8000 is used by Docker on the development machine; the Vite proxy
  reads `API_PORT` (default 8000).
- Bundle is about 1.4 MB (390 KB gzipped), mostly MapLibre; code splitting is
  a possible later improvement.

### Milestones 1-4 (backend): decisions to confirm

Built and verified: 157 backend tests, `scripts/check.sh` passing, live smoke
test with real TomTom routes and demo weather (Denver to Kansas City; Los
Angeles to New York). An independent review against SPEC.md found the rules
correct; its correctness gap (cached weather surviving a failed request) is fixed.

Live findings:
- TomTom truck routing accepts `routeType=shortest` and `avoid=motorways`.
  Denver to Kansas City: default request 2 routes; `shortest` added 0
  (near-duplicates); `avoid=motorways` added 0 (13.6 h against 8.1 h, over the
  25% limit). Result: 2 routes with the "fewer routes" notice.
- Open-Meteo: `snowfall` is reported in inches with `precipitation_unit=inch`;
  `start_hour`/`end_hour` work and the end hour is inclusive; several
  coordinates return a list in request order.
- The TomTom key is not entitled to the Search API (HTTP 403 on every Search
  endpoint). Enable "Search API" for the key in the TomTom developer portal to
  get street-address suggestions.

Choices made where SPEC.md was silent (confirm or change):
1. **Geocoding fallback.** If TomTom Search answers 403, place suggestions come
   from Open-Meteo geocoding (city level, no key). Not in SPEC 2.
2. **Departure grace.** A departure up to 5 minutes in the past is accepted
   (`DEPARTURE_GRACE_SECONDS`); `departAt` is then left out so TomTom routes
   from now. SPEC 1 says "not in the past".
3. **Same place.** Origin and destination closer than 0.5 mile are rejected
   (`SAME_PLACE_MILES`).
4. **Mile totals in the ranking** are compared at 0.1 mile
   (`MILES_RANK_PRECISION`) so floating-point noise never decides. SPEC 8
   rounds only the average.
5. **Failed fallback request.** If the `shortest` or `avoid=motorways` request
   fails, the default routes are still shown (with the fewer-routes notice);
   only a failed default request is an error.
6. **All-unknown route** ranks last on the average-risk key (unknown is never Low).
7. **Lint tool.** The frontend uses oxlint (the Vite template's linter) instead of ESLint.

### Build started

- Building began on request with the four details below (near-duplicate rule,
  lattice steps, notice shape, strict 11 h) accepted as written.
- No commits are made until asked; the per-milestone commit step is skipped.
- UI design system written into the map-ui skill (tokens, type, layout, road
  strip). The contract gains `truck_miles` (49 per route) for the road strip.

### Open items

- **Weather quota:** settled in milestone 7 (documented limit, no rule change).
- **Heatmap spacing on long trips:** accepted.
- **Confirm the four details** at the end of the first round of decisions below.

### Before milestone 1: third round of decisions

1. **Slow fallback routes (SPEC 2).** A route from the `routeType=shortest` or
   `avoid=motorways` fallback is dropped when it is more than 25% slower than
   the fastest route (`FALLBACK_MAX_SLOWDOWN_FRACTION = 0.25`). TomTom's own
   alternatives from the default request are never dropped for being slow.
2. **Base map (SPEC 9).** OpenFreeMap vector tiles: no key, no quota. The rule
   that no key reaches the browser stays unchanged.

### Before milestone 1: second round of decisions

1. **Cache (ARCHITECTURE).** `DatabaseCache` on the SQLite database, shared by
   all server processes; `createcachetable` on setup and deploy.
2. **Demo weather (SPEC 5).** Development uses a deterministic, clearly
   labelled demo weather source (`WEATHER_SOURCE=demo`). Real Open-Meteo data
   is switched on in milestone 7, right before deployment. Production settings
   refuse to start on demo weather. Quota exhaustion (HTTP 429) shows a warning.
3. **GitHub.** Private repository github.com/omariut/routecast created and set
   as `origin`. Nothing committed yet.
4. **Weather failure (SPEC 5, 10).** Any whole-request weather failure, not
   only rate limiting, gives Unknown checkpoints, a warning and an unavailable
   heatmap. A single missing value is Unknown for that point without a retry.
5. **Departure time zone (SPEC 1).** Entered in the browser's time zone, with
   the zone label shown on the field.
6. **Route cache** raised from 15 to 60 minutes, matching the forecast cache.
7. **Attribution (SPEC 9).** "Routes © TomTom" added next to the Open-Meteo credit.
8. **Setup instructions.** `SETUP.md` stays local. The README gets a "Run
   locally" section in milestone 5. `CLAUDE.md` and `.claude/` stay in the repository.

### Before milestone 1: first round of decisions

No code, tests or contracts existed yet, so these changes are in SPEC.md,
docs/ARCHITECTURE.md, docs/MILESTONES.md, README.md and the map-ui skill only.

1. **Weather window (SPEC 5).** Every Open-Meteo request names its window
   explicitly with `start_hour` and `end_hour`: departure rounded down to the
   hour, to the latest route arrival + 48 h rounded up. The provider's default
   range is never used. The plan and heatmap share the window, so they share
   cache entries. Hours beyond the provider's forecast range are UNKNOWN.
2. **Segments (SPEC 7).** Each checkpoint owns the road nearest to it; the
   route is split at midpoints between consecutive checkpoints and the segment
   takes that checkpoint's level. The worse-of-two-ends rule is removed. The
   README notes that results vary with the interval.
3. **Wind basis (SPEC 5, 6).** `WIND_BASIS = "gust"` (higher of sustained and
   gust); the alternative is `"sustained"`. Both values are returned and displayed.
4. **Heatmap area (SPEC 10).** Lattice points within 50 miles of any route,
   at most 250 points. The request body is the trip inputs, and the server
   reuses the cached routes.
5. **Route options (SPEC 2).** If fewer than 3 distinct routes: retry with
   `routeType=shortest`, then `avoid=motorways`; drop near-duplicates; show a
   notice if still fewer than 3. Live verification of both parameters with
   `travelMode=truck` is a milestone 2 "done when" item.
6. **Continuous driving notice (SPEC 4).** Shown on any route with driving
   time over 11 hours.
7. **Forecast cache and rate limiting (SPEC 5, 10).** Forecasts cached 60
   minutes. On HTTP 429: no retry, checkpoints UNKNOWN with a notice, heatmap
   `status: "unavailable"`, never an error page.
8. **Ranking key (SPEC 8).** Removed "has NO_TRAVEL miles"; NO_TRAVEL miles
   alone is the first key.
9. **Attribution (SPEC 9).** "Weather data by Open-Meteo.com" on the map, linked.
10. **SETUP.md** added to `.gitignore` and removed from the README's document list.

Details chosen while writing these into SPEC.md (confirm or change):

- Near-duplicate: at least 90% of a candidate's length within 0.5 mile of a
  kept route (`DUPLICATE_OVERLAP_FRACTION`, `DUPLICATE_PROXIMITY_MILES`).
- Lattice spacing: the finest of 0.2, 0.5, 1.0 and 2.0 degrees that stays at
  or under 250 points. Each step is a multiple of the 0.1 degree forecast grid,
  so heatmap points share cached forecasts with checkpoints.
- Notices travel in one `notices` list in the plan response
  (`fewer_routes`, `continuous_driving` with `route_id`, `weather_unavailable`),
  with the message written by the backend.
- "Exceeds 11 hours" is strict: exactly 11 h shows no notice.
