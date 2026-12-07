# SPEC: RouteCast, Weather-Aware Truck Routing

Single source of truth for behaviour. If code and this file disagree, this file wins.
If something is not covered here, stop and ask; do not invent a rule.

Priorities, in order: correct routing, weather, risk and recommendation logic;
a smooth, clear map and heatmap; maintainable code; concise documentation.
Correctness and clarity come before extra features. Section 13 lists the requirements.

## 1. Inputs

| Field | Rule |
|---|---|
| Origin, destination | Free text, chosen from geocoding suggestions. Must resolve to two different places. |
| Departure date/time | Entered in the browser's time zone; the field shows that zone's label (for example "CET, UTC+1"). Sent to the server as UTC. Not in the past. At most 10 days ahead. |
| Load weight | Pounds, 0 to 80,000 inclusive. |
| Sampling interval | 10, 25 or 50 miles. Default 50. One parameter end to end. |

Invalid input returns a clear, field-specific message. Nothing is calculated.

## 2. Routes

- Provider: TomTom Routing API, classic `routing/1/calculateRoute` endpoint
  (not the Orbis endpoint, which has no truck mode).
- Every request: `travelMode=truck`, `departAt=<departure>`, `maxAlternatives=2`.
- Vehicle weight sent to the router = load + 33,000 lb assumed tare, capped at
  80,000 lb, converted to kg. The risk rules use the entered load only.
- Collecting three options, at most three router requests, stopping as soon as
  three distinct routes are kept:
  1. Default request.
  2. If fewer than 3 distinct routes: the same request with `routeType=shortest`.
  3. If still fewer than 3: the same request with `avoid=motorways`.
- Near-duplicates are dropped. A candidate is a near-duplicate of a kept route
  when at least 90% of its length lies within 0.5 mile of that route
  (`DUPLICATE_OVERLAP_FRACTION`, `DUPLICATE_PROXIMITY_MILES`).
- A route from a fallback request (2 or 3) is dropped when its duration is
  more than 25% longer than the fastest route found
  (`FALLBACK_MAX_SLOWDOWN_FRACTION`). Routes from the default request are never
  dropped for being slow.
- Routes are labelled A, B, C in the order they were kept.
- Fewer than 3 after all requests: show what exists with the notice
  "Only N distinct routes were found for this trip." Never fabricate a route.
- None returned or provider error: clear message, no partial result.
- Geocoding: TomTom Search, called from the backend.

## 3. Checkpoints

- Measured along the route geometry (cumulative great-circle distance between
  consecutive geometry points), not straight-line from origin.
- One at mile 0, one at every multiple of the interval, one at the destination.
- If the destination is within 0.1 mile of the last multiple, do not add a duplicate.
- A route shorter than the interval has exactly two checkpoints.
- Each checkpoint has: index, latitude, longitude, miles from origin.

## 4. Arrival time (ETA)

- ETA = departure + the router's travel time to that checkpoint, interpolated
  along the route. If the router gives no intermediate timing, scale total
  duration by distance fraction.
- Continuous driving. No rest stops (see section 12).
- When a route's driving time exceeds 11 hours (`CONTINUOUS_DRIVING_NOTICE_SECONDS`),
  that route carries the notice "Driving time exceeds 11 hours. Arrival times
  assume continuous driving with no rest stops."
- Store and compute in UTC. Display in the browser's time zone, labelled.

## 5. Weather

- Source, chosen by the `WEATHER_SOURCE` setting:
  - `demo` (development default): generated sample weather. Deterministic for
    a given place and hour, varied enough that a typical trip shows several
    levels, and changing over the 48 hours so the slider shows movement. Every
    plan and heatmap response carries the notice "Demo weather: generated
    sample data, not a real forecast.", shown at all times while results are visible.
  - `open_meteo`: the real forecast, as described in the rest of this section.
    Switched on before deployment; the hosted application never runs on demo data.
  Both sources go through the same rating, segment and ranking code.
- Provider: Open-Meteo forecast API, hourly data.
- Variables: `wind_speed_10m`, `wind_gusts_10m`, `rain`, `showers`, `snowfall`.
- Request `wind_speed_unit=mph`, `precipitation_unit=inch`, `timezone=GMT`.
  Verify at build time that snowfall comes back in inches; convert if it does not.
- Window: every request names the window explicitly with `start_hour` and
  `end_hour`, never the provider's default range. Start = departure, rounded
  down to the hour. End = latest arrival of all kept routes + 48 hours, rounded
  up to the hour. The trip plan and the heatmap use the same window.
  Hours beyond the provider's forecast range are UNKNOWN.
