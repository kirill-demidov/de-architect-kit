"""The portal host: one process, every report mounted under its own path."""

from __future__ import annotations

import importlib
import mimetypes
import os
from dataclasses import asdict
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from portal_host.access import AccessMiddleware, GroupFile, GroupProvider, Policy
from portal_host.auth import Verifier
from portal_host.registry import load_registry

# On Windows these types come from the registry and can be wrong.
mimetypes.add_type("text/css", ".css")
mimetypes.add_type("text/javascript", ".js")

ROOT = Path(__file__).resolve().parent.parent


def build_app(verifier: Verifier, groups: GroupProvider | None = None, root: Path = ROOT) -> FastAPI:
    registry = load_registry(root / "registry.json", root / "reports")
    policy = Policy.load(root / "access_policies.yaml")
    known = {item.path for item in registry.items if item.path} | {"/reports"}
    if unknown := [path for path in policy.paths if path not in known]:
        raise ValueError(f"access policy for paths that do not exist: {unknown}")

    app = FastAPI(title="BI portal", docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(
        AccessMiddleware, verifier=verifier, policy=policy, groups=groups or GroupFile(root / "groups.yaml")
    )

    @app.get("/healthz")
    def healthz() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/api/me")
    def me(request: Request) -> dict[str, str | None]:
        return {"email": request.state.email, "logout_url": os.environ.get("AUTH_LOGOUT_URL")}

    @app.get("/api/registry")
    def catalog(request: Request) -> dict[str, object]:
        cards = [
            {
                **{key: value for key, value in asdict(item).items() if key != "module"},
                "url": item.url or f"{item.path}/",
            }
            for item in registry.items
            if item.path is None or policy.allows(item.path, request.state.groups)
        ]
        return {"categories": registry.categories, "items": cards}

    @app.get("/")
    def home() -> FileResponse:
        return FileResponse(root / "public" / "index.html")

    app.mount("/assets", StaticFiles(directory=root / "public" / "assets"), name="assets")
    app.mount("/reports", StaticFiles(directory=root / "reports", html=True), name="reports")
    for item in registry.items:
        if item.module:
            app.mount(f"/{item.slug}", importlib.import_module(item.module).app, name=item.slug)
    return app
