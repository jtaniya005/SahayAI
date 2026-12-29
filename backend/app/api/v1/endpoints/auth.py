"""Authentication and citizen profile endpoints."""

from __future__ import annotations

from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import require_user
from app.core import config
from app.core.security import create_access_token, hash_password, verify_password
from app.db import database as db
from app.schemas.auth import LoginBody, RegisterBody
from app.schemas.profile import Profile

router = APIRouter(tags=["Auth & Profile"])


@router.post("/auth/register", status_code=status.HTTP_201_CREATED)
def register(body: RegisterBody):
    email = body.email.strip().lower()
    if "@" not in email or "." not in email.split("@")[-1]:
        raise HTTPException(status_code=400, detail="Invalid email address.")
    name = body.name.strip()
    if not name:
        raise HTTPException(status_code=400, detail="Name is required.")

    now = db.utc_now()
    user_id = db.new_id("usr")
    role = (
        "admin"
        if config.ADMIN_BOOTSTRAP_EMAIL and email == config.ADMIN_BOOTSTRAP_EMAIL
        else "citizen"
    )
    pwd_hash = hash_password(body.password)

    with db.get_conn() as conn:
        exists = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
        if exists:
            raise HTTPException(status_code=409, detail="An account with this email already exists.")
        conn.execute(
            """
            INSERT INTO users (id, name, email, password_hash, role, citizen_group, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (user_id, name, email, pwd_hash, role, body.group or "student", now, now),
        )
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()

    db.log_audit("user_registered", email, "user", user_id, f"role={role}")
    token = create_access_token(user_id, email, role)
    return {"access_token": token, "token_type": "bearer", "user": db.row_to_public_user(row)}


@router.post("/auth/login")
def login(body: LoginBody):
    email = body.email.strip().lower()
    with db.get_conn() as conn:
        row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    if not row or not verify_password(body.password, row["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    token = create_access_token(row["id"], row["email"], row["role"])
    return {"access_token": token, "token_type": "bearer", "user": db.row_to_public_user(row)}


@router.get("/auth/me")
def get_me(user: Dict[str, Any] = Depends(require_user)):
    return user


@router.put("/profile")
def update_profile(profile: Profile, user: Dict[str, Any] = Depends(require_user)):
    now = db.utc_now()
    data = profile.model_dump(exclude_unset=True)
    with db.get_conn() as conn:
        conn.execute(
            """
            UPDATE users
            SET citizen_group = COALESCE(?, citizen_group),
                domicile = COALESCE(?, domicile),
                course = COALESCE(?, course),
                income = ?,
                marks = ?,
                age = ?,
                gender = ?,
                category = ?,
                occupation = ?,
                is_disabled = ?,
                land_acres = ?,
                updated_at = ?
            WHERE id = ?
            """,
            (
                data.get("group"),
                data.get("domicile"),
                data.get("course"),
                data.get("income"),
                data.get("marks"),
                data.get("age"),
                data.get("gender"),
                data.get("category"),
                data.get("occupation"),
                int(data["is_disabled"]) if data.get("is_disabled") is not None else None,
                data.get("land_acres"),
                now,
                user["id"],
            ),
        )
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user["id"],)).fetchone()
    return db.row_to_public_user(row)
