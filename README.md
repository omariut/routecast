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

## Status

Under construction. See [PROGRESS.md](PROGRESS.md). The full list of
assumptions and future work will be added with the first release.
