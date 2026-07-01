from __future__ import annotations

import json
import os
import re
import secrets
from functools import wraps
from pathlib import Path

import joblib
import pandas as pd
from pymongo.errors import DuplicateKeyError
from flask import (
    Flask,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

import mongo_db
import user_db

ROOT = Path(__file__).resolve().parent
MODEL_PATH = ROOT / "model" / "best_model.joblib"
META_PATH = ROOT / "model" / "training_meta.json"

ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "Prachi@1207"

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", secrets.token_hex(32))
_bundle = None

user_db.init_db()


def get_bundle():
    global _bundle
    if _bundle is None:
        if not MODEL_PATH.is_file():
            raise FileNotFoundError(
                f"Model not found at {MODEL_PATH}. Run: python train_model.py"
            )
        _bundle = joblib.load(MODEL_PATH)
    return _bundle


def load_meta():
    if not META_PATH.is_file():
        return {}
    return json.loads(META_PATH.read_text(encoding="utf-8"))


def sanitize_next_url(raw: str | None) -> str:
    if not raw or not raw.startswith("/") or raw.startswith("//"):
        return ""
    return raw


def sanitize_anchor(raw: str | None) -> str:
    if raw and re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_-]*", raw):
        return raw
    return ""


def redirect_after_auth(next_url: str, anchor: str):
    base = next_url or url_for("index")
    if anchor:
        return redirect(base + "#" + anchor)
    return redirect(base)


def current_user():
    uid = session.get("user_id")
    if not uid:
        return None
    return user_db.get_public_user(str(uid))


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("admin"):
            if request.path.startswith("/api/"):
                return jsonify({"ok": False, "error": "Unauthorized"}), 401
            return redirect(url_for("admin_login", next=request.path))
        return view(*args, **kwargs)

    return wrapped


def user_required_api(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            return jsonify(
                {
                    "ok": False,
                    "error": "Please log in to get recommendations.",
                    "login_required": True,
                    "login_url": url_for("user_login"),
                }
            ), 401
        return view(*args, **kwargs)

    return wrapped


@app.route("/")
def index():
    return render_template("index.html", user=current_user())


@app.route("/login", methods=["GET", "POST"])
def user_login():
    err = None
    next_url = sanitize_next_url(
        request.args.get("next") or request.form.get("next")
    )
    anchor = sanitize_anchor(
        request.args.get("anchor") or request.form.get("anchor")
    )

    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""
        u = user_db.verify_user(username, password)
        mongo_db.log_login(
            username,
            u is not None,
            ip_address=request.remote_addr,
            user_agent=request.headers.get("User-Agent"),
            message=None if u else "invalid_credentials",
        )
        if u:
            session["user_id"] = u["id"]
            return redirect_after_auth(next_url or url_for("index"), anchor)
        err = "Invalid username or password."

    return render_template(
        "user_login.html",
        error=err,
        next_url=next_url,
        anchor=anchor,
    )


@app.route("/register", methods=["GET", "POST"])
def user_register():
    err = None
    next_url = sanitize_next_url(
        request.args.get("next") or request.form.get("next")
    )
    anchor = sanitize_anchor(
        request.args.get("anchor") or request.form.get("anchor")
    )

    if request.method == "POST":
        first = (request.form.get("first_name") or "").strip()
        middle = (request.form.get("middle_name") or "").strip()
        last = (request.form.get("last_name") or "").strip()
        username = (request.form.get("username") or "").strip()
        village = (request.form.get("village") or "").strip()
        taluka = (request.form.get("taluka") or "").strip()
        district = (request.form.get("district") or "").strip()
        phone = (request.form.get("phone") or "").strip()
        password = request.form.get("password") or ""
        confirm = request.form.get("confirm_password") or ""

        if not all([first, last, username, village, taluka, district, phone, password]):
            err = "Please fill all required fields."
        elif len(password) < 6:
            err = "Password must be at least 6 characters."
        elif password != confirm:
            err = "Passwords do not match."
        elif user_db.username_exists(username):
            err = "That username is already taken. Choose another or log in."
        else:
            try:
                uid = user_db.create_user(
                    first, middle, last, username, village, taluka, district, phone, password
                )
                session["user_id"] = uid
                return redirect_after_auth(next_url or url_for("index"), anchor)
            except DuplicateKeyError:
                err = "That username is already taken."
            except Exception:
                err = "Registration failed. Please try again."

    return render_template(
        "user_register.html",
        error=err,
        next_url=next_url,
        anchor=anchor,
    )


@app.route("/logout", methods=["POST"])
def user_logout():
    session.pop("user_id", None)
    return redirect(url_for("index"))


@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    err = None
    next_url = sanitize_next_url(
        request.args.get("next") or request.form.get("next")
    )

    if request.method == "POST":
        user = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""
        if user == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session["admin"] = True
            return redirect(next_url or url_for("admin_dashboard"))
        err = "Invalid username or password."

    return render_template("admin_login.html", error=err, next_url=next_url)


@app.route("/admin/logout", methods=["POST"])
def admin_logout():
    session.pop("admin", None)
    return redirect(url_for("admin_login"))


@app.route("/admin")
@admin_required
def admin_dashboard():
    return render_template("admin_dashboard.html", meta=load_meta())


@app.route("/api/summary")
@admin_required
def api_summary():
    return jsonify(load_meta())


@app.route("/api/predict", methods=["POST"])
@user_required_api
def predict():
    data = request.get_json(force=True, silent=True) or {}
    bundle = get_bundle()
    features = bundle["feature_columns"]

    missing = [f for f in features if f not in data]
    if missing:
        return jsonify({"ok": False, "error": f"Missing fields: {', '.join(missing)}"}), 400

    try:
        row = {f: float(data[f]) for f in features}
    except (TypeError, ValueError):
        return jsonify({"ok": False, "error": "All inputs must be numeric."}), 400

    X = pd.DataFrame([row], columns=features)
    model = bundle["model"]
    crop = model.predict(X)[0]
    proba = None
    if hasattr(model, "predict_proba"):
        probs = model.predict_proba(X)[0]
        classes = model.classes_
        proba = [
            {"crop": str(c), "probability": float(p)}
            for c, p in sorted(zip(classes, probs), key=lambda t: -t[1])
        ][:5]

    label = str(crop)
    try:
        mongo_db.save_user_crop_prediction(
            row,
            label,
            user_id=session.get("user_id"),
            algorithm=bundle.get("best_algorithm"),
        )
    except Exception as exc:
        app.logger.warning("Could not save prediction to MongoDB crop_data: %s", exc)

    return jsonify(
        {
            "ok": True,
            "recommended_crop": label,
            "algorithm": bundle.get("best_algorithm"),
            "top_predictions": proba,
        }
    )


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
