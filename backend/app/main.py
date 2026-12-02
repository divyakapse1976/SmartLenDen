
from fastapi import FastAPI, HTTPException

from fastapi.middleware.cors import CORSMiddleware

from sqlalchemy import text

from app.core.config import settings

from app.database.connection import engine

from app.routes.auth import router as auth_router

from app.routes.google_auth import (
    router as google_auth_router,
)

from app.routes.demo import router as demo_router


# ==========================================
# APPLICATION CONFIGURATION
# ==========================================

app = FastAPI(
    title="SmartLenDen API",
    description=(
        "AI-Powered Personal Finance "
        "Management and Analytics System"
    ),
    version=settings.APP_VERSION,
)


# ==========================================
# CORS CONFIGURATION
# ==========================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        settings.FRONTEND_URL
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==========================================
# API ROUTERS
# ==========================================

app.include_router(auth_router)

app.include_router(google_auth_router)

app.include_router(demo_router)


# ==========================================
# ROOT ENDPOINT
# ==========================================

@app.get("/")
def root():

    return {
        "application": "SmartLenDen",
        "tagline": "Your Entire Financial World.",
        "message": "SmartLenDen API is running.",
        "version": settings.APP_VERSION,
    }


# ==========================================
# BACKEND HEALTH
# ==========================================

@app.get("/api/health")
def health_check():

    return {
        "status": "healthy",
        "service": "SmartLenDen Backend",
    }


# ==========================================
# DATABASE HEALTH
# ==========================================

@app.get("/api/database/health")
def database_health():

    try:

        with engine.connect() as connection:

            connection.execute(
                text("SELECT 1")
            )

        return {
            "status": "connected",
            "database": settings.DB_NAME,
        }

    except Exception as error:

        raise HTTPException(
            status_code=503,
            detail="Database connection unavailable.",
        ) from error
