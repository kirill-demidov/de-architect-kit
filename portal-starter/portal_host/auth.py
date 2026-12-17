"""Verify the signed token that the authentication proxy adds to every request.

A plain e-mail header is never trusted: anyone who reaches the host directly could write it.
"""

from __future__ import annotations

import os
from collections.abc import Callable, Mapping

import jwt

# Takes lower-case request headers, returns the verified e-mail or None.
Verifier = Callable[[Mapping[str, str]], str | None]


def jwt_verifier_from_env() -> Verifier:
    """Build the production verifier. A missing setting stops the start-up."""
    header = os.environ["AUTH_JWT_HEADER"].lower()
    audience = os.environ["AUTH_JWT_AUDIENCE"]
    issuer = os.environ["AUTH_JWT_ISSUER"]
    algorithms = os.environ.get("AUTH_JWT_ALGORITHMS", "RS256,ES256").split(",")
    email_claim = os.environ.get("AUTH_EMAIL_CLAIM", "email")
    if any(name.startswith("HS") or name.lower() == "none" for name in algorithms):
        raise ValueError("AUTH_JWT_ALGORITHMS accepts public-key algorithms only")
    keys = jwt.PyJWKClient(os.environ["AUTH_JWKS_URL"], timeout=5)
    return jwt_verifier(
        lambda token: keys.get_signing_key_from_jwt(token).key,
        header, audience, issuer, algorithms, email_claim,
    )


def jwt_verifier(
    key_for: Callable[[str], object],
    header: str,
    audience: str,
    issuer: str,
    algorithms: list[str],
    email_claim: str = "email",
) -> Verifier:
    def verify(headers: Mapping[str, str]) -> str | None:
        token = headers.get(header, "").removeprefix("Bearer ").strip()
        if not token:
            return None
        try:
            claims = jwt.decode(
                token, key_for(token), algorithms=algorithms, audience=audience, issuer=issuer,
                options={"require": ["exp", "aud", "iss"]},
            )
        except jwt.PyJWKClientConnectionError:
            raise
        except jwt.PyJWTError:
            return None
        email = claims.get(email_claim)
        return email.lower() if isinstance(email, str) and "@" in email else None

    return verify
