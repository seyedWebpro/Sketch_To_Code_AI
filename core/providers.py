import os
import json
import base64
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, AsyncIterator, Tuple
import httpx

from config import get_api_key, DEFAULT_MODEL

_http_client: Optional[httpx.AsyncClient] = None


def get_http_client() -> httpx.AsyncClient:
    """Returns a shared, connection-pooled httpx.AsyncClient for Vision/LLM API calls."""
    global _http_client
    if _http_client is None or _http_client.is_closed:
        _http_client = httpx.AsyncClient(
            timeout=httpx.Timeout(connect=10.0, read=60.0, write=15.0, pool=10.0),
            limits=httpx.Limits(max_keepalive_connections=10, max_connections=20),
        )
    return _http_client


async def close_http_client() -> None:
    """Closes the shared httpx.AsyncClient on application shutdown."""
    global _http_client
    if _http_client is not None and not _http_client.is_closed:
        await _http_client.aclose()
        _http_client = None


def extract_gemini_text_safely(data: Dict[str, Any]) -> Optional[str]:
    """Safely extracts generated text from Gemini API response structure."""
    candidates = data.get("candidates", [])
    if not candidates:
        return None
    parts = candidates[0].get("content", {}).get("parts", [])
    if not parts:
        return None
    return parts[0].get("text")


class VisionProvider(ABC):
    """Abstract base class for Vision & Code-Generation LLM providers."""

    name: str = "base"

    @abstractmethod
    def has_credentials(self) -> bool:
        """Returns True if the provider is configured to make live requests."""

    @abstractmethod
    async def generate(
        self,
        prompt: str,
        model: str,
        image_bytes: Optional[bytes] = None,
        temperature: float = 0.2,
        max_tokens: int = 8192,
    ) -> str:
        """Generates a complete text response."""

    @abstractmethod
    async def stream(
        self,
        prompt: str,
        model: str,
        image_bytes: Optional[bytes] = None,
        temperature: float = 0.2,
        max_tokens: int = 8192,
    ) -> AsyncIterator[str]:
        """Streams text chunks incrementally."""


class GeminiProvider(VisionProvider):
    """Google Gemini REST API provider (generateContent & streamGenerateContent)."""

    name = "gemini"

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key if api_key is not None else get_api_key()

    def has_credentials(self) -> bool:
        return bool(self.api_key and len(self.api_key.strip()) > 10)

    def _build_payload(
        self,
        prompt: str,
        image_bytes: Optional[bytes],
        temperature: float,
        max_tokens: int,
    ) -> Dict[str, Any]:
        parts = [{"text": prompt}]
        if image_bytes is not None:
            b64_image = base64.b64encode(image_bytes).decode("utf-8")
            parts.append({"inline_data": {"mime_type": "image/jpeg", "data": b64_image}})
        return {
            "contents": [{"parts": parts}],
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": max_tokens,
            },
        }

    async def generate(
        self,
        prompt: str,
        model: str,
        image_bytes: Optional[bytes] = None,
        temperature: float = 0.2,
        max_tokens: int = 8192,
    ) -> str:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={self.api_key}"
        payload = self._build_payload(prompt, image_bytes, temperature, max_tokens)
        client = get_http_client()
        response = await client.post(url, json=payload)
        if response.status_code != 200:
            raise RuntimeError(f"API Error ({response.status_code}): {response.text[:160]}")
        text = extract_gemini_text_safely(response.json())
        if not text:
            raise RuntimeError("Empty or filtered model response")
        return text

    async def stream(
        self,
        prompt: str,
        model: str,
        image_bytes: Optional[bytes] = None,
        temperature: float = 0.2,
        max_tokens: int = 8192,
    ) -> AsyncIterator[str]:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:streamGenerateContent?alt=sse&key={self.api_key}"
        payload = self._build_payload(prompt, image_bytes, temperature, max_tokens)
        client = get_http_client()
        async with client.stream("POST", url, json=payload) as response:
            if response.status_code != 200:
                body = await response.aread()
                raise RuntimeError(f"API Error ({response.status_code}): {body.decode('utf-8', errors='ignore')[:160]}")
            async for line in response.aiter_lines():
                if not line or not line.startswith("data:"):
                    continue
                raw_json = line[5:].strip()
                if not raw_json or raw_json == "[DONE]":
                    continue
                try:
                    chunk_data = json.loads(raw_json)
                except json.JSONDecodeError:
                    continue
                chunk_text = extract_gemini_text_safely(chunk_data)
                if chunk_text:
                    yield chunk_text


