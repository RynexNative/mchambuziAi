"""Aggregates every feature router into one."""

from fastapi import APIRouter

from app.api import analyses, auth, documents, health, repository

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(documents.router)
api_router.include_router(analyses.router)
api_router.include_router(repository.router)
