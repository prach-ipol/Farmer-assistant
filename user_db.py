"""Farmer accounts backed by MongoDB collection u_reg."""
from __future__ import annotations

from bson import ObjectId
from bson.errors import InvalidId
from werkzeug.security import check_password_hash, generate_password_hash

import mongo_db


def init_db() -> None:
    mongo_db.init_db()


def _norm_username(username: str) -> str:
    return username.strip().lower()


def username_exists(username: str) -> bool:
    u = _norm_username(username)
    return mongo_db.find_user_by_username(u) is not None


def create_user(
    first_name: str,
    middle_name: str,
    last_name: str,
    username: str,
    village: str,
    taluka: str,
    district: str,
    phone: str,
    password: str,
) -> str:
    h = generate_password_hash(password)
    uname = _norm_username(username)
    oid = mongo_db.insert_registration(
        first_name.strip(),
        middle_name.strip(),
        last_name.strip(),
        uname,
        village.strip(),
        taluka.strip(),
        district.strip(),
        phone.strip(),
        h,
    )
    return str(oid)


def verify_user(username: str, password: str) -> dict | None:
    u = _norm_username(username)
    row = mongo_db.find_user_by_username(u)
    if row is None:
        return None
    if not check_password_hash(row["password_hash"], password):
        return None
    parts = [row["first_name"]]
    if row.get("middle_name"):
        parts.append(row["middle_name"])
    parts.append(row["last_name"])
    display = " ".join(parts)
    return {
        "id": str(row["_id"]),
        "username": row["username"],
        "display_name": display,
        "phone": row.get("phone", ""),
        "village": row.get("village", ""),
        "taluka": row.get("taluka", ""),
        "district": row.get("district", ""),
    }


def get_public_user(user_id: str) -> dict | None:
    try:
        oid = ObjectId(user_id)
    except (InvalidId, TypeError):
        return None
    row = mongo_db.u_reg().find_one({"_id": oid})
    if row is None:
        return None
    parts = [row["first_name"]]
    if row.get("middle_name"):
        parts.append(row["middle_name"])
    parts.append(row["last_name"])
    return {
        "id": str(row["_id"]),
        "username": row["username"],
        "display_name": " ".join(parts),
    }
