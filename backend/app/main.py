from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.logging import setup_logging
from app.core.settings import get_settings

settings = get_settings()
setup_logging()

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    debug=settings.debug,
)

# CORS is permissive for local MVP development.
# TODO(stage-3): tighten origins by environment.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Primary versioned API namespace.
app.include_router(api_router, prefix=settings.api_prefix)

# Compatibility namespace required by current phase tasks: /api/*
if settings.api_prefix != "/api":
    app.include_router(api_router, prefix="/api")


@app.get("/")
def root() -> dict:
    """Root endpoint for quick sanity checks."""

    return {
        "service": settings.app_name,
        "version": settings.app_version,
        "docs": "/docs",
    }
