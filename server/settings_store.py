import json

from server.config import get_openai_api_key, get_openai_base_url, get_openai_model, get_paths
from server.local_state import ensure_json_file_from_template


def _read_settings() -> dict:
    paths = get_paths()
    target = paths.llm_settings_file
    ensure_json_file_from_template(target, paths.llm_settings_template_file)
    with target.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _write_settings(payload: dict) -> None:
    target = get_paths().llm_settings_file
    with target.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2)


def get_user_settings(username: str) -> dict:
    payload = _read_settings()
    user_settings = payload.get("users", {}).get(username, {})
    return {
        "base_url": user_settings.get("base_url", get_openai_base_url()),
        "model": user_settings.get("model", get_openai_model()),
        "api_key": user_settings.get("api_key", get_openai_api_key()),
    }


def get_user_settings_summary(username: str) -> dict:
    settings = get_user_settings(username)
    return {
        "base_url": settings["base_url"],
        "model": settings["model"],
        "has_api_key": bool(settings["api_key"]),
    }


def update_user_settings(username: str, base_url: str, model: str, api_key: str | None) -> dict:
    payload = _read_settings()
    users = payload.setdefault("users", {})
    existing = users.get(username, {})
    users[username] = {
        "base_url": base_url.strip().rstrip("/") if base_url.strip() else get_openai_base_url(),
        "model": model.strip() if model.strip() else get_openai_model(),
        "api_key": existing.get("api_key", "") if api_key is None else api_key.strip(),
    }
    _write_settings(payload)
    return get_user_settings_summary(username)
