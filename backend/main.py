from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import engine, Base
from app.models.location_model import MonitoredLocation
from app.models.encroachment_model import Encroachment

from app.routes.location import router as location_router
from app.routes.satellite import router as satellite_router


# Create database tables
Base.metadata.create_all(bind=engine)


# Initialize FastAPI
app = FastAPI(
    title="GeoGuard AI",
    description="AI-Powered Satellite Image Detection for Potential Illegal Land Encroachment",
    version="1.0.0"
)


# Allow frontend communication
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5500",
        "http://localhost:5500"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Location API
app.include_router(
    location_router,
    prefix="/api/location",
    tags=["Location"]
)


# Satellite API
app.include_router(
    satellite_router,
    prefix="/api/satellite",
    tags=["Satellite"]
)


@app.get("/")
def home():
    return {
        "message": "Welcome to GeoGuard AI"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "database": "connected"
    }