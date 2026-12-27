# Weather-Aware Truck Routing

Helps a truck driver pick the safest of three road routes, using the forecast for
the time the truck will actually reach each point, not the weather right now.

Django REST API, React and TypeScript front end, MapLibre map. All data sources
are free and need no API key: Valhalla (truck routing), OSRM (fallback), Open-Meteo (forecast), Photon
(place search) and OpenFreeMap (tiles).

## What it does

- Ranks up to three routes by the weather **at the moment the truck gets there**, and says in one sentence why.
- Labels Route A, B and C on the map; clicking a line, tag or card selects it.
- Moves the truck along the road as you play the 48 hour forecast, highlighting the mile it has reached.
- Shows where each route is worst, and whether leaving later would be safer.
- Treats missing forecast data as an error, never as good weather.

## System design

```mermaid
flowchart LR
  UI[React app] -->|POST /api/plan| API[Django API]
  UI -->|GET /api/places| API
  API --> P[Planner]
  P --> D[Domain rules<br/>sampling, breaks, risk, ranking]
  P --> R[Valhalla truck routes<br/>OSRM fallback]
  P --> W[Open-Meteo forecasts<br/>batched, parallel, cached]
  API --> G[Photon places]
```

- **Stateless.** No database, so any number of instances can run.
- **One round trip.** Routes, checkpoints, later departures and all 49 heatmap
  hours come back together. Changing route or hour is instant in the browser.
- **Failure handling.** Timeouts and retries on every outside call, a failed
  detour request is skipped, and missing weather stops the plan.
- **At higher traffic.** Redis for the shared cache and rate limits, a hosted
  truck routing service, a paid weather key, and a job queue for long trips.

## Run it

On macOS or Linux, `./run.sh` installs and starts both parts. Or by hand:

Backend (Python 3.12+):

    cd backend
    python -m venv .venv && source .venv/bin/activate
    pip install -r requirements-dev.txt
    DJANGO_DEBUG=true python manage.py runserver

Front end (Node 22+), in a second terminal:

    cd frontend
    npm install
    npm run dev

Open http://localhost:5173. Tests and lint: `pytest` and `ruff check .` in `backend/`, `npm test` and `npm run format:check` in `frontend/`.

## Deploy

The Dockerfile builds the front end and serves it from Django, so there is one
service and no CORS. `render.yaml` deploys it on Render as a Blueprint. On Railway, deploy
the repository and set `DJANGO_SECRET_KEY`.

## How a plan is made

1. **Routes.** Ask Valhalla for truck routes, using the height, gross weight and hazmat
   flag. Trips over about 930 miles in a straight line, or a failure there, use OSRM (a
   car router) and the app says limits were not checked. A router often returns only one on long trips,
   so extra routes are requested through a waypoint to either side. A detour too long for the truck server is asked for in two
   halves and joined. Detours over
   1.5 times the shortest route, or sharing 80% of another route, are dropped.
2. **Timing.** Car speeds are capped at 60 mph. Optionally add a 30 minute break
   after 8 hours of driving and 10 hours off after 11.
3. **Checkpoints.** Every 10, 25 or 50 miles. Each stands for the road halfway to
   its neighbours, so risk is weighted by miles rather than by number of samples.
4. **Risk.** The worst of wind, rain, snow and load rules at the estimated arrival.
5. **Ranking.** See below.

Forecasts are requested in parallel batches, snapped to a 0.1 degree grid and cached for
30 minutes. A trip needing more than 550 locations (the free tier allows about 600 a
minute) uses a coarser grid, and the app says so. Checkpoints and ETAs are unchanged. The 49 hour heatmap is sent in one response, so the slider never
calls the server.

    backend/trips/domain/     rules with no I/O: risk, ranking, sampling, breaks
    backend/trips/providers/  one module per outside service
    backend/trips/services/   puts a plan together
    frontend/src/             React app

## Decisions where the brief was silent

| Question | Choice and reason |
|---|---|
| "No Travel" is not in the ranking list | A route crossing it ranks below every route that does not. If all do, the app says not to travel. |
| Bands share edges (0.10-0.25, 0.25-0.50) | A value on the edge takes the higher level. Above 1.00 rain and 3.0 snow is No Travel, as written. |
| Ranking criteria are strict | Miles are rounded to whole miles and average risk to 2 decimals, so noise cannot outvote hours of driving. |
| Missing forecast data | An error. It is never treated as good weather. |
| Departure time zone | Read as local time at the origin. ETAs show local time at each place. |
| Hourly precipitation | Open-Meteo values cover the preceding hour, so 14:20 uses the 15:00 row. |
| Later departure | The app also scores leaving 3 to 24 hours later, reusing the same forecasts. |
| Heatmap | Coloured by risk at each point. A density heatmap would colour crowded points as dangerous. |

## Limits, and what I would do next

- Truck limits are only as complete as OpenStreetMap. The public Valhalla server also
  refuses long trips; a self-hosted one or a paid truck API would cover them.
- The empty truck is assumed to weigh 35,000 lb and is added to the load.
- The public Valhalla, OSRM and Photon servers are for light use. Production needs hosted or
  paid providers; their base URLs are already environment variables.
- Visibility and road ice are not part of the given rules and are not scored.
- Hours of service assume a rested driver and ignore the weekly limit.
- Open-Meteo's free tier counts every location as a call. A very long trip at
  10 mile spacing uses hundreds, so busy use needs a paid key.
- The cache is per process. Redis would share it between workers.
