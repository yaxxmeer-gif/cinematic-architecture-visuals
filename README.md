# Cinematic Architecture Visuals

Open-source architectural visualization: upload a 3D project, inspect it interactively, configure cinematic settings, and generate a final render.

## Features

- Drag-and-drop GLB/GLTF uploads
- Three.js interactive 3D preview
- Upload, job, and artifact APIs
- Preset cinematic camera and environment settings
- Asynchronous Blender rendering worker
- Docker Compose deployment
- MIT licensed

## Supported MVP formats

- `.glb` and `.gltf`
- `.obj` (preview support via the Three.js viewer)
- `.fbx` (preview support; export support depends on Blender)

## Quick start

```bash
docker compose up --build
```

Open:

- Web app: http://localhost:5173
- API docs: http://localhost:8000/docs
- Health check: http://localhost:8000/health

## Architecture

```text
apps/web       React + Three.js browser application
apps/api       FastAPI uploads, jobs, and metadata API
workers/blender  Redis worker and Blender render service
packages/shared  shared configuration and documentation
```

## Rendering

The included worker accepts render jobs using RQ, loads GLB/GLTF files with Blender, applies a basic architecture preset, and writes an image to the shared data volume. Blender must be installed in the worker container.

## Development

Each application can also be run independently. See `CONTRIBUTING.md` and the package directories for details.
