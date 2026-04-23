import json
from http import HTTPStatus
from urllib.parse import urlparse

from server.auth import (
    clear_session_cookie_header,
    create_session,
    destroy_current_session,
    get_current_user,
    session_cookie_header,
    verify_user,
)
from server.config import get_paths
from server.criteria import load_criteria
from server.http_utils import read_json_body, send_json, send_text
from server.llm_client import LLMConfigurationError, LLMRequestError
from server.reviewer import review_article
from server.settings_store import get_user_settings_summary, update_user_settings


STATIC_TYPES = {
    "/styles.css": ("styles.css", "text/css; charset=utf-8"),
    "/app.js": ("app.js", "application/javascript; charset=utf-8"),
    "/login.js": ("login.js", "application/javascript; charset=utf-8"),
}


def handle_get(handler) -> None:
    path = urlparse(handler.path).path

    if path == "/":
        if get_current_user(handler):
            return serve_static(handler, "index.html", "text/html; charset=utf-8")
        return serve_static(handler, "login.html", "text/html; charset=utf-8")

    if path == "/login":
        if get_current_user(handler):
            return serve_static(handler, "index.html", "text/html; charset=utf-8")
        return serve_static(handler, "login.html", "text/html; charset=utf-8")

    if path == "/app":
        if not require_auth(handler):
            return
        return serve_static(handler, "index.html", "text/html; charset=utf-8")

    if path in STATIC_TYPES:
        filename, content_type = STATIC_TYPES[path]
        return serve_static(handler, filename, content_type)

    if path == "/api/session":
        user = get_current_user(handler)
        return send_json(handler, {"authenticated": bool(user), "username": user})

    if path == "/api/criteria":
        if not require_auth(handler):
            return
        return send_json(handler, load_criteria())

    if path == "/api/settings":
        if not require_auth(handler):
            return
        username = get_current_user(handler)
        return send_json(handler, get_user_settings_summary(username))

    handler.send_error(HTTPStatus.NOT_FOUND, "Not Found")


def handle_post(handler) -> None:
    path = urlparse(handler.path).path

    if path == "/api/login":
        return login(handler)

    if path == "/api/logout":
        return logout(handler)

    if path == "/api/review":
        if not require_auth(handler):
            return
        return review(handler)

    if path == "/api/settings":
        if not require_auth(handler):
            return
        return update_settings(handler)

    handler.send_error(HTTPStatus.NOT_FOUND, "Not Found")


def login(handler) -> None:
    try:
        payload = read_json_body(handler)
    except json.JSONDecodeError:
        return send_json(handler, {"error": "Invalid JSON body."}, status=HTTPStatus.BAD_REQUEST)

    username = (payload.get("username") or "").strip()
    password = payload.get("password") or ""

    if not username or not password:
        return send_json(handler, {"error": "Username and password are required."}, status=HTTPStatus.BAD_REQUEST)

    if not verify_user(username, password):
        return send_json(handler, {"error": "Invalid credentials."}, status=HTTPStatus.UNAUTHORIZED)

    session_id = create_session(username)
    send_json(
        handler,
        {"ok": True, "username": username},
        extra_headers={"Set-Cookie": session_cookie_header(session_id)},
    )


def logout(handler) -> None:
    destroy_current_session(handler)
    send_json(
        handler,
        {"ok": True},
        extra_headers={"Set-Cookie": clear_session_cookie_header()},
    )


def review(handler) -> None:
    try:
        payload = read_json_body(handler)
    except json.JSONDecodeError:
        return send_json(handler, {"error": "Invalid JSON body."}, status=HTTPStatus.BAD_REQUEST)

    article = (payload.get("article") or "").strip()
    if not article:
        return send_json(handler, {"error": "Article text is required."}, status=HTTPStatus.BAD_REQUEST)

    username = get_current_user(handler)
    try:
        payload = review_article(article, username)
    except LLMConfigurationError as exc:
        return send_json(handler, {"error": str(exc)}, status=HTTPStatus.SERVICE_UNAVAILABLE)
    except LLMRequestError as exc:
        return send_json(handler, {"error": str(exc)}, status=HTTPStatus.BAD_GATEWAY)

    return send_json(handler, payload)


def update_settings(handler) -> None:
    try:
        payload = read_json_body(handler)
    except json.JSONDecodeError:
        return send_json(handler, {"error": "Invalid JSON body."}, status=HTTPStatus.BAD_REQUEST)

    base_url = payload.get("base_url", "")
    model = payload.get("model", "")
    api_key = payload["api_key"] if "api_key" in payload else None
    username = get_current_user(handler)

    settings = update_user_settings(username, base_url, model, api_key)
    return send_json(handler, settings)


def require_auth(handler) -> bool:
    if get_current_user(handler):
        return True
    send_json(handler, {"error": "Authentication required."}, status=HTTPStatus.UNAUTHORIZED)
    return False


def serve_static(handler, filename: str, content_type: str) -> None:
    target = get_paths().static_dir / filename
    if not target.exists():
        handler.send_error(HTTPStatus.NOT_FOUND, "Not Found")
        return
    send_text(handler, target.read_text(encoding="utf-8"), content_type=content_type)
