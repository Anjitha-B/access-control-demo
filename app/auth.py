import os

import jwt
from fastapi import Header, HTTPException
from jwt import PyJWKClient

JWKS_URL = f"{os.environ['SUPABASE_URL']}/auth/v1/.well-known/jwks.json"
_jwks = PyJWKClient(JWKS_URL)


def current_user(authorization: str | None = Header(default=None)) -> dict:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Not authenticated")
    token = authorization.removeprefix("Bearer ")
    try:
        key = _jwks.get_signing_key_from_jwt(token).key
        claims = jwt.decode(token, key, algorithms=["ES256", "RS256"],
                            audience="authenticated")
    except jwt.PyJWTError:
        raise HTTPException(401, "Invalid token")
    return {"id": claims["sub"], "token": token}
