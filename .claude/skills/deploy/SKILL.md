---
name: deploy
description: Publish the hosted version of the truck routing app.
disable-model-invocation: true
---

Hosting layout (docs/ARCHITECTURE.md, "Configuration and delivery"):

| Part | Host | Address |
|---|---|---|
| Frontend | Vercel, project root `frontend/` | https://routecast.duckdns.org |
| Backend | VPS, `deploy/docker-compose.yml` (Django + gunicorn behind Caddy) | https://routecast-api.duckdns.org |

Vercel rewrites `/api/*` to the backend (`frontend/vercel.json`), so the
browser only ever calls the frontend address.

Never deploy without being asked. Never print, log or commit `deploy/.env`
or any key.

## One-time setup

1. DuckDNS (duckdns.org):
   - `routecast-api` → the VPS's public IP.
   - `routecast` → Vercel's IP, `76.76.21.21`.
2. VPS:
   - Install Docker with the Compose plugin.
   - Open ports 80 and 443 (TCP) and 443 (UDP).
   - Clone the repository.
   - `cp deploy/.env.example deploy/.env` and fill it in: the TomTom key, a
     new `DJANGO_SECRET_KEY`, and `WEATHER_SOURCE=open_meteo`.
3. Vercel:
   - Import the GitHub repository and set Root Directory to `frontend`.
     `vercel.json` sets the framework, build command and output.
   - Add the domain `routecast.duckdns.org` under Settings → Domains.
   - If Vercel asks to verify the domain with a TXT record, set it through
     DuckDNS's TXT update URL.
   - No environment variables are needed: the frontend holds no keys.

## Deploy

Backend, on the VPS:

```bash
cd routecast && git pull
cd deploy && docker compose up -d --build
docker compose logs --tail=50 backend
```

The image creates the cache table on start. Caddy obtains the HTTPS
certificate on first start, which needs DNS already pointing at the VPS.

Frontend: push to `main`, and Vercel builds and publishes it. To publish by
hand, run `vercel --prod` from `frontend/`.

## Confirm the live site

1. `curl -s "https://routecast-api.duckdns.org/api/places?q=Denver"` returns
   places.
2. `curl -s "https://routecast.duckdns.org/api/places?q=Denver"` returns the
   same through the Vercel rewrite.
3. Open https://routecast.duckdns.org and plan Denver, CO to Kansas City, MO
   at a 50-mile interval. Check:
   - routes, checkpoints and the heatmap appear;
   - there is no "Demo weather" notice;
   - checkpoint details show real wind, rain and snow values.
4. `docker compose logs backend` shows the requests. Throttling is per
   visitor: with `API_NUM_PROXIES=2` the visitor address comes from
   `X-Forwarded-For`.

## Notes

- Production settings refuse to start on demo weather, so a container that
  keeps restarting usually means `WEATHER_SOURCE` or `DJANGO_SECRET_KEY` is
  missing from `deploy/.env`.
- Open-Meteo's free tier allows 600 locations per minute and 10,000 per day.
  A coast-to-coast trip at a 10-mile interval needs more than the per-minute
  limit, and then shows Unknown weather with a warning (README, "Limits").
