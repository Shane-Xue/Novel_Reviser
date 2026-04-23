import os
import json
from pathlib import Path

from server.models import Paths
from server.local_state import ensure_json_file_from_template


ROOT = Path(__file__).resolve().parent.parent


def get_paths() -> Paths:
    return Paths(
        root=ROOT,
        static_dir=ROOT / "static",
        criteria_file=ROOT / "criteria" / "review_criteria.json",
        prompt_file=ROOT / "criteria" / "review_prompt.txt",
        users_file=ROOT / "auth" / "users.json",
        users_template_file=ROOT / "auth" / "users_template.json",
        llm_settings_file=ROOT / "auth" / "llm_settings.json",
        llm_settings_template_file=ROOT / "auth" / "llm_settings_template.json",
        runtime_config_file=ROOT / "config" / "runtime.json",
        runtime_config_template_file=ROOT / "config" / "runtime_template.json",
    )


def _load_runtime_config() -> dict:
    paths = get_paths()
    ensure_json_file_from_template(paths.runtime_config_file, paths.runtime_config_template_file)
    with paths.runtime_config_file.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def get_runtime_config() -> dict:
    return _load_runtime_config()


def get_server_host() -> str:
    return os.getenv("HOST", get_runtime_config()["server"]["host"])


def get_port() -> int:
    return int(os.getenv("PORT", str(get_runtime_config()["server"]["port"])))


def get_ipv4_fallback_host() -> str:
    return get_runtime_config()["server"]["ipv4_fallback_host"]


def prefer_dual_stack() -> bool:
    return str(os.getenv("PREFER_DUAL_STACK", str(get_runtime_config()["server"]["prefer_dual_stack"]))).lower() in {"1", "true", "yes"}


def get_openai_base_url() -> str:
    return os.getenv("OPENAI_BASE_URL", get_runtime_config()["llm"]["default_base_url"]).rstrip("/")


def get_openai_model() -> str:
    return os.getenv("OPENAI_MODEL", get_runtime_config()["llm"]["default_model"])


def get_openai_api_key() -> str:
    return os.getenv("OPENAI_API_KEY", get_runtime_config()["llm"]["default_api_key"])


def get_session_secret() -> str:
    return os.getenv("SESSION_SECRET", get_runtime_config()["auth"]["session_secret"])


def allow_heuristic_fallback() -> bool:
    return os.getenv("ALLOW_HEURISTIC_FALLBACK", str(get_runtime_config()["llm"]["allow_heuristic_fallback"])).lower() in {"1", "true", "yes"}
