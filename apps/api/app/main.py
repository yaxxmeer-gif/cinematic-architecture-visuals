from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
from pathlib import Path
from typing import Literal
from uuid import uuid4
import os
import shutil

from redis import Redis
from rq import Queue

DATA_DIR = Path(os.getenv("DATA_DIR", "/tmp/cav-data"))
UPLOADS_DIR = DATA_DIR / "uploads"
RENDERS_DIR = DATA_DIR / "renders"
UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
RENDERS_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="Cinematic Architecture Visuals API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

redis = Redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379/0"))
queue = Queue("renders", connection=redis)
ALLOWED_EXTENSIONS = {".glb", ".gltf", ".obj", ".fbx"}


class RenderRequest(BaseModel):
    project_id: str
    preset: Literal["golden-hour", "daylight", "night"] = "golden-hour"
    width: int = 1920
    height: int = 1080


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/api/uploads")
async def upload_project(file: UploadFile = File(...)):
    suffix = Path(file.filename or "project").suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(400, f"Unsupported format. Allowed: {sorted(ALLOWED_EXTENSIONS)}")

    project_id = str(uuid4())
    project_dir = UPLOADS_DIR / project_id
    project_dir.mkdir(parents=True)
    destination = project_dir / ("project" + suffix)

    with destination.open("wb") as output:
        shutil.copyfileobj(file.file, output)

    return {
        "id": project_id,
        "filename": file.filename,
        "url": f"/api/uploads/{project_id}/file",
        "format": suffix,
    }


@app.get("/api/uploads/{project_id}/file")
def download_project(project_id: str):
    matches = list((UPLOADS_DIR / project_id).glob("project.*"))
    if not matches:
        raise HTTPException(404, "Project not found")
    return FileResponse(matches[0])


@app.post("/api/renders")
def create_render(request: RenderRequest):
    project_dir = UPLOADS_DIR / request.project_id
    if not project_dir.exists():
        raise HTTPException(404, "Project not found")

    job_id = str(uuid4())
    queue.enqueue(
        "worker.render_project",
        request.project_id,
        request.preset,
        request.width,
        request.height,
        job_id,
        job_timeout="30m",
    )
    return {"id": job_id, "status": "queued"}


@app.get("/api/renders/{job_id}")
def render_status(job_id: str):
    output = RENDERS_DIR / f"{job_id}.png"
    if output.exists():
        return {"id": job_id, "status": "completed", "url": f"/api/renders/{job_id}/file"}
    return {"id": job_id, "status": "processing"}


@app.get("/api/renders/{job_id}/file")
def render_file(job_id: str):
    output = RENDERS_DIR / f"{job_id}.png"
    if not output.exists():
        raise HTTPException(404, "Render not ready")
    return FileResponse(output, media_type="image/png")
