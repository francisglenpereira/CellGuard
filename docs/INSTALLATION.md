# Installation

Needs Python 3.12, Node 24 and Git.

```
git clone https://github.com/francisglenpereira/CellGuard.git
cd CellGuard
python -m venv .venv
```

Activate it: `.venv\Scripts\activate` (Windows) or `source .venv/bin/activate` (Linux, macOS).

```
python -m pip install -e "backend[dev]"
cd frontend
npm ci
npm run build
cd ..
python -m cellguard
```

Open <http://localhost:8000>. For frontend development run `npm run dev` in `frontend/` while the
server is running; it forwards `/api` to port 8000.

Settings are environment variables: `PORT`, `CELLGUARD_HOST` (default 127.0.0.1),
`CELLGUARD_MAX_SIDE`, `CELLGUARD_TIME_BUDGET`, `CELLGUARD_MAX_JOBS`, `CELLGUARD_DEMO`.

## Docker

```
docker build -t cellguard .
docker run --rm -p 8000:8000 cellguard
```

## Hosted demo

[render.yaml](../render.yaml) describes a free Render web service with demo limits. It has not been
deployed: that needs a Render account. After deploying, check it with
`bash scripts/smoke.sh https://your-address`.
