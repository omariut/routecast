---
name: deploy
description: Publish the hosted version of the truck routing app.
disable-model-invocation: true
---

Hosting layout (docs/ARCHITECTURE.md, "Configuration and delivery"):

| Part | Host | Address |
|---|---|---|
| Frontend | Vercel, project root `frontend/` | https://routecast.duckdns.org |
| Backend | VPS `165.99.219.164` (`ssh root@…`), `/opt/routecast`, Docker on `127.0.0.1:8095` behind the host's nginx | https://routecast-api.duckdns.org |

Vercel rewrites `/api/*` to the backend (`frontend/vercel.json`), so the
browser only ever calls the frontend address.

The VPS also hosts other applications. Their nginx sites, containers and
certificates are not part of RouteCast: never stop, restart, edit or remove
them. Use `nginx -t && systemctl reload nginx`, never a restart.

Never deploy without being asked. Never print, log or commit `deploy/.env`
or any key.

## One-time setup

1. DuckDNS (duckdns.org):
   - `routecast-api` → the VPS IP.
   - `routecast` → Vercel's IP, `76.76.21.21`.
2. VPS:
   - `git clone git@github.com:omariut/routecast.git /opt/routecast`
   - Create `/opt/routecast/deploy/.env` from `deploy/.env.example`, mode 600.
     Fill in the TomTom key, a new `DJANGO_SECRET_KEY` and
     `WEATHER_SOURCE=open_meteo`.
   - Install the nginx site:
     ```bash
     cp deploy/nginx/routecast-api.duckdns.org.conf /etc/nginx/sites-enabled/
     nginx -t && systemctl reload nginx
     ```
   - Get the certificate:
     `certbot --nginx -d routecast-api.duckdns.org --non-interactive --agree-tos --register-unsafely-without-email`.
     Certbot adds the 443 block to the site file and renews it automatically.
3. Vercel (project `routecast`, linked at the repository root in `.vercel/`):
   - Root Directory is `frontend` (`vercel project update routecast
     --root-directory frontend`). The build also reads `contracts/`, so
     deploy from the repository root; `.vercelignore` uploads only
     `frontend/` and `contracts/`.
   - Domain: `vercel domains add routecast.duckdns.org routecast`.
   - No environment variables are needed: the frontend holds no keys.

## Deploy

Backend, on the VPS:

```bash
cd /opt/routecast && git pull
cd deploy && docker compose up -d --build
docker compose logs --tail=50 backend
```

The image creates the cache table on start. The SQLite cache is kept in the
`backend-data` volume.

Frontend, from the repository root: `npx vercel deploy --prod --yes`.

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

## Notes

- Production settings refuse to start on demo weather, so a container that
  keeps restarting usually means `WEATHER_SOURCE` or `DJANGO_SECRET_KEY` is
  missing from `deploy/.env`.
- Open-Meteo's free tier allows 600 locations per minute and 10,000 per day.
  A coast-to-coast trip at a 10-mile interval needs more than the per-minute
  limit, and then shows Unknown weather with a warning (README, "Limits").
