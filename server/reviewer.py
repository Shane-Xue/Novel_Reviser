from server.config import allow_heuristic_fallback
from server.criteria import build_prompt, load_criteria
from server.heuristics import heuristic_review
from server.llm_client import LLMConfigurationError, LLMRequestError, request_review
from server.settings_store import get_user_settings


def review_article(article: str, username: str) -> dict:
    criteria = load_criteria()
    prompt = build_prompt(article, criteria)
    provider_settings = get_user_settings(username)

    try:
        review = request_review(prompt, provider_settings)
    except (LLMConfigurationError, LLMRequestError) as exc:
        if not allow_heuristic_fallback():
            raise
        review = heuristic_review(article, criteria)
        review["fallback_reason"] = str(exc)

    return {"criteria": criteria, "review": review}
