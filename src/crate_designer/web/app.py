"""create_app(settings, store): the one-page web app (UI-01..10, DEP-02/04)."""

from __future__ import annotations

import logging
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from ..config import Settings
from ..errors import CrateDesignerError
from ..storage.base import BlueprintStore
from .routes import build_router

log = logging.getLogger("crate_designer")
HERE = Path(__file__).parent


def create_app(settings: Settings, store: BlueprintStore) -> FastAPI:
    app = FastAPI(title="Shipping Crate Designer", docs_url=None, redoc_url=None)
    app.state.settings = settings
    app.state.store = store
    app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")
    app.include_router(build_router())

    @app.exception_handler(CrateDesignerError)
    async def domain_error(_req, exc: CrateDesignerError) -> JSONResponse:
        return JSONResponse(status_code=422, content=exc.to_dict())

    @app.exception_handler(Exception)
    async def unexpected(_req, exc: Exception) -> JSONResponse:  # UI-07: no trace on the page
        log.exception("unexpected error", exc_info=exc)
        return JSONResponse(
            status_code=500,
            content={
                "code": "internal_error",
                "message": "Something went wrong. See the server log.",
            },
        )

    @app.get("/", response_class=HTMLResponse)
    def index() -> str:
        return (HERE / "templates" / "index.html").read_text(encoding="utf-8")

    @app.get("/blueprints/{filename}")
    def blueprint(filename: str) -> Response:
        try:
            body = store.open(filename)
        except (FileNotFoundError, KeyError, OSError) as exc:
            raise HTTPException(status_code=404, detail="blueprint not found") from exc
        return Response(content=body, media_type="text/html; charset=utf-8")

    return app
