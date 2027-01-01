# Agent system

Demonstration mode uses a shared build record and these agents: planner, architect, database, backend, frontend, QA, security, DevOps, and reviewer.

Each task is stored with a status, dependencies, and a result. Events are appended as the task starts and finishes. The QA agent runs pytest. If the first run fails, the backend agent applies a bounded repair and QA runs the tests again.

No model is called unless a provider key is configured. Even with a key saved, this build still uses the TaskFlow demonstration path for code generation.
