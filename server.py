"""FastAPI server for the standalone 3-layer AI Voice Studio + Built-in Chat & Pro Bridge."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from routes import chat, motion, polish, synthesize, system
from routes.common import DATA_DIR, STATIC_DIR, _cleanup_temp_files, _ensure_starter_profiles


@asynccontextmanager
async def lifespan(_app: FastAPI):
    _ensure_starter_profiles()
    _cleanup_temp_files(max_age_sec=86400.0)
    yield


app = FastAPI(title="AI Voice Studio (Standalone + VS Code Chat)", version="2.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(system.router)
app.include_router(synthesize.router)
app.include_router(polish.router)
app.include_router(chat.router)
app.include_router(motion.router)
# Static mounts last: "/" would otherwise shadow every /api route.
app.mount("/media", StaticFiles(directory=str(DATA_DIR)), name="media")
app.mount("/", StaticFiles(directory=str(STATIC_DIR), html=True), name="static")
