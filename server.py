"""FastAPI server for the standalone 3-layer AI Voice Studio + Built-in Chat & Pro Bridge."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from routes import chat, motion, motion_assets, motion_export, motion_read, motion_voice, polish, synthesize, system
from routes.common import OUTPUTS_DIR, STATIC_DIR, UPLOADS_DIR, _cleanup_temp_files, _ensure_starter_profiles
from routes.guard import LocalOnlyMiddleware


@asynccontextmanager
async def lifespan(_app: FastAPI):
    _ensure_starter_profiles()
    _cleanup_temp_files(max_age_sec=86400.0)
    yield


app = FastAPI(title="AI Voice Studio (Standalone + VS Code Chat)", version="3.0.0", lifespan=lifespan)
app.add_middleware(LocalOnlyMiddleware)  # no CORS: the UI and the VS Code iframe are same-origin
app.include_router(system.router)
app.include_router(synthesize.router)
app.include_router(polish.router)
app.include_router(chat.router)
app.include_router(motion.router)
app.include_router(motion_voice.router)
app.include_router(motion_read.router)
app.include_router(motion_export.router)
app.include_router(motion_assets.router)
# Static mounts last: "/" would otherwise shadow every /api route.
# Only these two folders: DATA_DIR itself holds the API key file.
app.mount("/media/uploads", StaticFiles(directory=str(UPLOADS_DIR)), name="media-uploads")
app.mount("/media/outputs", StaticFiles(directory=str(OUTPUTS_DIR)), name="media-outputs")
app.mount("/", StaticFiles(directory=str(STATIC_DIR), html=True), name="static")
