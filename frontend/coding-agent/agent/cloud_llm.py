"""
Cloud LLM client — for when local Ollama isn't fast/big enough (e.g. a
2-core Codespace trying to run a 7B model).

DeepSeek, Google Gemini, and Groq all expose an OpenAI-compatible
/chat/completions endpoint, so one client covers all three: only the
base URL, API key, and default model name differ per provider.

Embeddings/semantic search stay on local Ollama regardless of which
cloud provider you pick here — nomic-embed-text is small, free, and
fast enough even on a constrained machine, so there's no reason to pay
for or route embedding calls through a cloud API.
"""
import os
import requests
from typing import List, Dict

from agent.llm import LLMError


class CloudError(LLMError):
    pass


# Provider presets: base_url, a sane default model, and which env var holds the API key.
PROVIDERS = {
    "deepseek": {
        "base_url": "https://api.deepseek.com",
        "default_model": "deepseek-chat",  # currently aliases DeepSeek's V4 Flash tier
        "api_key_env": "DEEPSEEK_API_KEY",
        "signup_url": "https://platform.deepseek.com",
    },
    "gemini": {
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai",
        "default_model": "gemini-2.5-flash",
        "api_key_env": "GEMINI_API_KEY",
        "signup_url": "https://aistudio.google.com/apikey",
    },
    "groq": {
        "base_url": "https://api.groq.com/openai/v1",
        "default_model": "llama-3.3-70b-versatile",
        "api_key_env": "GROQ_API_KEY",
        "signup_url": "https://console.groq.com/keys",
    },
}


class CloudClient:
    def __init__(self, provider: str, model: str = None, api_key: str = None):
        if provider not in PROVIDERS:
            raise CloudError(f"Unknown provider '{provider}'. Choose one of: {', '.join(PROVIDERS)}")
        preset = PROVIDERS[provider]
        self.provider = provider
        self.base_url = preset["base_url"].rstrip("/")
        self.model = model or preset["default_model"]
        self.api_key = api_key or os.environ.get(preset["api_key_env"], "")
        self.api_key_env = preset["api_key_env"]
        self.signup_url = preset["signup_url"]

    def is_available(self) -> bool:
        # No network call here on purpose — cheap check, real failures surface at chat() time.
        return bool(self.api_key)

    def list_models(self) -> List[str]:
        try:
            r = requests.get(
                f"{self.base_url}/models",
                headers={"Authorization": f"Bearer {self.api_key}"},
                timeout=15,
            )
            r.raise_for_status()
            return [m.get("id", "?") for m in r.json().get("data", [])]
        except requests.exceptions.RequestException as e:
            raise CloudError(f"Could not list models from {self.provider}: {e}")

    def chat(
        self,
        messages: List[Dict[str, str]],
        json_mode: bool = False,
        temperature: float = 0.2,
    ) -> str:
        if not self.api_key:
            raise CloudError(
                f"No API key found for {self.provider}. "
                f"Set the {self.api_key_env} environment variable "
                f"(get a key at {self.signup_url})."
            )

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
        }
        if json_mode:
            # Supported by DeepSeek and Groq; Gemini's OpenAI-compat layer generally
            # tolerates it too. If a provider rejects it, parse_plan()'s regex
            # fallback still recovers JSON embedded in stray text.
            payload["response_format"] = {"type": "json_object"}

        try:
            r = requests.post(
                f"{self.base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                json=payload,
                timeout=120,
            )
            r.raise_for_status()
        except requests.exceptions.HTTPError as e:
            body = e.response.text[:500] if e.response is not None else ""
            raise CloudError(f"{self.provider} API error: {e}\n{body}")
        except requests.exceptions.RequestException as e:
            raise CloudError(f"Could not reach {self.provider} API: {e}")

        data = r.json()
        try:
            return data["choices"][0]["message"]["content"]
        except (KeyError, IndexError):
            raise CloudError(f"Unexpected response shape from {self.provider}: {str(data)[:500]}")
