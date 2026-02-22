"""V1 API router aggregating all sub-routers."""

from fastapi import APIRouter

from textingbot.api.v1.auth import router as auth_router
from textingbot.api.v1.health import router as health_router
from textingbot.api.v1.persons import router as persons_router

v1_router = APIRouter()
v1_router.include_router(health_router)
v1_router.include_router(auth_router)
v1_router.include_router(persons_router)
