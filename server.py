"""FastAPI server: phòng video + phòng làm đẹp giọng thu."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from routes import motion, motion_assets, motion_export, motion_luat, motion_read, motion_review, motion_voice, polish, system
from routes.common import OUTPUTS_DIR, STATIC_DIR, UPLOADS_DIR, _cleanup_temp_files
from routes.guard import LocalOnlyMiddleware


@asynccontextmanager
async def lifespan(_app: FastAPI):
    _cleanup_temp_files(max_age_sec=86400.0)
    yield


app = FastAPI(title="AI Voice Studio", version="3.0.0", lifespan=lifespan)
app.add_middleware(LocalOnlyMiddleware)  # no CORS: the UI and the VS Code iframe are same-origin
app.include_router(system.router)
app.include_router(polish.router)
app.include_router(motion.router)
app.include_router(motion_voice.router)
app.include_router(motion_read.router)
app.include_router(motion_export.router)
app.include_router(motion_review.router)
app.include_router(motion_assets.router)
app.include_router(motion_luat.router)
# Static mounts last: "/" would otherwise shadow every /api route.
# Only these two folders: DATA_DIR itself holds the API key file.
app.mount("/media/uploads", StaticFiles(directory=str(UPLOADS_DIR)), name="media-uploads")
app.mount("/media/outputs", StaticFiles(directory=str(OUTPUTS_DIR)), name="media-outputs")
app.mount("/", StaticFiles(directory=str(STATIC_DIR), html=True), name="static")