- Derived values per point:
  - sustained = `wind_speed_10m`, gust = `wind_gusts_10m`, mph
  - rated wind depends on `WIND_BASIS`: `"gust"` (default) = max(sustained, gust);
    `"sustained"` = sustained
  - rain = rain + showers, inches per hour
  - snow = snowfall, inches per hour
- Hour selection: Open-Meteo hourly gusts and precipitation describe the
  preceding hour. For an ETA of 14:20 use the 15:00 row. For an ETA exactly on
  the hour use that hour's row.
- Batch coordinates into as few requests as possible. Snap coordinates to a
  0.1 degree grid for caching and de-duplicate across routes. Forecasts are
  cached for 60 minutes.
- Missing value or ETA outside the window: that point is UNKNOWN.
  UNKNOWN is never treated as LOW.
- Whole weather request fails, after one retry for errors and with no retry
  for rate limiting (HTTP 429, which includes the daily quota): trip
  checkpoints are UNKNOWN, the plan carries a warning, and the heatmap
  reports itself unavailable. Neither is an error page. Warnings:
  - rate limited: "Weather data limit reached. Weather is shown as Unknown; try again later."
  - any other failure: "Weather data is temporarily unavailable. Weather is shown as Unknown."

## 6. Checkpoint rating

Levels and values: LOW 0, MODERATE 1, HIGH 2, SEVERE 3, NO_TRAVEL 4. Plus UNKNOWN.

| Level | Wind mph | Rain in/hr | Snow in/hr |
|---|---|---|---|
| LOW | w < 25 | r < 0.10 | s < 0.5 |
| MODERATE | 25 <= w < 35 | 0.10 <= r < 0.25 | 0.5 <= s < 1.0 |
| HIGH | 35 <= w < 45 | 0.25 <= r < 0.50 | 1.0 <= s < 2.0 |
| SEVERE | 45 <= w < 55 | 0.50 <= r <= 1.00 | 2.0 <= s <= 3.0 |
| NO_TRAVEL | w >= 55 | r > 1.00 | s > 3.0 |

`w` is the rated wind from section 5.

Load rules, applied to the wind level only, strict "greater than":

- 45 <= w < 55 and load > 30,000 lb: NO_TRAVEL
- 35 <= w < 45 and load > 40,000 lb: SEVERE

Checkpoint level = worst of (wind level after load rules, rain level, snow level).
Keep the driving condition and a human-readable reason, for example
"Severe: gusts 41 mph with 42,000 lb load".
If any value the rating needs is missing the checkpoint is UNKNOWN.
Sustained wind and gust are both returned and displayed, whichever basis is rated.

## 7. Segments and route summary

- Each checkpoint owns the stretch of road nearest to it. The route is split
  at the midpoint between each pair of consecutive checkpoints: the first
  checkpoint owns from mile 0, the last owns to the destination.
- Segment level = the level of the checkpoint that owns it. An UNKNOWN
  checkpoint gives an UNKNOWN segment.
- Results depend on the sampling interval, because each checkpoint speaks for
  more road at a wider interval.
- Route summary:
  - distance (miles), duration, arrival time
  - miles at each level, and unknown miles (together they equal the distance)
  - average risk = sum(segment miles x level value) / known miles
    (UNKNOWN segments excluded from both). If there are no known miles, average is null.
  - worst checkpoint and its reason

## 8. Recommendation

Sort routes ascending by this key; the first is recommended:

1. NO_TRAVEL miles
2. SEVERE miles
3. HIGH miles
4. average risk rounded to 1 decimal (constant `AVG_RISK_PRECISION = 1`)
5. duration
6. provider order (A before B before C)

- If every route has NO_TRAVEL miles: status is "do not depart at this time".
  The first route by the key is shown as "least bad", not as recommended.
- A route with unknown miles is still ranked, with a visible warning.
- Always produce a one-sentence reason from the step that decided it, for example
  "No Severe miles (Route A has 25); 25 minutes faster than Route C."

## 9. Map

- All routes drawn, coloured segment by segment: five level colours plus grey
  for UNKNOWN. Recommended route visually emphasised.
- Checkpoint markers. Selecting one shows ETA, sustained wind, gust, rain,
  snow, level, reason.
- One summary card per route (section 7 fields). Selecting a card focuses that route.
- Legend for the colours. Interval selector (10 / 25 / 50).
- Notices from sections 2, 4 and 5 shown with the results, each next to the
  route it concerns where it concerns one route.
