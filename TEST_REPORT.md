# Test report

Command: `python -m pytest -q` from the repository root.

Result: 5 passed.

Covered checks:

- Health endpoint and demonstration-mode provider status.
- Project persistence and a TaskFlow build that records a failing test, repairs the status update, and exports a ZIP.
- Workspace path escape rejection.
- Unsupported requirement blocked in demonstration mode.
- GitHub publish rejected without approval.

Frontend: `npm run build` completed.

Browser: TaskFlow build, editor, preview registration, and mobile landing page.
