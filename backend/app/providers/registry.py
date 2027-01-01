import json
from pathlib import Path

import httpx

from app.config import PROVIDER_PATH

PROVIDERS = {
    "openai": "https://api.openai.com/v1/models",
    "xai": "https://api.x.ai/v1/models",
    "anthropic": "https://api.anthropic.com/v1/models",
}


def _read() -> dict:
    if not PROVIDER_PATH.exists():
        return {"provider": "demonstration", "model": "", "api_key": ""}
    return json.loads(PROVIDER_PATH.read_text(encoding="utf-8"))


def public_config() -> dict:
    data = _read()
    key = data.get("api_key") or ""
    return {
        "provider": data.get("provider") or "demonstration",
        "model": data.get("model") or "",
        "configured": bool(key) and data.get("provider") != "demonstration",
        "api_key_masked": ("*" * 8 + key[-4:]) if len(key) >= 4 else "",
        "demonstration_mode": not bool(key) or data.get("provider") == "demonstration",
    }


def save_config(provider: str, model: str, api_key: str | None) -> dict:
    current = _read()
    if api_key is None or api_key == "":
        api_key = current.get("api_key") or ""
    PROVIDER_PATH.parent.mkdir(parents=True, exist_ok=True)
    PROVIDER_PATH.write_text(
        json.dumps({"provider": provider, "model": model, "api_key": api_key}),
        encoding="utf-8",
    )
    return public_config()


def test_connection() -> dict:
    data = _read()
    provider = data.get("provider") or "demonstration"
    key = data.get("api_key") or ""
    if provider == "demonstration" or not key:
        return {
            "ok": False,
            "provider": provider,
            "message": "No model provider is configured. Ship-It is in demonstration mode.",
        }
    url = PROVIDERS.get(provider)
    if not url:
        return {"ok": False, "provider": provider, "message": "Unknown provider."}
    headers = {"Authorization": f"Bearer {key}"}
    if provider == "anthropic":
        headers = {"x-api-key": key, "anthropic-version": "2023-06-01"}
    try:
        response = httpx.get(url, headers=headers, timeout=15)
    except httpx.HTTPError as exc:
        return {"ok": False, "provider": provider, "message": f"Connection failed: {exc.__class__.__name__}"}
    if response.status_code >= 400:
        return {"ok": False, "provider": provider, "message": f"Provider returned HTTP {response.status_code}."}
    return {"ok": True, "provider": provider, "message": "Provider connection succeeded."}


def secret_values() -> list[str]:
    key = _read().get("api_key") or ""
    return [key] if key else []
