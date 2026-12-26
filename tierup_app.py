# tierup_app.py
"""Tier Up: practice a software procedure safely. The server keeps nothing about a learner."""
import json
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from trainer import library
from trainer.engine import NOT_UNDERSTOOD, RunError, view_after

HERE = Path(__file__).resolve().parent
MAX_BYTES = 64 * 1024
MAX_MOVES = 500
FULL = "That’s a lot of moves for one run. Press Leave, then Start over."
UNKNOWN = "There’s no procedure with that name."
BROKEN = "This procedure has a mistake in it, so it can’t be played."


def _refused(message, status):
    return JSONResponse({"error": message}, status)


async def _read(request):
    """The JSON a browser sent, or None when there is too much of it."""
    body = b""
    async for chunk in request.stream():
        body += chunk
        if len(body) > MAX_BYTES:
            return None
    try:
        return json.loads(body)
    except (ValueError, RecursionError):
        return {}


def make_app(sops):
    """The trainer over one folder of procedures, read again on every request so an edit shows on refresh."""
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")
    templates = Jinja2Templates(directory=HERE / "templates")

    @app.middleware("http")
    async def no_caching(request: Request, call_next):
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/", response_class=HTMLResponse)
    async def page(request: Request):
        return templates.TemplateResponse(request, "index.html", {"shelf": library.shelf(sops)})

    @app.get("/shelf")
    async def shelf():
        return library.shelf(sops)

    @app.get("/look/{name}.css")
    async def look(name: str):
        try:
            sop = library.find(sops, name)
        except library.FAULTS:
            return _refused(BROKEN, 500)
        source = sop and sop.folder / "look.css"
        if not source or not source.is_file():
            return _refused(UNKNOWN, 404)
        return FileResponse(source, media_type="text/css")

    @app.post("/run/{name}")
    async def run(name: str, request: Request):
        sent = await _read(request)
        if sent is None:
            return _refused(FULL, 413)
        if not isinstance(sent, dict):
            return _refused(NOT_UNDERSTOOD, 400)
        moves = sent.get("moves")
        if isinstance(moves, list) and len(moves) > MAX_MOVES:
            return _refused(FULL, 413)
        try:
            sop = library.find(sops, name)
            if not sop:
                return _refused(UNKNOWN, 404)
            return JSONResponse(view_after(sop, sent.get("start"), moves))
        except RunError as error:
            return _refused(str(error), 422)
        except library.FAULTS:
            return _refused(BROKEN, 500)

    return app


app = make_app(HERE / "sops")
