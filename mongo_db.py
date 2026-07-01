"""MongoDB connection and collections for crop_recmd_proj."""
from __future__ import annotations

import os
from datetime import datetime, timezone
from typing import Any

from bson import ObjectId
from pymongo import MongoClient
from pymongo.collection import Collection
from pymongo.database import Database

MONGO_URI = os.environ.get("MONGO_URI", "mongodb://localhost:27017/")
DB_NAME = os.environ.get("MONGO_DB", "crop_recmd_proj")

_client: MongoClient | None = None


def get_client() -> MongoClient:
    global _client
    if _client is None:
        _client = MongoClient(MONGO_URI)
    return _client


def get_db() -> Database:
    return get_client()[DB_NAME]


def crop_data() -> Collection:
    return get_db()["crop_data"]


def u_reg() -> Collection:
    return get_db()["u_reg"]


def u_log() -> Collection:
    return get_db()["u_log"]


def init_db() -> None:
    """Ensure indexes for registration and fast lookups."""
    u_reg().create_index("username", unique=True)
    u_log().create_index("login_at")


def insert_registration(
    first_name: str,
    middle_name: str,
    last_name: str,
    username: str,
    village: str,
    taluka: str,
    district: str,
    phone: str,
    password_hash: str,
) -> ObjectId:
    doc = {
        "first_name": first_name,
        "middle_name": middle_name,
        "last_name": last_name,
        "username": username,
        "village": village,
        "taluka": taluka,
        "district": district,
        "phone": phone,
        "password_hash": password_hash,
        "created_at": datetime.now(timezone.utc),
    }
    res = u_reg().insert_one(doc)
    return res.inserted_id


def find_user_by_username(username_normalized: str) -> dict[str, Any] | None:
    return u_reg().find_one({"username": username_normalized})


def log_login(
    username_attempt: str,
    success: bool,
    *,
    ip_address: str | None,
    user_agent: str | None,
    message: str | None = None,
) -> None:
    doc = {
        "username": username_attempt,
        "success": success,
        "login_at": datetime.now(timezone.utc),
        "ip_address": ip_address or "",
        "user_agent": (user_agent or "")[:500],
    }
    if message:
        doc["message"] = message[:500]
    u_log().insert_one(doc)


def save_user_crop_prediction(
    features: dict[str, float],
    label: str,
    *,
    user_id: str | None,
    algorithm: str | None = None,
) -> None:
    """Append one row compatible with training fields + label (predicted crop)."""
    doc = {
        "N": float(features["N"]),
        "P": float(features["P"]),
        "K": float(features["K"]),
        "temperature": float(features["temperature"]),
        "humidity": float(features["humidity"]),
        "ph": float(features["ph"]),
        "rainfall": float(features["rainfall"]),
        "label": label,
        "source": "web_app",
        "user_id": user_id,
        "algorithm": algorithm,
        "saved_at": datetime.now(timezone.utc),
    }
    crop_data().insert_one(doc)
