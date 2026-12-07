#!/usr/bin/env bash
# Checks that a full build can run without stalling. Prints what is missing.
# Never prints the key itself.

cd "$(dirname "$0")/.." || exit 1
missing=0

need() {
  if ! command -v "$1" >/dev/null 2>&1; then
    echo "MISSING: $1 is not installed"
    missing=1
  fi
}

need git
need python3
need node
need npm

if ! git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  echo "MISSING: this folder is not a git repository (run: git init)"
  missing=1
fi

if [ ! -f backend/.env ]; then
  echo "MISSING: backend/.env (copy backend/.env.example and add the TomTom key)"
  missing=1
elif ! grep -Eq '^TOMTOM_API_KEY=.+' backend/.env; then
  echo "MISSING: TOMTOM_API_KEY is empty in backend/.env"
  missing=1
fi

if [ "$missing" -eq 0 ]; then
  echo "Preflight OK"
  exit 0
fi
exit 1