class OpenAICompatibleProvider(VisionProvider):
    """OpenAI-compatible Chat Completions provider (OpenAI, Ollama, OpenRouter, vLLM)."""

    name = "openai"

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        is_local: bool = False,
    ):
        self.is_local = is_local
        self.api_key = (
            api_key
            if api_key is not None
            else os.getenv("OPENAI_API_KEY", "ollama" if is_local else "").strip()
        )
        default_url = "http://localhost:11434/v1" if is_local else "https://api.openai.com/v1"
        self.base_url = (base_url or os.getenv("OPENAI_BASE_URL", default_url)).rstrip("/")

    def has_credentials(self) -> bool:
        return self.is_local or bool(self.api_key and len(self.api_key) > 5)

    def _headers(self) -> Dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    def _build_payload(
        self,
        prompt: str,
        model: str,
        image_bytes: Optional[bytes],
        temperature: float,
        max_tokens: int,
        stream: bool,
    ) -> Dict[str, Any]:
        if image_bytes is not None:
            b64 = base64.b64encode(image_bytes).decode("utf-8")
            content: Any = [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}},
            ]
        else:
            content = prompt
        return {
            "model": model,
            "messages": [{"role": "user", "content": content}],
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": stream,
        }

    async def generate(
        self,
        prompt: str,
        model: str,
        image_bytes: Optional[bytes] = None,
        temperature: float = 0.2,
        max_tokens: int = 8192,
    ) -> str:
        url = f"{self.base_url}/chat/completions"
        payload = self._build_payload(prompt, model, image_bytes, temperature, max_tokens, stream=False)
        client = get_http_client()
        response = await client.post(url, headers=self._headers(), json=payload)
        if response.status_code != 200:
            raise RuntimeError(f"OpenAI-compatible Error ({response.status_code}): {response.text[:160]}")
        choices = response.json().get("choices", [])
        text = choices[0].get("message", {}).get("content") if choices else None
        if not text:
            raise RuntimeError("Empty response from OpenAI-compatible provider")
        return text

    async def stream(
        self,
        prompt: str,
        model: str,
        image_bytes: Optional[bytes] = None,
        temperature: float = 0.2,
        max_tokens: int = 8192,
    ) -> AsyncIterator[str]:
        url = f"{self.base_url}/chat/completions"
        payload = self._build_payload(prompt, model, image_bytes, temperature, max_tokens, stream=True)
        client = get_http_client()
        async with client.stream("POST", url, headers=self._headers(), json=payload) as response:
            if response.status_code != 200:
                body = await response.aread()
                raise RuntimeError(f"OpenAI-compatible Error ({response.status_code}): {body.decode('utf-8', errors='ignore')[:160]}")
            async for line in response.aiter_lines():
                if not line or not line.startswith("data:"):
                    continue
                raw_json = line[5:].strip()
                if not raw_json or raw_json == "[DONE]":
                    continue
                try:
                    data = json.loads(raw_json)
                except json.JSONDecodeError:
                    continue
                choices = data.get("choices", [])
                delta = choices[0].get("delta", {}).get("content") if choices else None
                if delta:
                    yield delta


