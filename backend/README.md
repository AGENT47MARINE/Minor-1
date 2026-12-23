# Backend

A small Flask API between the AI engine and the dashboard. It keeps live data in memory, so it needs no database. Optional services are listed in `.env.example`.

| Route | Used by | Purpose |
|---|---|---|
| `POST /api/detect` | engine | People, zones and scores |
| `POST /api/incident` | engine | A new incident |
| `POST /api/frame` | engine | Latest annotated picture |
| `GET /api/summary` | dashboard | Everything the pages show |
| `GET /api/video` | dashboard | Live video |
| `GET /api/evidence/<file>` | dashboard | Incident clip |
