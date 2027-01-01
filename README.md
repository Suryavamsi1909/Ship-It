# Ship-It

Ship-It is a local build workspace. You enter a software requirement, start a build, and watch planning, coding, testing, debugging, and review. When the checks pass, you can download the generated project.

This repository implements that workflow for the TaskFlow example. No model API key is configured, so the provider is deterministic. It does not claim to write arbitrary software.

## Goal

A user should be able to enter a software requirement, start a build, observe planning, coding, testing, debugging and review, and download the resulting software.

## Build instructions

- Implement a real end-to-end workflow, with specialist agents coordinated by a backend. Persist build state, source files, artifacts and outcomes. Show actual activity and failures rather than fabricated progress.
- Execute generated code in an isolated environment with resource limits, restricted network access and protected secrets. Require explicit approval for consequential external actions.
- Create a polished, responsive and accessible workspace: project creation, live build and agent status, file explorer, logs or terminal, code diffs, test reports and ZIP export. GitHub integration may be optional.
- Provide clear configuration, setup and run documentation when the implementation is available. Distinguish demo or deterministic providers from real model-backed execution.

## Acceptance

Demonstrate the complete workflow on a real example project such as TaskFlow. Verify generated files and test results independently, record reproducible evidence, and report failures or limitations honestly.

## Run

```powershell
python -m pip install -r requirements.txt
python -m pytest -q
python -m uvicorn server:app --host 127.0.0.1 --port 8090
```

Open http://127.0.0.1:8090/

Use **Use TaskFlow example**, then **Start build**. The first draft fails the complete-task check. Ship-It records that failure, applies a bounded fix, re-runs pytest, and enables the ZIP download.

A requirement that is not TaskFlow is blocked and says why.

## What is real

- Build state, events, source files, test output, and the ZIP are stored from the actual run.
- pytest runs in a child process against the generated workspace.
- The child process gets a cleaned environment without API keys or tokens, plus a timeout.

## Limits

- The deterministic provider builds TaskFlow only.
- This machine has no container runtime, so isolation is a dedicated workspace, a cleaned environment, and a timeout.
- Ship-It does not push to GitHub, deploy, or call external services.
- A passing TaskFlow build is not evidence of a general model-backed software engineer.

## Type

The site ships Newsreader, Source Sans 3, and IBM Plex Mono under the SIL Open Font License. The license texts are in `web/fonts`.
