import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import analyses, health
from app.api.errors import add_error_handling
from app.api.limits import add_body_limit
from app.config import Settings


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")

    app = FastAPI(title="ResumeLens API")
    app.state.settings = settings
    add_body_limit(app)
    add_error_handling(app)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.origins,
        allow_methods=["GET", "POST", "DELETE"],
        allow_headers=["Content-Type", "X-Owner-Token"],
    )
    app.include_router(health.router, prefix="/api/v1")
    app.include_router(analyses.router, prefix="/api/v1")
    return app


app = create_app()
