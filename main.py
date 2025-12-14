"""
FastAPI application entry point.
"""
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config.settings import settings
from database.db_connection import init_db, close_db
from api.routes import tasks, workflows, sessions
from utils.logger import setup_logging, get_logger

# Setup logging
setup_logging(log_level=settings.log_level, json_logs=False)
logger = get_logger(__name__)

# Set Google API key in environment for ADK
if settings.google_api_key:
    os.environ['GOOGLE_API_KEY'] = settings.google_api_key
    logger.info("Google API key configured")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    # Startup
    logger.info("Starting application", app_name=settings.app_name)
    await init_db()
    logger.info("Database initialized")
    yield
    # Shutdown
    logger.info("Shutting down application")
    await close_db()
    logger.info("Application shutdown complete")


# Create FastAPI application
app = FastAPI(
    title="ADK Task Management System",
    description="Google ADK-based task orchestration system with LoopAgent, SequenceAgent, and ParallelAgent",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(tasks.router)
app.include_router(workflows.router)
app.include_router(sessions.router)


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "ADK Task Management System",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "app_name": settings.app_name,
        "environment": settings.environment,
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.debug,
    )
