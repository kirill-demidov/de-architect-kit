"""Production entry point. It has no local bypass on purpose; see dev_server.py."""

from portal_host.app import build_app
from portal_host.auth import jwt_verifier_from_env

app = build_app(jwt_verifier_from_env())
