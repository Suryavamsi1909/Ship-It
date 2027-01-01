from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from ship_it.pipeline import BuildService

ROOT = Path(__file__).resolve().parent
app = FastAPI(title="Ship-It", version="1.0.0")
app.mount("/web", StaticFiles(directory=ROOT / "web"), name="web")
service = BuildService()


class BuildBody(BaseModel):
    requirement: str = Field(min_length=8, max_length=2000)


@app.get("/")
def home():
    return FileResponse(ROOT / "web" / "index.html")


@app.get("/favicon.ico")
def favicon():
    return FileResponse(ROOT / "web" / "favicon.svg", media_type="image/svg+xml")


@app.get("/health")
def health():
    return {"ok": True, "service": "ship-it", "provider": "deterministic-taskflow"}


@app.get("/api/builds")
def list_builds():
    return {"builds": service.list_builds(), "provider": "Deterministic TaskFlow provider. No model API is configured."}


@app.post("/api/builds")
def start_build(body: BuildBody):
    try:
        return service.start(body.requirement)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


@app.get("/api/builds/{build_id}")
def get_build(build_id: str):
    build = service.get(build_id)
    if build is None:
        raise HTTPException(404, "Build not found")
    return build


@app.get("/api/builds/{build_id}/files/{file_path:path}")
def read_file(build_id: str, file_path: str):
    if service.store.get(build_id) is None:
        raise HTTPException(404, "Build not found")
    try:
        return {"path": file_path, "content": service.read_file(build_id, file_path)}
    except FileNotFoundError as exc:
        raise HTTPException(404, "File not found") from exc
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


@app.get("/api/builds/{build_id}/export.zip")
def export_zip(build_id: str):
    try:
        payload = service.export_zip(build_id)
    except FileNotFoundError as exc:
        raise HTTPException(404, "Build not found") from exc
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc
    return Response(
        payload,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="ship-it-{build_id}.zip"'},
    )
