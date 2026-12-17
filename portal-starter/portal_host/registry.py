"""The registry is the single list of reports: catalog, mounts and access all read it."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

SLUG = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
TYPES = {"dashboard", "tool", "report", "ab_test", "external"}
MOUNTED = {"dashboard", "tool"}
VERDICTS = {"adopt", "keep_baseline", "no_difference"}
RESERVED = {"api", "assets", "healthz", "reports"}
MAX_DESCRIPTION = 400


@dataclass(frozen=True)
class Item:
    slug: str
    title: str
    type: str
    category: str
    description: str
    author: str
    added_dt: str
    tags: tuple[str, ...] = ()
    module: str | None = None
    url: str | None = None
    ab_verdict: str | None = None
    archived_dt: str | None = None

    @property
    def path(self) -> str | None:
        """Address inside the portal, or None for a link to another tool."""
        if self.type in MOUNTED:
            return f"/{self.slug}"
        if self.type == "external":
            return None
        return f"/reports/{self.slug}"


@dataclass(frozen=True)
class Registry:
    categories: tuple[dict[str, str], ...]
    items: tuple[Item, ...]


def load_registry(path: Path, reports_dir: Path) -> Registry:
    """Load the file and stop the start-up on the first problem."""
    raw = json.loads(path.read_text(encoding="utf-8"))
    items = tuple(Item(**{**entry, "tags": tuple(entry.get("tags", ()))}) for entry in raw["items"])
    categories = {category["id"] for category in raw["categories"]}
    seen: set[str] = set()
    for item in items:
        for problem in _problems(item, categories, reports_dir):
            raise ValueError(f"registry entry {item.slug!r}: {problem}")
        if item.slug in seen:
            raise ValueError(f"registry entry {item.slug!r}: the slug is used twice")
        seen.add(item.slug)
    return Registry(tuple(raw["categories"]), items)


def _problems(item: Item, categories: set[str], reports_dir: Path):
    if not SLUG.fullmatch(item.slug) or item.slug in RESERVED:
        yield "the slug must be kebab-case and not reserved"
    if item.type not in TYPES:
        yield f"unknown type {item.type!r}"
    if item.category not in categories:
        yield f"unknown category {item.category!r}"
    if not item.title or not item.author:
        yield "title and author are required"
    if not 0 < len(item.description) <= MAX_DESCRIPTION:
        yield f"the description must have 1 to {MAX_DESCRIPTION} characters"
    if (item.type in MOUNTED) != (item.module is not None):
        yield "dashboards and tools need `module`; other types must not have it"
    if item.type == "external":
        if not (item.url or "").startswith("https://"):
            yield "an external entry needs an https url"
    elif item.url is not None:
        yield "only an external entry has `url`"
    if (item.type == "ab_test") != (item.ab_verdict is not None):
        yield "an A/B test, and only it, needs `ab_verdict`"
    if item.ab_verdict is not None and item.ab_verdict not in VERDICTS:
        yield f"unknown verdict {item.ab_verdict!r}"
    if item.type in {"report", "ab_test"} and not (reports_dir / item.slug / "index.html").is_file():
        yield f"reports/{item.slug}/index.html does not exist"
    added = date.fromisoformat(item.added_dt)
    if item.archived_dt and date.fromisoformat(item.archived_dt) < added:
        yield "archived before it was added"