- Base map: OpenFreeMap vector tiles (no key).
- Attribution on the map: "Routes © TomTom", "Weather data by Open-Meteo.com"
  (linked to https://open-meteo.com/), and the base map's OpenFreeMap and
  OpenStreetMap credits.
- Loading and error states for every request.

## 10. Heatmap

- Shows the section 6 level (including load rules) at each grid point, same colours.
- Request: the trip inputs (origin, destination, departure, load). The server
  reuses the cached routes for those inputs, fetching them as in section 2
  only if they are no longer cached.
- Area: points of a fixed global lattice that lie within 50 miles of any route
  (`HEATMAP_CORRIDOR_MILES`). Lattice spacing is the finest of 0.2, 0.5, 1.0
  and 2.0 degrees (`HEATMAP_LATTICE_STEPS_DEGREES`) that keeps the grid at or
  below 250 points (`HEATMAP_MAX_POINTS`). Lattice points are whole multiples
  of the spacing, so the same place always gives the same point.
- Slider: integer hours 0 to 48. Hour 0 = departure time. The slider changes
  the heatmap view and truck markers only; it never changes any calculation.
- All 49 hours are loaded once per trip. Moving the slider makes no network
  request and must feel instant.
- A truck marker on each route shows its position at the slider hour (at the
  destination once arrived).
- If the weather request fails (section 5) the heatmap shows "Heatmap
  temporarily unavailable"; routes, cards and truck markers still work.

## 11. Required tests

Pure logic, no network:

- Every boundary: wind 24.9/25/34.9/35/44.9/45/54.9/55; rain 0.09/0.10/0.25/0.50/1.00/1.01;
  snow 0.49/0.5/1.0/2.0/3.0/3.01.
- Load rules at 30,000 / 30,001 and 40,000 / 40,001 lb in each wind band.
- Wind basis: sustained 30, gust 40 is HIGH with `"gust"` and MODERATE with `"sustained"`.
- Worst-of-three combination; UNKNOWN handling.
- Checkpoint placement: exact multiple, short final segment, route shorter than interval.
- Hour selection: 14:20 uses 15:00; 14:00 uses 14:00.
- Weather window: start rounded down from departure, end rounded up from the
  latest arrival + 48 h.
- Segment ownership: checkpoints at miles 0, 50, 100, 120 own 0-25, 25-75,
  75-110, 110-120; the level miles plus unknown miles equal the distance.
- Average risk including UNKNOWN exclusion.
- Route options: near-duplicate dropped; fallback requests stop at 3 routes;
  fallback route at exactly 25% slower kept, just over 25% dropped; a slow
  default alternative kept; fewer than 3 produces the notice.
- Continuous driving notice at 11 h exactly (none) and 11 h + 1 s (shown).
- Heatmap grid: lattice points only, within the corridor, never above 250 points,
  coarser spacing chosen for a long trip.
- Recommendation fixture (500 miles, 25-mile interval):

  | Route | Severe mi | High mi | Avg | Duration | Expected |
  |---|---|---|---|---|---|
  | A | 25 | 0 | 0.4 | 8h10 | 3rd |
  | B | 0 | 75 | 0.6 | 8h40 | 1st |
  | C | 0 | 75 | 0.6 | 9h05 | 2nd |

- Averages 0.612 vs 0.608 tie after rounding, so duration decides.
- All clear: fastest wins. All NO_TRAVEL: "do not depart".

- Demo weather: same place and hour give the same values; a fixed sample trip
  shows at least three different levels; values change across the 48 hours.

Provider calls are tested with recorded sample responses, not live calls,
including a rate-limited weather response and a failed one.

## 12. Assumptions to state in the README

- Wind is rated on the higher of sustained wind and gusts (`WIND_BASIS`);
  both values are shown.
- Band boundaries as in section 6.
- NO_TRAVEL ranks ahead of the four stated route preferences.
- Average risk rounded to 1 decimal so travel time can break ties.
- Each checkpoint speaks for the road nearest to it, so mile totals and the
  recommendation can change with the sampling interval.
- UNKNOWN is never LOW.
- Continuous driving; mandatory rest stops are future work. Routes over
  11 hours of driving carry a notice.
- Assumed tare weight of 33,000 lb for routing only.
- Alternative routes may come from shortest-distance or no-motorway requests
  when the router offers fewer than three; such a route is shown only if it
  is at most 25% slower than the fastest.
- Slider hour 0 is departure time.
- Departure is entered in the browser's time zone.

## 13. Requirements checklist

- [ ] Inputs: origin, destination, departure date/time, load weight
- [ ] 3 route options from a routing API
- [ ] Weather sampled every 10 / 25 / 50 miles at the truck's ETA
- [ ] Risk from the table and load rules
- [ ] Recommendation balancing risk and travel time
- [ ] Routes, checkpoints, risk levels, ETAs, route summaries on a map
- [ ] Heatmap along the corridor with 0-48 hour slider
- [ ] React + Django
- [ ] Source repository, hosted application, 5-10 minute product demo
