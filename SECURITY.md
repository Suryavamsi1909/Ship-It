# Security

- Provider keys are stored on the server and returned only as a masked value.
- Workspace file access rejects paths outside the project directory.
- Command execution is allowlisted and timed out.
- Child processes receive a cleaned environment.
- GitHub publishing and production deployment require explicit approval.
- Docker isolation is unavailable on this host and is reported as a high finding.
