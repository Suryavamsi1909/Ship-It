# Architecture

The frontend is Next.js. The backend is FastAPI. Build state, tasks, events, tests, findings, and artifacts are stored in SQLite.

A build runs in a background thread. The orchestrator assigns tasks to specialist agents, writes checkpoints, and records events. Demonstration mode generates TaskFlow files into a project workspace. Tests run through the sandbox adapter.

Docker is used only when the Docker CLI is available. Otherwise the adapter runs an allowlisted command in a restricted child process and records that limitation.
