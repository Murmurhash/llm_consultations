"""Сборка корневого APIRouter-а Auth Service.

Когда роутеров становится больше одного, удобно собирать их в одном
месте, чтобы ``main.py`` подключал только один корневой роутер.
"""

from fastapi import APIRouter

from app.api.routes_auth import router as auth_router

api_router = APIRouter()
api_router.include_router(auth_router)
