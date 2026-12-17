"""Who may open which path. Closed by default, longest matching path wins."""

from __future__ import annotations

import logging
from collections.abc import Mapping
from pathlib import Path
from typing import Protocol

import yaml
from starlette.concurrency import run_in_threadpool
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

from portal_host.auth import Verifier

logger = logging.getLogger(__name__)

# No login at all. Everything else needs a verified user.
OPEN_PATHS = {"/healthz"}
# Any verified user.
SIGNED_IN_PATHS = {"/", "/api/me", "/api/registry"}
SIGNED_IN_PREFIXES = ("/assets/",)


class GroupProvider(Protocol):
    def groups_of(self, email: str) -> frozenset[str]:
        """Groups of this person. Raise on failure; never return an empty set instead."""


class GroupFile:
    """Demo provider. Replace it with your directory service plus a short cache."""

    def __init__(self, path: Path) -> None:
        raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        self._members = {group: {e.lower() for e in emails} for group, emails in raw.items()}

    def groups_of(self, email: str) -> frozenset[str]:
        return frozenset(group for group, emails in self._members.items() if email in emails)


class Policy:
    def __init__(self, rules: Mapping[str, list[str]]) -> None:
        if not rules.get("default"):
            raise ValueError("access policy: `default` with at least one group is required")
        for path, groups in rules.items():
            if not isinstance(groups, list) or not groups or not all(isinstance(g, str) for g in groups):
                raise ValueError(f"access policy for {path!r} needs a list of groups")
            if path != "default" and (not path.startswith("/") or path.endswith("/") or path != path.lower()):
                raise ValueError(f"access policy path {path!r} must look like /name, in lower case")
        self._default = frozenset(rules["default"])
        self._rules = sorted(
            ((path, frozenset(groups)) for path, groups in rules.items() if path != "default"),
            key=lambda rule: len(rule[0]), reverse=True,
        )

    @classmethod
    def load(cls, path: Path) -> Policy:
        return cls(yaml.safe_load(path.read_text(encoding="utf-8")) or {})

    @property
    def paths(self) -> list[str]:
        return [path for path, _ in self._rules]

    def allows(self, path: str, groups: frozenset[str]) -> bool:
        """The only access decision in the portal. The catalog calls it too."""
        path = path.lower()
        for prefix, allowed in self._rules:
            if path == prefix or path.startswith(prefix + "/"):
                return bool(allowed & groups)
        return bool(self._default & groups)


def is_plain_path(path: str) -> bool:
    """False for paths such as /reports/open/../closed, which could dodge a prefix rule."""
    return "\\" not in path and "//" not in path and not {".", ".."} & set(path.split("/"))


class AccessMiddleware:
    def __init__(self, app: ASGIApp, verifier: Verifier, policy: Policy, groups: GroupProvider) -> None:
        self.app, self.verifier, self.policy, self.groups = app, verifier, policy, groups

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "lifespan":
            return await self.app(scope, receive, send)
        if scope["type"] != "http":
            # WebSockets are not supported: refuse instead of letting them pass unchecked.
            return await send({"type": "websocket.close", "code": 1008})

        path = scope["path"]
        if path in OPEN_PATHS:
            return await self.app(scope, receive, send)

        async def refuse(status: int, message: str) -> None:
            await JSONResponse({"detail": message}, status)(scope, receive, send)

        if not is_plain_path(path):
            return await refuse(400, "malformed path")
        headers = {key.decode("latin-1").lower(): value.decode("latin-1") for key, value in scope["headers"]}
        try:
            email = await run_in_threadpool(self.verifier, headers)
            groups = await run_in_threadpool(self.groups.groups_of, email) if email else frozenset()
        except Exception:
            logger.exception("login or group check is unavailable")
            return await refuse(503, "access check is unavailable, try again later")
        if email is None:
            return await refuse(401, "not signed in")
        signed_in = path in SIGNED_IN_PATHS or path.startswith(SIGNED_IN_PREFIXES)
        if not signed_in and not self.policy.allows(path, groups):
            return await refuse(403, "you do not have access to this page")

        scope.setdefault("state", {})
        scope["state"]["email"] = email
        scope["state"]["groups"] = groups
        await self.app(scope, receive, send)
