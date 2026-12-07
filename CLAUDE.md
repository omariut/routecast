# RouteCast: Weather-Aware Truck Routing

Plans truck routes, rates forecast weather risk along each one at the truck's
arrival time, and recommends the safest practical route. Correctness and
clarity over extra features.

Keep all code, comments, commit messages and documents professional and
product-focused. Describe the system and its decisions; never refer to who
asked for it or why it was built.

## Where things are decided

- `SPEC.md`: every behaviour rule. Follow it exactly. If it is silent or seems
  wrong, stop and ask instead of choosing.
- `docs/ARCHITECTURE.md`: technology, folder layout, layer boundaries, API
  contract. Read it before creating or moving files. Follow it; propose a
  change to the document before deviating from it.
- `docs/MILESTONES.md`: build order and the "done when" checks for each step.
- `PROGRESS.md`: what is finished. Update it when a milestone is done.

Work on one milestone at a time, in order. Start the next one only when asked
or when running `/build-all`.

## Commands

- All checks: `bash scripts/check.sh` (runs on every stop; keep it passing and
  keep it up to date if commands change)
- Backend tests: `cd backend && python -m pytest -q`
- Backend lint and format: `cd backend && ruff check . && ruff format .`
- Frontend type check: `cd frontend && npm run typecheck`
- Frontend lint and tests: `cd frontend && npm run lint && npm test`
- Backend dev server: `cd backend && python manage.py runserver`
- Frontend dev server: `cd frontend && npm run dev`

## Rules that apply to every task

- Dependencies point one way: `api -> services -> domain`, `services -> providers`.
  `trips/domain/` imports only the standard library.
- Every threshold and tunable number is defined once, in
  `trips/domain/thresholds.py`. No bare rule numbers anywhere else.
- The frontend never computes a risk level, ranking or ETA. It displays what
  the backend returns.
- Units are in names (`distance_miles`, `wind_mph`). Internal units: miles,
  mph, inches per hour, pounds, seconds. Convert only inside `providers/`.
  Times are UTC until displayed.
- Unknown weather is never treated as Low.
- Provider keys are read from environment variables on the backend only. Never
  put a key in frontend code or commit one.
- Tests never call live providers; use recorded sample responses.
- Prefer deleting code to adding an abstraction. Add a layer, dependency or
  helper only when two real call sites need it.
- No features beyond SPEC.md. Suggest extras in the final message instead.
