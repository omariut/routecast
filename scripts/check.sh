#!/usr/bin/env bash
# Runs on every stop (see .claude/settings.json). Exit 2 sends the output back
# to Claude and blocks finishing. Parts that do not exist yet are skipped.

cd "$(dirname "$0")/.." || exit 0
fail=0

if [ -f backend/manage.py ]; then
  py=python3
  [ -x backend/.venv/bin/python ] && py="$PWD/backend/.venv/bin/python"
  (cd backend && "$py" -m pytest -q) 1>&2 || fail=1
  if (cd backend && "$py" -m ruff --version) >/dev/null 2>&1; then
    (cd backend && "$py" -m ruff check . && "$py" -m ruff format --check .) 1>&2 || fail=1
  fi
fi

if [ -f frontend/package.json ] && [ -d frontend/node_modules ]; then
  (cd frontend && npm run --silent typecheck) 1>&2 || fail=1
  if grep -q '"lint"' frontend/package.json; then
    (cd frontend && npm run --silent lint) 1>&2 || fail=1
  fi
  if grep -q '"test"' frontend/package.json; then
    (cd frontend && npm test --silent -- --run) 1>&2 || fail=1
  fi
fi

[ "$fail" -eq 0 ] || exit 2
exit 0
