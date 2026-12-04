from fastapi import FastAPI

from app.container import build_api_deps
from app.document.presentation.api import create_app
from app.shared.redis_client import build_redis
from app.shared.settings import Settings


def create() -> FastAPI:
    settings = Settings()
    return create_app(build_api_deps(settings, build_redis(settings)))


app = create()
