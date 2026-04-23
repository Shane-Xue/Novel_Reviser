import json
from urllib import error, request

class LLMConfigurationError(RuntimeError):
    pass


class LLMRequestError(RuntimeError):
    pass


def request_review(prompt: str, provider_settings: dict) -> dict:
    api_key = provider_settings["api_key"]
    if not api_key:
        raise LLMConfigurationError("No API key is configured for this account.")

    payload = {
        "model": provider_settings["model"],
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": "You are a rigorous article reviewer and revision planner."},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.3,
    }

    req = request.Request(
        f"{provider_settings['base_url']}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with request.urlopen(req, timeout=90) as response:
            body = json.loads(response.read().decode("utf-8"))
    except (error.HTTPError, error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise LLMRequestError("The LLM request failed.") from exc

    try:
        content = body["choices"][0]["message"]["content"]
        parsed = json.loads(content)
    except (KeyError, IndexError, TypeError, json.JSONDecodeError) as exc:
        raise LLMRequestError("The LLM returned an invalid response.") from exc

    parsed["mode"] = "llm"
    return parsed
