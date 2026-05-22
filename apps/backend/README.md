# Luminara Desktop Backend

Local FastAPI control plane for the Electron UI (`http://127.0.0.1:8742`).

## Run

```bash
cd apps/backend
pip install -e .
export PYTHONPATH="$(pwd):$(pwd)/../.."
export LUMINARA_HOME=~/.luminara
uvicorn app.main:app --host 127.0.0.1 --port 8742
```

## API collection

See `luminara-api.http` for the 10 critical endpoints (REST Client / HTTPie).

## Tests

```bash
PYTHONPATH=".:../.." pytest tests/ -q -o addopts=
```
