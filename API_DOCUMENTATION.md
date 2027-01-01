# API

Base URL: `http://127.0.0.1:8000`

- `GET /api/v1/health`
- `POST /api/v1/projects`
- `GET /api/v1/projects`
- `GET /api/v1/projects/{id}`
- `DELETE /api/v1/projects/{id}`
- `POST /api/v1/projects/{id}/build`
- `GET /api/v1/builds`
- `GET /api/v1/builds/{id}`
- `POST /api/v1/builds/{id}/pause`
- `POST /api/v1/builds/{id}/resume`
- `POST /api/v1/builds/{id}/cancel`
- `GET /api/v1/builds/{id}/events`
- `GET /api/v1/projects/{id}/files`
- `GET /api/v1/projects/{id}/files/{path}`
- `GET /api/v1/projects/{id}/artifacts`
- `GET /api/v1/artifacts/{id}/download`
- `POST /api/v1/projects/{id}/preview/start`
- `POST /api/v1/projects/{id}/preview/stop`
- `GET /api/v1/providers`
- `POST /api/v1/providers/configure`
- `POST /api/v1/providers/test`
- `POST /api/v1/approvals`
