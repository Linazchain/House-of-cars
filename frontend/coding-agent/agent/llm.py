"""
Thin client for talking to a local Ollama server.

Ollama is free, open-source, and runs entirely on your machine:
https://ollama.com

We use its /api/chat endpoint. No API keys, no network calls beyond
localhost (unless you point OLLAMA_HOST elsewhere).
"""
import json
import requests
from typing import List, Dict, Optional


class LLMError(Exception):
    pass


class OllamaError(LLMError):
    pass


class OllamaClient:
    def __init__(self, host: str = "http://localhost:11434", model: str = "qwen2.5-coder:7b"):
        self.host = host.rstrip("/")
        self.model = model

    def is_available(self) -> bool:
        try:
            r = requests.get(f"{self.host}/api/tags", timeout=3)
            return r.status_code == 200
        except requests.exceptions.RequestException:
            return False

    def list_models(self) -> List[str]:
        try:
            r = requests.get(f"{self.host}/api/tags", timeout=5)
            r.raise_for_status()
            return [m["name"] for m in r.json().get("models", [])]
        except requests.exceptions.RequestException as e:
            raise OllamaError(f"Could not reach Ollama at {self.host}: {e}")

    def chat(
        self,
        messages: List[Dict[str, str]],
        json_mode: bool = False,
        temperature: float = 0.2,
    ) -> str:
        """
        Send a chat request. Returns the assistant's text content.
        If json_mode is True, asks Ollama to constrain output to valid JSON.
        """
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {"temperature": temperature},
        }
        if json_mode:
            payload["format"] = "json"

        try:
            r = requests.post(f"{self.host}/api/chat", json=payload, timeout=600)
            r.raise_for_status()
        except requests.exceptions.ConnectionError:
            raise OllamaError(
                f"Could not connect to Ollama at {self.host}.\n"
                f"Is it running? Try: `ollama serve` (and `ollama pull {self.model}`)."
            )
        except requests.exceptions.RequestException as e:
            raise OllamaError(str(e))

        data = r.json()
        content = data.get("message", {}).get("content", "")
        if not content:
            raise OllamaError(f"Empty response from model. Raw: {json.dumps(data)[:500]}")
        return content

    def embed(self, text: str, model: str = "nomic-embed-text") -> List[float]:
        """
        Get an embedding vector for text using a free local embedding model.
        Pull it once with: ollama pull nomic-embed-text
        """
        try:
            r = requests.post(
                f"{self.host}/api/embeddings",
                json={"model": model, "prompt": text[:8000]},
                timeout=60,
            )
            r.raise_for_status()
        except requests.exceptions.ConnectionError:
            raise OllamaError(f"Could not connect to Ollama at {self.host} for embeddings.")
        except requests.exceptions.RequestException as e:
            raise OllamaError(str(e))

        data = r.json()
        vec = data.get("embedding")
        if not vec:
            raise OllamaError(
                f"No embedding returned. Do you have the model pulled? "
                f"Try: ollama pull {model}"
            )
        return vec
