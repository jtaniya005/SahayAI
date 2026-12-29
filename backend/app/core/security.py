"""Password hashing (stdlib scrypt) and signed HS256 JWT helpers."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
from typing import Any, Dict, Optional

from app.core import config
from app.db.database import get_conn, new_id, utc_now


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    dk = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt.encode("utf-8"),
        n=2**14,
        r=8,
        p=1,
        dklen=32,
    )
    return f"scrypt${salt}${base64.urlsafe_b64encode(dk).decode('ascii')}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        scheme, salt, b64_hash = stored_hash.split("$", 2)
        if scheme != "scrypt":
            return False
        dk = hashlib.scrypt(
            password.encode("utf-8"),
            salt=salt.encode("utf-8"),
            n=2**14,
            r=8,
            p=1,
            dklen=32,
        )
        candidate = base64.urlsafe_b64encode(dk).decode("ascii")
        return hmac.compare_digest(candidate, b64_hash)
    except Exception:
        return False


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(data: str) -> bytes:
    pad = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + pad)


def create_access_token(user_id: str, email: str, role: str) -> str:
    now = int(time.time())
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {
        "sub": user_id,
        "email": email,
        "role": role,
        "iat": now,
        "exp": now + config.JWT_EXPIRE_MINUTES * 60,
    }
    head_b64 = _b64url_encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    pay_b64 = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    signing_input = f"{head_b64}.{pay_b64}".encode("ascii")
    sig = hmac.new(config.JWT_SECRET_KEY.encode("utf-8"), signing_input, hashlib.sha256).digest()
    return f"{head_b64}.{pay_b64}.{_b64url_encode(sig)}"


def decode_access_token(token: str) -> Optional[Dict[str, Any]]:
    try:
        parts = token.split(".")
        if len(parts) != 3:
            return None
        head_b64, pay_b64, sig_b64 = parts
        signing_input = f"{head_b64}.{pay_b64}".encode("ascii")
        expected_sig = hmac.new(
            config.JWT_SECRET_KEY.encode("utf-8"), signing_input, hashlib.sha256
        ).digest()
        if not hmac.compare_digest(_b64url_encode(expected_sig), sig_b64):
            return None
        payload = json.loads(_b64url_decode(pay_b64).decode("utf-8"))
        if int(payload.get("exp", 0)) < int(time.time()):
            return None
        return payload
    except Exception:
        return None


def bootstrap_admin_if_configured() -> None:
    if not config.ADMIN_BOOTSTRAP_EMAIL or not config.ADMIN_BOOTSTRAP_PASSWORD:
        return
    if len(config.ADMIN_BOOTSTRAP_PASSWORD) < 8:
        return
    now = utc_now()
    with get_conn() as conn:
        existing = conn.execute(
            "SELECT id, role FROM users WHERE email = ?",
            (config.ADMIN_BOOTSTRAP_EMAIL,),
        ).fetchone()
        if existing:
            if existing["role"] != "admin":
                conn.execute(
                    "UPDATE users SET role = 'admin', updated_at = ? WHERE id = ?",
                    (now, existing["id"]),
                )
            return
        conn.execute(
            """
            INSERT INTO users (id, name, email, password_hash, role, citizen_group, created_at, updated_at)
            VALUES (?, ?, ?, ?, 'admin', 'citizen', ?, ?)
            """,
            (
                new_id("usr"),
                "SahayAI Admin",
                config.ADMIN_BOOTSTRAP_EMAIL,
                hash_password(config.ADMIN_BOOTSTRAP_PASSWORD),
                now,
                now,
            ),
        )
