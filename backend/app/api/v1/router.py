"""API v1 router aggregating all versioned feature endpoints."""

from fastapi import APIRouter

from app.api.v1.routes import admin_listings, auth, booking_lifecycle, bookings, health, services

api_router = APIRouter()
from app.api.v1.routes import dashboard
api_router.include_router(dashboard.router)
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(services.router)
api_router.include_router(bookings.router)
api_router.include_router(booking_lifecycle.router)
api_router.include_router(admin_listings.router)
