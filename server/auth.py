import base64
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import json
import os
import secrets
import time
from http import cookies

from server.config import get_paths, get_session_secret
from server.local_state import ensure_json_file_from_template


SESSION_COOKIE = "novel_reviser_session"
SESSION_TTL_SECONDS = 60 * 60 * 12
SESSIONS = {}


def load_users() -> dict:
    paths = get_paths()
    ensure_json_file_from_template(paths.users_file, paths.users_template_file)
    with paths.users_file.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)
    return {user["username"]: user for user in payload["users"]}


def parse_expiration(value: str | None) -> datetime | None:
    if not value:
        return None

    normalized = value.strip()
    if not normalized:
        return None

    if normalized.endswith("Z"):
        normalized = normalized[:-1] + "+00:00"

    return datetime.fromisoformat(normalized)


def is_user_expired(user: dict) -> bool:
    expires_at = parse_expiration(user.get("expires_at"))
    if not expires_at:
        return False

    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    return expires_at <= datetime.now(timezone.utc)


def get_user(username: str) -> dict | None:
    return load_users().get(username)


def hash_password(password: str, salt: str) -> str:
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        base64.b64decode(salt.encode("utf-8")),
        120000,
    )
    return base64.b64encode(digest).decode("utf-8")


def verify_user(username: str, password: str) -> bool:
    user = get_user(username)
    if not user:
        return False
    if is_user_expired(user):
        return False
    expected = user["password_hash"]
    actual = hash_password(password, user["salt"])
    return hmac.compare_digest(expected, actual)


def create_session(username: str) -> str:
    token = secrets.token_urlsafe(32)
    signature = hmac.new(
        get_session_secret().encode("utf-8"),
        token.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    session_id = f"{token}.{signature}"
    SESSIONS[session_id] = {"username": username, "expires_at": time.time() + SESSION_TTL_SECONDS}
    return session_id


def session_cookie_header(session_id: str) -> str:
    jar = cookies.SimpleCookie()
    jar[SESSION_COOKIE] = session_id
    jar[SESSION_COOKIE]["httponly"] = True
    jar[SESSION_COOKIE]["samesite"] = "Lax"
    jar[SESSION_COOKIE]["path"] = "/"
    jar[SESSION_COOKIE]["max-age"] = str(SESSION_TTL_SECONDS)
    if os.getenv("COOKIE_SECURE", "0").lower() in {"1", "true", "yes"}:
        jar[SESSION_COOKIE]["secure"] = True
    return jar.output(header="").strip()


def clear_session_cookie_header() -> str:
    jar = cookies.SimpleCookie()
    jar[SESSION_COOKIE] = ""
    jar[SESSION_COOKIE]["httponly"] = True
    jar[SESSION_COOKIE]["samesite"] = "Lax"
    jar[SESSION_COOKIE]["path"] = "/"
    jar[SESSION_COOKIE]["max-age"] = "0"
    return jar.output(header="").strip()


def get_current_user(handler):
    cookie_header = handler.headers.get("Cookie", "")
    if not cookie_header:
        return None

    jar = cookies.SimpleCookie()
    jar.load(cookie_header)
    morsel = jar.get(SESSION_COOKIE)
    if not morsel:
        return None

    session_id = morsel.value
    session = SESSIONS.get(session_id)
    if not session:
        return None

    if session["expires_at"] < time.time():
        SESSIONS.pop(session_id, None)
        return None

    user = get_user(session["username"])
    if not user or is_user_expired(user):
        SESSIONS.pop(session_id, None)
        return None

    token, _, signature = session_id.partition(".")
    expected_signature = hmac.new(
        get_session_secret().encode("utf-8"),
        token.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    if not hmac.compare_digest(signature, expected_signature):
        SESSIONS.pop(session_id, None)
        return None

    return session["username"]


def destroy_current_session(handler) -> None:
    cookie_header = handler.headers.get("Cookie", "")
    if not cookie_header:
        return
    jar = cookies.SimpleCookie()
    jar.load(cookie_header)
    morsel = jar.get(SESSION_COOKIE)
    if morsel:
        SESSIONS.pop(morsel.value, None)


def generate_user_record(username: str, password: str, role: str = "member") -> dict:
    salt = base64.b64encode(secrets.token_bytes(16)).decode("utf-8")
    return {
        "username": username,
        "role": role,
        "salt": salt,
        "password_hash": hash_password(password, salt),
    }


def with_expiration(user: dict, expires_at: datetime | None) -> dict:
    enriched = dict(user)
    if expires_at is None:
        enriched.pop("expires_at", None)
    else:
        enriched["expires_at"] = expires_at.astimezone(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    return enriched


def parse_expiry_spec(spec: str | None) -> datetime | None:
    if spec is None:
        return None

    normalized = spec.strip()
    if not normalized or normalized.lower() in {"none", "never"}:
        return None

    if normalized.endswith("h") and normalized[:-1].isdigit():
        return datetime.now(timezone.utc) + timedelta(hours=int(normalized[:-1]))
    if normalized.endswith("d") and normalized[:-1].isdigit():
        return datetime.now(timezone.utc) + timedelta(days=int(normalized[:-1]))
    if normalized.endswith("m") and normalized[:-1].isdigit():
        return datetime.now(timezone.utc) + timedelta(minutes=int(normalized[:-1]))

    expires_at = parse_expiration(normalized)
    if expires_at is None:
        return None
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    return expires_at.astimezone(timezone.utc)
