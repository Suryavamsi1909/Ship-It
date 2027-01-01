# SHIP-IT

Ship-It is a local software engineering workspace. You describe a project, start a build, watch the agents write files, see tests fail and get repaired, review the result, and download the source.

This environment has no model API key, no Docker, no PostgreSQL, and no Redis. Ship-It therefore runs in demonstration mode. The demonstration provider builds the TaskFlow example. It does not claim that a real model is connected.

## Run

```powershell
python -m pip install -r backend/requirements.txt
python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

In a second terminal:

```powershell
cd frontend
npm install
npm run dev -- --hostname 127.0.0.1 --port 3000
```

Open http://127.0.0.1:3000/

Use **Start Building**, keep the TaskFlow requirement, and start the build.

## Tests

```powershell
python -m pytest -q
```

## Limits

- Demonstration mode builds TaskFlow only.
- Generated commands run in a restricted child process because Docker is not installed. That is not container isolation.
- Application data is stored in SQLite.
- GitHub publishing and deployment require approval and are not configured.
- A passing TaskFlow build is not a general model-backed software engineer.
