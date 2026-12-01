
import logging

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import settings
from app.database.connection import engine


# Logging configuration
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# Initialize FastAPI application
app = FastAPI(
    title="SmartLenDen API",
    description=(
        "AI-Powered Personal Finance Management "
        "and Analytics System"
    ),
    version=settings.APP_VERSION
)


# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_URL],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


# Homepage API
@app.get("/")
def home():

    return {
        "application": settings.APP_NAME,
        "tagline": "Your Entire Financial World.",
        "message": "Welcome to SmartLenDen API",
        "version": settings.APP_VERSION
    }


# Backend health check API
@app.get("/api/health")
def health_check():

    return {
        "status": "healthy",
        "service": "SmartLenDen Backend"
    }


# PostgreSQL database health check API
@app.get("/api/database/health")
def database_health():

    try:

        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        logger.info("Database connection successful")

        return {
            "status": "connected",
            "database": settings.DB_NAME,
            "message": "Database connection successful"
        }

    except SQLAlchemyError:

        logger.exception("Database health check failed")

        raise HTTPException(
            status_code=503,
            detail="Database connection failed"
        )
