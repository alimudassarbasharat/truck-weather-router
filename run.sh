#!/usr/bin/env bash
# Installs what is needed and starts the API and the web app together.
set -euo pipefail
cd "$(dirname "$0")"

"${PYTHON:-python3}" -m venv --clear .venv
.venv/bin/pip install -q -r backend/requirements-dev.txt
(cd frontend && npm install --silent)

DJANGO_DEBUG=true .venv/bin/python backend/manage.py runserver &
api=$!
trap 'kill $api' EXIT

echo "Open http://localhost:5173"
(cd frontend && npm run dev)
