"""FastAPI app: the /api routes, then the built site at /, with the page-settings header on every response."""
from __future__ import annotations

import importlib
import logging
import pkgutil
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

import app.routes as routes_package
from app.models import ApiProblem, error_body
from app.settings import ROOT
from app.state import get_runtime

log = logging.getLogger("pesha")

# PRD §9.3, exactly.
CSP = ("default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
       "img-src 'self' data:; font-src 'self'; connect-src 'self'")
WEB_OUT = ROOT / "web" / "out"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    get_runtime()  # load the index, the query cache and the embedder chain once
    yield


app = FastAPI(title="Pesha", docs_url=None, redoc_url=None, lifespan=lifespan)


@app.exception_handler(ApiProblem)
async def _problem(_request: Request, exc: ApiProblem) -> JSONResponse:
    return JSONResponse(error_body(exc.code, exc.message), status_code=exc.status)


@app.exception_handler(RequestValidationError)
async def _invalid(_request: Request, _exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(error_body("bad_request", "the request body is not valid"), status_code=400)


@app.exception_handler(StarletteHTTPException)
async def _http(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    if not request.url.path.startswith("/api"):
        return JSONResponse({"detail": exc.detail}, status_code=exc.status_code)
    code = {400: "bad_request", 404: "not_found"}.get(exc.status_code, "internal" if exc.status_code >= 500 else "bad_request")
    return JSONResponse(error_body(code, str(exc.detail)), status_code=exc.status_code)


@app.middleware("http")
async def _page_settings(request: Request, call_next):
    try:
        response = await call_next(request)
    except Exception as exc:  # never leak internals; log the type only
        log.error("unhandled error: %s", type(exc).__name__)
        response = JSONResponse(error_body("internal", "something went wrong"), status_code=500)
    response.headers["Content-Security-Policy"] = CSP
    return response


def _include_route_modules() -> None:
    for module_info in pkgutil.iter_modules(routes_package.__path__):
        module = importlib.import_module(f"{routes_package.__name__}.{module_info.name}")
        router = getattr(module, "router", None)
        if router is not None:
            app.include_router(router)


_include_route_modules()


@app.api_route("/api/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"], include_in_schema=False)
async def _unknown_api(path: str) -> JSONResponse:
    """Unknown /api paths answer with the JSON error shape, never with the site's 404 page."""
    raise ApiProblem(404, "not_found", "no such API path")


if WEB_OUT.is_dir():  # after every /api route
    app.mount("/", StaticFiles(directory=WEB_OUT, html=True), name="site")
