import asyncio
from dataclasses import dataclass
from uuid import UUID

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import PyJWKClient

from app.config import Settings, load_settings
from app.db import require_pool
from app.service import ensure_workspace

bearer = HTTPBearer(auto_error=False)
_jwks: PyJWKClient | None = None
_jwks_url: str | None = None


@dataclass(frozen=True)
class CurrentUser:
    id: UUID
    email: str | None
    workspace_id: UUID
    workspace_name: str


def _jwks_client(settings: Settings) -> PyJWKClient:
    global _jwks, _jwks_url
    url = f"{settings.supabase_url}/auth/v1/.well-known/jwks.json"
    if _jwks is None or _jwks_url != url:
        _jwks = PyJWKClient(url, lifespan=300)
        _jwks_url = url
    return _jwks


async def verify_supabase_jwt(token: str, settings: Settings) -> dict:
    if not settings.auth_configured:
        raise HTTPException(status_code=503, detail="Supabase auth is not configured")
    if not token or len(token) > 8000:
        raise HTTPException(status_code=401, detail="Invalid token")
    try:
        header = jwt.get_unverified_header(token)
    except jwt.PyJWTError as exc:
        raise HTTPException(status_code=401, detail="Invalid token") from exc
    algorithm = header.get("alg")
    try:
        if algorithm == "HS256":
            if not settings.supabase_jwt_secret:
                raise HTTPException(
                    status_code=503,
                    detail="This Supabase project signs tokens with HS256. Set SUPABASE_JWT_SECRET.",
                )
            claims = jwt.decode(
                token,
                settings.supabase_jwt_secret,
                algorithms=["HS256"],
                audience="authenticated",
                issuer=settings.issuer,
                leeway=10,
                options={"require": ["exp", "sub", "iss", "aud"]},
            )
        elif algorithm in {"ES256", "RS256"}:
            signing_key = await asyncio.to_thread(
                _jwks_client(settings).get_signing_key_from_jwt, token
            )
            claims = jwt.decode(
                token,
                signing_key.key,
                algorithms=[algorithm],
                audience="authenticated",
                issuer=settings.issuer,
                leeway=10,
                options={"require": ["exp", "sub", "iss", "aud"]},
            )
        else:
            raise HTTPException(status_code=401, detail="Invalid token")
    except HTTPException:
        raise
    except jwt.PyJWTError as exc:
        raise HTTPException(status_code=401, detail="Invalid token") from exc
    if claims.get("role") != "authenticated":
        raise HTTPException(status_code=401, detail="Invalid token")
    return claims


def signing_mode(settings: Settings) -> str:
    """Report whether this project publishes asymmetric keys. Does not print key material."""
    import json
    from urllib.request import urlopen

    if not settings.auth_configured:
        return "SUPABASE_URL is empty"
    url = f"{settings.supabase_url}/auth/v1/.well-known/jwks.json"
    try:
        with urlopen(url, timeout=10) as response:
            payload = json.load(response)
    except Exception as exc:
        return f"Could not read the JWKS endpoint ({exc.__class__.__name__})"
    keys = payload.get("keys") if isinstance(payload, dict) else None
    algorithms = (
        sorted(str(key.get("alg")) for key in keys if isinstance(key, dict) and key.get("alg"))
        if isinstance(keys, list)
        else []
    )
    secret = "SUPABASE_JWT_SECRET is set" if settings.supabase_jwt_secret else "SUPABASE_JWT_SECRET is empty"
    if not algorithms:
        return f"No asymmetric keys published. Use the legacy HS256 secret. {secret}."
    return f"JWKS algorithms: {', '.join(algorithms)}. {secret}."


def main() -> None:
    print(signing_mode(load_settings()))


if __name__ == "__main__":
    main()


async def current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    settings: Settings = Depends(load_settings),
) -> CurrentUser:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=401, detail="Authentication required")
    claims = await verify_supabase_jwt(credentials.credentials, settings)
    try:
        user_id = UUID(str(claims["sub"]))
    except ValueError as exc:
        raise HTTPException(status_code=401, detail="Invalid token") from exc
    email = claims.get("email")
    email = email if isinstance(email, str) and email else None
    async with require_pool().acquire() as conn:
        workspace_id, workspace_name = await ensure_workspace(conn, user_id, email)
    return CurrentUser(user_id, email, workspace_id, workspace_name)
