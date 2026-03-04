"""
Rayeva — AI-Powered Sustainable Commerce Platform
═══════════════════════════════════════════════════

Application entry point.

• Registers all module routers
• Initialises the database on startup
• Serves interactive API docs at /docs
"""

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from config.settings import get_settings
from database.connection import init_db

# ── Module routers ──────────────────────────────────────────────────
from modules.category_tagger.router import router as category_router
from modules.proposal_generator.router import router as proposal_router


settings = get_settings()

# ── Logging ─────────────────────────────────────────────────────────
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s │ %(levelname)-8s │ %(name)s │ %(message)s",
)
logger = logging.getLogger("rayeva")


# ── Lifespan (startup / shutdown) ───────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🚀  Initialising database …")
    init_db()
    logger.info("✅  Database ready")
    yield
    logger.info("👋  Shutting down")


# ── App factory ─────────────────────────────────────────────────────
app = FastAPI(
    title="Rayeva AI Platform",
    description=(
        "AI-powered modules for sustainable commerce: "
        "auto-categorisation, B2B proposal generation, "
        "impact reporting, and WhatsApp support."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# CORS — allow all origins in dev, lock down in production
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if settings.app_env == "development" else [],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Register routers ───────────────────────────────────────────────
app.include_router(category_router)
app.include_router(proposal_router)

# ── Serve frontend UI ──────────────────────────────────────────────
STATIC_DIR = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/", tags=["UI"])
def serve_ui():
    """Serve the testing dashboard."""
    return FileResponse(str(STATIC_DIR / "index.html"))


# ── Health check ────────────────────────────────────────────────────
@app.get("/health", tags=["System"])
def health_check():
    return {
        "status": "healthy",
        "version": "1.0.0",
        "environment": settings.app_env,
    }


# ── Entry point (python main.py) ───────────────────────────────────
if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=settings.app_port,
        reload=settings.app_debug,
    )
