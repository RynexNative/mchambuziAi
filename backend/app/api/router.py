"""Aggregates every feature router into one."""

from fastapi import APIRouter

from app.api import activity, analyses, auth, documents, health, platform, repository, users

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(documents.router)
api_router.include_router(analyses.router)
api_router.include_router(repository.router)
api_router.include_router(repository.categories_router)
api_router.include_router(users.router)
api_router.include_router(activity.router)
api_router.include_router(platform.router)
