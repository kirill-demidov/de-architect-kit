import asyncio
import json
import shutil
import time

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from fastapi.testclient import TestClient

from portal_host.access import Policy, is_plain_path
from portal_host.app import ROOT, build_app
from portal_host.auth import jwt_verifier
from portal_host.registry import load_registry

ADMIN, ANALYST, STRANGER = "admin@example.com", "analyst@example.com", "stranger@example.com"


def client(email):
    return TestClient(build_app(lambda headers: email))


def status(email, path):
    return client(email).get(path).status_code


def test_health_is_open_and_the_rest_needs_login():
    assert status(None, "/healthz") == 200
    for path in ("/", "/api/me", "/api/registry", "/assets/chrome.css", "/sample-report/", "/reports/sample-writeup/"):
        assert status(None, path) == 401, path


def test_access_by_group():
    assert status(ANALYST, "/sample-report/") == 200
    assert status(ANALYST, "/reports/sample-writeup/") == 403
    assert status(ADMIN, "/reports/sample-writeup/") == 200
    assert status(STRANGER, "/") == 200
    assert status(STRANGER, "/sample-report/api/data") == 403


def test_unknown_path_falls_to_the_narrowest_group():
    assert status(ANALYST, "/not-registered") == 403
    assert status(ADMIN, "/not-registered") == 404


def test_catalog_shows_only_what_opens():
    for email in (ADMIN, ANALYST, STRANGER):
        c = client(email)
        shown = {item["slug"]: item["url"] for item in c.get("/api/registry").json()["items"]}
        for item in load_registry(ROOT / "registry.json", ROOT / "reports").items:
            if item.path:
                opens = c.get(f"{item.path}/").status_code == 200
                assert opens == (item.slug in shown), (email, item.slug)


def test_longest_path_wins_in_both_directions():
    policy = Policy({"default": ["admin"], "/reports": ["money"], "/reports/secret": ["board"], "/reports/open": ["all"]})
    money, everyone = frozenset({"money"}), frozenset({"all"})
    assert policy.allows("/reports/any", money)
    assert not policy.allows("/reports/secret/index.html", money)
    assert not policy.allows("/reports/SECRET/index.html", money)
    assert policy.allows("/reports/open", everyone)
    assert not policy.allows("/reports/open-but-other", everyone)


def test_path_tricks_are_refused():
    assert not is_plain_path("/reports/open/../secret/")
    assert not is_plain_path("/sample-report//x")
    assert not is_plain_path("/a\\b")
    assert status(ADMIN, "/sample-report/%2e%2e/reports/sample-writeup/") == 400


def test_failed_group_lookup_closes_the_page():
    class Broken:
        def groups_of(self, email):
            raise TimeoutError

    c = TestClient(build_app(lambda headers: ADMIN, groups=Broken()))
    assert c.get("/sample-report/").status_code == 503
    assert c.get("/healthz").status_code == 200


def test_websocket_is_refused():
    sent = []

    async def send(message):
        sent.append(message)

    app = build_app(lambda headers: ADMIN)
    asyncio.run(app({"type": "websocket", "path": "/sample-report/", "headers": []}, None, send))
    assert sent == [{"type": "websocket.close", "code": 1008}]


def test_token_checks():
    key, other = ec.generate_private_key(ec.SECP256R1()), ec.generate_private_key(ec.SECP256R1())
    verify = jwt_verifier(lambda token: key.public_key(), "x-jwt", "portal", "https://issuer", ["ES256"])
    good = {"aud": "portal", "iss": "https://issuer", "exp": time.time() + 60, "email": "Admin@Example.com"}

    def result(claims, signer=key):
        return verify({"x-jwt": jwt.encode(claims, signer, algorithm="ES256")})

    assert result(good) == ADMIN
    assert result(good, other) is None
    assert result({**good, "aud": "another"}) is None
    assert result({**good, "iss": "https://evil"}) is None
    assert result({**good, "exp": time.time() - 60}) is None
    assert result({k: v for k, v in good.items() if k != "exp"}) is None
    assert verify({}) is None
    assert verify({"x-jwt": "garbage"}) is None
    assert verify({"x-user-email": ADMIN}) is None


def test_sample_report_data():
    c = client(ANALYST)
    body = c.get("/sample-report/api/data").json()
    assert len(body["rows"]) == 42
    assert body["data_as_of"] == "2026-01-14"
    assert c.get("/sample-report/api/data?date_from=2020-01-01&date_to=2020-01-02").json()["rows"] == []
    assert c.get("/sample-report/api/data?date_from=2020-01-01&date_to=2026-01-01").status_code == 422
    assert c.get("/sample-report/api/data?date_from=x").status_code == 422


@pytest.mark.parametrize(
    "change",
    [
        {"slug": "api"},
        {"slug": "Bad_Slug"},
        {"category": "none"},
        {"module": None},
        {"url": "https://x.example"},
        {"ab_verdict": "adopt"},
        {"description": "x" * 401},
        {"archived_dt": "2020-01-01"},
    ],
)
def test_bad_registry_entry_stops_the_start(tmp_path, change):
    raw = json.loads((ROOT / "registry.json").read_text(encoding="utf-8"))
    raw["items"][0] |= change
    (tmp_path / "registry.json").write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(ValueError):
        load_registry(tmp_path / "registry.json", ROOT / "reports")


def test_policy_for_a_missing_page_stops_the_start(tmp_path):
    for name in ("registry.json", "groups.yaml"):
        shutil.copy(ROOT / name, tmp_path)
    for name in ("reports", "public"):
        shutil.copytree(ROOT / name, tmp_path / name)
    (tmp_path / "access_policies.yaml").write_text('default: [tier-admin]\n"/typo": [tier-product]\n', encoding="utf-8")
    with pytest.raises(ValueError, match="do not exist"):
        build_app(lambda headers: ADMIN, root=tmp_path)
    with pytest.raises(ValueError, match="default"):
        Policy({"/reports": ["x"]})


def test_pages_use_relative_links():
    for page in [*ROOT.glob("dashboards/*/static/*.html")]:
        text = page.read_text(encoding="utf-8")
        assert "fetch('/api/" not in text and 'fetch("/api/' not in text, page


def test_shared_assets_match_the_skill():
    skill = ROOT.parent / ".claude/skills/de-dashboard-ui/assets"
    if not skill.is_dir():
        pytest.skip("the skill is not next to the portal")
    for source in skill.iterdir():
        assert (ROOT / "public/assets" / source.name).read_bytes() == source.read_bytes(), source.name
