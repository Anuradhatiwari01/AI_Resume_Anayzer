import logging
import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from app.api import analyses, health
from app.api.errors import add_error_handling
from app.api.limits import add_body_limit
from app.config import Settings
from app.db import make_engine, repository
from app.db.cleanup import Cleanup
from app.llm.advisor import Advisor, Groq
from app.matching.semantic import warm_up


def make_advisor(settings: Settings, engine: Engine | None) -> Advisor | None:
    """The language model, or None when it is switched off or cannot be budgeted."""
    key = settings.groq_api_key.get_secret_value() if settings.groq_api_key else ""
    if not (settings.llm_enabled and key and engine):
        return None

    def reserve() -> bool:
        # Its own session: the call runs in another thread.
        with Session(engine) as session:
            return repository.reserve_llm_request(session, settings.llm_daily_limit)

    return Advisor(Groq(key), reserve)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    # Its warnings quote objects from inside the uploaded file.
    logging.getLogger("pdfminer").setLevel(logging.ERROR)

    engine = make_engine(settings.database_url) if settings.database_url else None

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        threading.Thread(target=warm_up, daemon=True).start()
        if app.state.cleanup:
            app.state.cleanup.run_if_due()
        yield
        if engine:
            engine.dispose()

    app = FastAPI(title="ResumeLens API", lifespan=lifespan)
    app.state.settings = settings
    app.state.engine = engine
    app.state.advisor = make_advisor(settings, engine)
    app.state.cleanup = Cleanup(engine) if engine else None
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
