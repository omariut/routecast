# RouteCast

Weather-aware truck routing. RouteCast plans up to three truck routes between
two places and checks the forecast along each one at the time the truck will
actually be there. It rates the risk at every checkpoint, taking the load
weight into account, and recommends the safest practical route.

## What it does

- Takes an origin, destination, departure time and load weight.
- Gets up to three truck routes from TomTom.
- Places checkpoints every 10, 25 or 50 miles along each route and estimates
  the arrival time at each one.
- Fetches the hourly Open-Meteo forecast for wind, rain and snow at each
  arrival time.
- Rates each checkpoint from Low to No Travel. Heavy loads in high wind are
  rated more strictly.
- Ranks the routes by No Travel, Severe and High miles, then average risk,
  then travel time, and gives a one-sentence reason for the choice.
- Shows every route, checkpoint and summary on a map, with a corridor weather
  heatmap and a 0 to 48 hour slider.

## Stack

Django and Django REST Framework on the backend, and React, TypeScript, Vite
and MapLibre GL on the frontend. In production, Django serves the built
frontend from a single process.

## Documentation

| Document | Contents |
|---|---|
| [SPEC.md](SPEC.md) | Behaviour rules: risk bands, load rules, ranking, map and heatmap |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Layers, folder layout, API contract |
| [docs/MILESTONES.md](docs/MILESTONES.md) | Build order and acceptance checks |
| [PROGRESS.md](PROGRESS.md) | Current status and decisions |
| [docs/DEMO.md](docs/DEMO.md) | Product demo script |

## Reading the results

- Each checkpoint speaks for the stretch of road nearest to it. Mile totals,
  and sometimes the recommended route, can change with the sampling interval:
  10 miles gives the finest picture, 50 miles the quickest.
- Wind is rated on the higher of sustained wind and gusts. Both are shown.
- Arrival times assume continuous driving. Routes with more than 11 hours of
  driving are marked.
- Weather that is missing or unavailable is shown as Unknown, never as Low.

## Run locally

Requirements: Python 3.12+, Node.js 20+, a TomTom developer key (routing).
Open-Meteo needs no key.

```bash
# Backend
cd backend
python3.12 -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env            # add TOMTOM_API_KEY; WEATHER_SOURCE=demo for development
.venv/bin/python manage.py createcachetable
.venv/bin/python manage.py runserver 127.0.0.1:8000

# Frontend (second terminal)
cd frontend
npm install
npm run dev                     # http://localhost:5173, proxies /api to port 8000
```

If port 8000 is taken, run Django on another port and start Vite with
`API_PORT=<port> npm run dev`.

Production build, served by Django alone at one URL:

```bash
cd frontend && npm run build
cd ../backend && .venv/bin/python manage.py runserver   # serves frontend/dist and /api
```

Production settings require `DJANGO_SECRET_KEY`, `ALLOWED_HOSTS` and
`WEATHER_SOURCE=open_meteo`; the server refuses to start on demo weather when
`DJANGO_DEBUG` is false.

Checks: `bash scripts/check.sh` (backend tests, ruff, frontend type check,
oxlint, Vitest).

## Assumptions

- Wind is rated on the higher of sustained wind and gusts (`WIND_BASIS`).
  Both values are shown.
- Risk bands are as in [SPEC.md](SPEC.md) section 6. Loads over 30,000 lb in
  45-55 mph wind are No Travel; loads over 40,000 lb in 35-45 mph wind are Severe.
- No Travel miles rank ahead of the four route preferences (Severe miles,
  High miles, average risk, travel time).
- Average risk is rounded to one decimal, so travel time can break near ties.
- Each checkpoint speaks for the road nearest to it, so mile totals and the
  recommendation can change with the sampling interval.
- Unknown weather is never treated as Low.
- Driving is continuous. Routes with more than 11 hours of driving carry a notice.
- A tare weight of 33,000 lb is added to the load for routing only. The risk
  rules use the entered load.
- When the router offers fewer than three routes, alternatives may come from
  shortest-distance or no-motorway requests. Such a route is shown only if it
  is at most 25% slower than the fastest.
- Slider hour 0 is the departure time.
- Departure is entered in the browser's time zone.

## Limits

- Weather comes from Open-Meteo's free tier: 600 locations per minute and
  10,000 per day. A trip uses one location per 0.1° grid cell its checkpoints
  touch, plus up to 250 heatmap points. Measured:

  | Trip | 50 mi | 25 mi | 10 mi |
  |---|---|---|---|
  | Denver to Kansas City (2 routes, about 650 mi) | about 160 | about 185 | about 255 |
  | Los Angeles to New York (3 routes, about 3,000 mi) | about 375 | about 555 | about 1,085 |

  A request over the limit is not an error: weather is shown as Unknown with
  a "Weather data limit reached" warning, and the heatmap reports itself
  unavailable.
- Forecasts reach 16 days ahead. Arrival hours beyond that are Unknown.
- Place suggestions come from TomTom Search, or from Open-Meteo city-level
  geocoding when the TomTom key has no Search access.

## Hosting

The frontend is hosted on Vercel and the backend on a VPS (Docker, gunicorn,
nginx). Vercel forwards `/api/*` to the backend, so the browser talks to one
origin and provider keys stay on the server. Configuration is in
`frontend/vercel.json` and `deploy/`; the steps are in
`.claude/skills/deploy/SKILL.md`.

## Future work

- Mandatory rest stops (hours-of-service rules) in arrival times.
- Street-address suggestions once the TomTom key has Search access.
