# Starter BI portal

**English** · [Русский](README.ru.md)

A minimal working host for reports: one login, one catalog, access closed by default. The rules and the order of work are in the skill `.claude/skills/de-bi-portal/SKILL.md`.

## Run it on your computer

**Mac and Linux**

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
python -m pytest -q
python dev_server.py                                  # http://127.0.0.1:8080
DEV_USER=analyst@example.com python dev_server.py     # another person, another catalog
```

**Windows (PowerShell)**

```powershell
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m pytest -q
.venv\Scripts\python dev_server.py                     # http://127.0.0.1:8080
$env:DEV_USER = "analyst@example.com"                  # another person, another catalog
.venv\Scripts\python dev_server.py
Remove-Item Env:DEV_USER
```

`dev_server.py` signs in an invented user. It listens on your computer only and is not copied into the Docker image.

## What to replace with your own

| Where | What |
|---|---|
| `portal_host/warehouse.py` | your warehouse driver instead of the demo SQLite database |
| `portal_host/access.py`, class `GroupFile` | your directory service: Entra ID, Google Groups, Okta, LDAP |
| `access_policies.yaml`, `groups.yaml` | your access tiers |
| `registry.json`, `dashboards/`, `reports/` | your reports instead of the examples |

## Run it in a container

A proxy in front of the portal must check the login and pass a **signed** JWT. The portal does not start without the required variables:

| Variable | Meaning |
|---|---|
| `AUTH_JWT_HEADER` | the header with the token, for example `Authorization`, `Cf-Access-Jwt-Assertion`, `X-Goog-IAP-JWT-Assertion` |
| `AUTH_JWKS_URL` | the address of the proxy's public keys |
| `AUTH_JWT_AUDIENCE` | whom the token is issued for |
| `AUTH_JWT_ISSUER` | who issued the token |
| `AUTH_JWT_ALGORITHMS` | optional, `RS256,ES256` by default |
| `AUTH_EMAIL_CLAIM` | optional, `email` by default |
| `AUTH_LOGOUT_URL` | optional, the logout address |

The AWS load balancer (ALB) does not publish its keys as JWKS. It needs its own key function in `portal_host/auth.py`.

## Limits

- On Windows and Mac the portal runs for development only. Open it to people from a Linux container: Windows reads file names in its own way, and the path access rules were not checked there.
- The portal closes WebSocket connections: there is no access check for them.
- `startup` and `lifespan` events inside reports do not fire. Create clients on first use.
- The portal reads data with its own identity, so `access_policies.yaml` is the only protection between a person and the report's data.