class AnthropicProvider(VisionProvider):
    """Anthropic Claude Messages API provider."""

    name = "anthropic"

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key if api_key is not None else os.getenv("ANTHROPIC_API_KEY", "").strip()

    def has_credentials(self) -> bool:
        return bool(self.api_key and len(self.api_key) > 10)

    def _headers(self) -> Dict[str, str]:
        return {
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        }

    def _build_payload(
        self,
        prompt: str,
        model: str,
        image_bytes: Optional[bytes],
        temperature: float,
        max_tokens: int,
        stream: bool,
    ) -> Dict[str, Any]:
        content = []
        if image_bytes is not None:
            content.append({
                "type": "image",
                "source": {
                    "type": "base64",
                    "media_type": "image/jpeg",
                    "data": base64.b64encode(image_bytes).decode("utf-8"),
                },
            })
        content.append({"type": "text", "text": prompt})
        return {
            "model": model,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "stream": stream,
            "messages": [{"role": "user", "content": content}],
        }

    async def generate(
        self,
        prompt: str,
        model: str,
        image_bytes: Optional[bytes] = None,
        temperature: float = 0.2,
        max_tokens: int = 8192,
    ) -> str:
        url = "https://api.anthropic.com/v1/messages"
        payload = self._build_payload(prompt, model, image_bytes, temperature, max_tokens, stream=False)
        client = get_http_client()
        response = await client.post(url, headers=self._headers(), json=payload)
        if response.status_code != 200:
            raise RuntimeError(f"Anthropic Error ({response.status_code}): {response.text[:160]}")
        blocks = response.json().get("content", [])
        text = "".join(b.get("text", "") for b in blocks if b.get("type") == "text")
        if not text:
            raise RuntimeError("Empty response from Anthropic provider")
        return text

    async def stream(
        self,
        prompt: str,
        model: str,
        image_bytes: Optional[bytes] = None,
        temperature: float = 0.2,
        max_tokens: int = 8192,
    ) -> AsyncIterator[str]:
        url = "https://api.anthropic.com/v1/messages"
        payload = self._build_payload(prompt, model, image_bytes, temperature, max_tokens, stream=True)
        client = get_http_client()
        async with client.stream("POST", url, headers=self._headers(), json=payload) as response:
            if response.status_code != 200:
                body = await response.aread()
                raise RuntimeError(f"Anthropic Error ({response.status_code}): {body.decode('utf-8', errors='ignore')[:160]}")
            async for line in response.aiter_lines():
                if not line or not line.startswith("data:"):
                    continue
                raw_json = line[5:].strip()
                if not raw_json:
                    continue
                try:
                    data = json.loads(raw_json)
                except json.JSONDecodeError:
                    continue
                if data.get("type") == "content_block_delta":
                    delta_text = data.get("delta", {}).get("text")
                    if delta_text:
                        yield delta_text


def resolve_provider(
    model_name: Optional[str] = None,
    provider_override: Optional[str] = None,
) -> Tuple[VisionProvider, str]:
    """
    Resolves the appropriate VisionProvider and normalized model identifier
    from an explicit provider override, AI_PROVIDER env var, or model name prefix.
    """
    chosen_model = (model_name or DEFAULT_MODEL).strip()
    provider_hint = (provider_override or os.getenv("AI_PROVIDER", "")).strip().lower()

    if not provider_hint:
        lower = chosen_model.lower()
        if lower.startswith("claude"):
            provider_hint = "anthropic"
        elif lower.startswith(("gpt-", "o1", "o3", "chatgpt")):
            provider_hint = "openai"
        elif lower.startswith(("ollama/", "qwen", "llama", "llava")):
            provider_hint = "ollama"
        else:
            provider_hint = "gemini"

    if provider_hint == "anthropic":
        return AnthropicProvider(), chosen_model
    if provider_hint == "openai":
        return OpenAICompatibleProvider(is_local=False), chosen_model
    if provider_hint == "ollama":
        normalized = chosen_model.split("/", 1)[1] if chosen_model.lower().startswith("ollama/") else chosen_model
        return OpenAICompatibleProvider(is_local=True), normalized
    return GeminiProvider(), chosen_model
