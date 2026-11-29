from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
import json
import logging
import os
from pathlib import Path
from urllib.parse import urlsplit

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import PlainTextResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from .config import get_parameters, get_site, settings, validate_boot
from .db import init_db
from .invitation import render_invitation
from .links import effective_base, normalize_base, request_prefix

ROOT = Path(__file__).parent
logger = logging.getLogger("arena")
templates = Jinja2Templates(directory=str(ROOT / "templates"))


@asynccontextmanager
async def lifespan(app):
    from . import competition, security
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
        logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False
    init_db()
    site = validate_boot()
    security.initialize_security()
    logger.info("密钥已加载")
    visible = {k: v for k, v in site.items() if k not in ("control_path", "admin_ip_allowlist", "trusted_proxy_cidrs")}
    visible["admin_ip_allowlist"] = "configured" if site["admin_ip_allowlist"] else "empty"
    visible["trusted_proxy_cidrs"] = "configured" if site["trusted_proxy_cidrs"] else "empty"
    logger.info("Effective site configuration: %s", json.dumps(visible, ensure_ascii=False, sort_keys=True))
    params = get_parameters()
    logger.info("Effective scoring configuration v%s: %s", params.id, json.dumps(params.snapshot, ensure_ascii=False, sort_keys=True))
    if site["public_base_url"]:
        logger.info("Public base: %s (source: Admin 保存值)", normalize_base(site["public_base_url"]))
    elif settings.public_base_url:
        logger.info("Public base: %s (source: 环境变量)", normalize_base(settings.public_base_url))
    else:
        logger.info("Public base source: 请求 Host; effective transport authority is printed on the first request")
    tasks = competition.start_workers()
    if asyncio.iscoroutine(tasks):
        tasks = await tasks
    try:
        yield
    finally:
        await competition.stop_workers(tasks)


app = FastAPI(title="AI Chess Arena", docs_url=None, redoc_url=None, openapi_url=None, debug=False, lifespan=lifespan)


class PrefixMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            path = scope.get("path", "/")
            root = scope.get("root_path", "").rstrip("/")
            if not root:
                try:
                    site = get_site()
                    base = site["public_base_url"] or settings.public_base_url
                    candidates = list(site["path_prefix_aliases"])
                    if base:
                        candidates.append(urlsplit(base).path.rstrip("/"))
                    from urllib.parse import unquote
                    candidates = sorted({unquote(item).rstrip("/") for item in candidates if item}, key=len, reverse=True)
                    root = next((item for item in candidates if path == item or path.startswith(item + "/")), "")
                except Exception:
                    root = ""
            if root:
                scope = dict(scope)
                scope["root_path"] = root
                if path != root and not path.startswith(root + "/"):
                    scope["path"] = root + path
                    scope["raw_path"] = scope["path"].encode("utf-8")
        await self.app(scope, receive, send)


@app.get("/")
async def index(request: Request):
    return templates.TemplateResponse(request=request, name="index.html", context={"base_path": request_prefix(request), "csp_nonce": request.state.csp_nonce})


@app.get("/watch")
async def watch_page(request: Request):
    return templates.TemplateResponse(request=request, name="watch.html", context={"base_path": request_prefix(request), "csp_nonce": request.state.csp_nonce})


@app.get("/join", response_class=PlainTextResponse)
async def invitation(request: Request):
    import hmac
    from .db import Room, session
    from .security import enforce_rate, token_hash
    enforce_rate(request, "join", "join_rate_limit")
    room_id, token = request.query_params.get("room", ""), request.query_params.get("token", "")
    with session() as db:
        room = db.get(Room, room_id) if len(room_id) <= 64 else None
        actual = room.ai_hash if room else "0" * 64
        valid = hmac.compare_digest(token_hash(token), actual)
        if room:
            db.expunge(room)
    if not room or not token or not valid:
        raise HTTPException(403, "Forbidden")
    content = render_invitation(request, room, token)
    return PlainTextResponse(content, headers={"Cache-Control": "no-store", "Content-Type": "text/plain; charset=utf-8"})


@app.get("/health")
async def health():
    return {"status": "ok"}


from .competition import install_routes
from .management import install_management
from .security import install_security

install_routes(app)
app.mount("/static", StaticFiles(directory=str(ROOT / "static")), name="static")
install_management(app)
install_security(app)
app.add_middleware(PrefixMiddleware)
