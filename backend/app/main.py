import asyncio
from contextlib import asynccontextmanager
import logging
import os
from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
import httpx
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import settings
from app.db import Base, SessionLocal, engine, get_db
from app.errors import register_error_handlers
from app.routers import auth, claims, ai_review, users
from app.seed import seed_database

logger = logging.getLogger("claimdesk.main")


async def keep_alive_worker(target_url: str):
    """
    Render free tier puts web services to sleep after 15 minutes of inactivity.
    This background task pings the /api/health endpoint every 13 minutes (780 seconds),
    which also performs a lightweight query on Neon PostgreSQL to prevent DB sleep.
    """
    ping_url = f"{target_url.rstrip('/')}/api/health"
    logger.info("Keep-alive self-ping task initialized targeting %s", ping_url)
    # Wait 60 seconds after startup before the first ping
    await asyncio.sleep(60)
    while True:
        try:
            async with httpx.AsyncClient(timeout=25.0) as client:
                res = await client.get(ping_url)
                logger.info("Keep-alive ping sent to %s (status: %d)", ping_url, res.status_code)
        except Exception as e:
            logger.warning("Keep-alive ping error: %s", e)
        # Sleep for 13 minutes
        await asyncio.sleep(13 * 60)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Ensure tables exist
    Base.metadata.create_all(bind=engine)
    if settings.SEED_ON_STARTUP:
        db = SessionLocal()
        try:
            seed_database(db)
        finally:
            db.close()

    # Automatically activate self-ping keep-alive if running on Render or custom URL configured
    keep_alive_url = os.environ.get("RENDER_EXTERNAL_URL") or os.environ.get("KEEP_ALIVE_URL")
    keep_alive_task = None
    if keep_alive_url:
        keep_alive_task = asyncio.create_task(keep_alive_worker(keep_alive_url))

    yield

    if keep_alive_task:
        keep_alive_task.cancel()


app = FastAPI(
    title="ClaimDesk API",
    description="Expense claims management with role-based access control and agentic AI review assistant.",
    version="1.0.0",
    docs_url="/docs",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

# Register uniform JSON error handlers
register_error_handlers(app)

# Enable CORS for local development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Health & Keep-alive endpoint (touches DB to keep Neon PostgreSQL awake)
@app.get("/api/health", tags=["System"])
@app.get("/health", tags=["System"])
def health_check(db: Session = Depends(get_db)):
    """Health check endpoint that queries the database to keep connection alive."""
    try:
        db.execute(text("SELECT 1;"))
        db_status = "connected"
    except Exception as e:
        db_status = f"unhealthy: {str(e)}"
    return {
        "status": "ok",
        "service": "ClaimDesk API",
        "database": db_status,
    }

# API Routers
app.include_router(auth.router, prefix="/api")
app.include_router(claims.router, prefix="/api")
app.include_router(ai_review.router, prefix="/api")
app.include_router(users.router, prefix="/api")



# Frontend Static Files Serving (Production / Render)
dist_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "frontend", "dist"))

if os.path.isdir(dist_dir):
    assets_dir = os.path.join(dist_dir, "assets")
    if os.path.isdir(assets_dir):
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    async def serve_spa(full_path: str):
        # Don't intercept API or docs routes
        if full_path.startswith("api/") or full_path == "api" or full_path == "docs" or full_path.startswith("docs/") or full_path == "openapi.json":
            from app.errors import AppException
            raise AppException(status_code=404, code="NOT_FOUND", message="Resource not found")
        file_path = os.path.join(dist_dir, full_path)
        if os.path.isfile(file_path):
            return FileResponse(file_path)
        return FileResponse(os.path.join(dist_dir, "index.html"))
