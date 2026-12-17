import base64
import binascii
import hashlib
import hmac
import os
import secrets
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import HTTPException

ITERATIONS = 600_000
ISSUER = "balandin-coursework"
TOKEN_MINUTES = 60


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, ITERATIONS)
    return "$".join(
        (
            "pbkdf2_sha256",
            str(ITERATIONS),
            base64.b64encode(salt).decode(),
            base64.b64encode(digest).decode(),
        )
    )


def verify_password(password: str, stored_hash: str | None) -> bool:
    valid = False
    salt = bytes(16)
    expected = bytes(32)
    if stored_hash:
        try:
            scheme, rounds, encoded_salt, encoded_digest = stored_hash.split("$")
            if scheme == "pbkdf2_sha256" and rounds == str(ITERATIONS):
                decoded_salt = base64.b64decode(encoded_salt, validate=True)
                decoded_digest = base64.b64decode(encoded_digest, validate=True)
                if len(decoded_salt) == 16 and len(decoded_digest) == 32:
                    salt, expected, valid = decoded_salt, decoded_digest, True
        except (ValueError, binascii.Error):
            pass
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, ITERATIONS)
    return hmac.compare_digest(digest, expected) and valid


def signing_key() -> str:
    key = os.getenv("JWT_SECRET", "")
    if len(key.encode()) < 32:
        raise HTTPException(503, "Задайте случайный JWT_SECRET длиной не менее 32 байт")
    return key


def issue_token(user_id: int) -> str:
    now = datetime.now(timezone.utc)
    claims = {
        "sub": str(user_id),
        "iss": ISSUER,
        "iat": now,
        "exp": now + timedelta(minutes=TOKEN_MINUTES),
    }
    return jwt.encode(claims, signing_key(), algorithm="HS256")


def token_subject(token: str) -> int | None:
    try:
        claims = jwt.decode(
            token,
            signing_key(),
            algorithms=["HS256"],
            issuer=ISSUER,
            options={"require": ["sub", "iss", "iat", "exp"]},
        )
        subject = int(claims["sub"])
        if 0 < subject <= 9223372036854775807:
            return subject
    except (jwt.InvalidTokenError, ValueError):
        return None
    return None
