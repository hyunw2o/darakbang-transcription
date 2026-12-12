"""Gemini access through the google-genai SDK.

The backend was written against the retired google-generativeai package
(`genai.configure`, `genai.GenerativeModel(...).generate_content`, `genai.upload_file`).
This module keeps that call shape so the rest of the code and its test patches stay
unchanged, while every request goes through `google.genai.Client`.
"""

from __future__ import annotations

import threading
from types import SimpleNamespace
from typing import Any

from google import genai as _genai
from google.genai import errors as _errors
from google.genai import types as _genai_types

_api_key: str | None = None
_client: _genai.Client | None = None
_client_lock = threading.Lock()


def configure(api_key: str | None = None) -> None:
    global _api_key, _client
    with _client_lock:
        _api_key = api_key
        _client = None


def _get_client() -> _genai.Client:
    global _client
    with _client_lock:
        if _client is None:
            _client = _genai.Client(api_key=_api_key) if _api_key else _genai.Client()
        return _client


class GenerationConfig:
    """Same keyword arguments as google-generativeai's GenerationConfig."""

    def __init__(self, **kwargs: Any) -> None:
        self.kwargs = {key: value for key, value in kwargs.items() if value is not None}


types = SimpleNamespace(GenerationConfig=GenerationConfig)


def _timeout_ms(request_options: dict | None) -> int | None:
    timeout = (request_options or {}).get("timeout")
    if timeout is None:
        return None
    return max(1, int(float(timeout) * 1000))


class GenerativeModel:
    def __init__(
        self,
        model_name: str,
        generation_config: GenerationConfig | dict | None = None,
        system_instruction: str | None = None,
    ) -> None:
        self.model_name = model_name
        if isinstance(generation_config, GenerationConfig):
            self._config = dict(generation_config.kwargs)
        else:
            self._config = dict(generation_config or {})
        self.system_instruction = system_instruction

    def generate_content(self, contents: Any, request_options: dict | None = None):
        config = dict(self._config)
        if self.system_instruction:
            config["system_instruction"] = self.system_instruction
        timeout = _timeout_ms(request_options)
        if timeout is not None:
            config["http_options"] = _genai_types.HttpOptions(timeout=timeout)
        return _get_client().models.generate_content(
            model=self.model_name,
            contents=contents,
            config=_genai_types.GenerateContentConfig(**config),
        )


def upload_file(path: str, mime_type: str | None = None):
    config = {"mime_type": mime_type} if mime_type else None
    return _get_client().files.upload(file=path, config=config)


def delete_file(uploaded_file) -> None:
    name = getattr(uploaded_file, "name", None)
    if name:
        _get_client().files.delete(name=name)


def list_models():
    """Yield models with the attribute names google-generativeai used."""
    for model in _get_client().models.list():
        yield SimpleNamespace(
            name=model.name,
            supported_generation_methods=list(getattr(model, "supported_actions", None) or []),
        )


def is_sdk_error(error: BaseException | None) -> bool:
    return isinstance(error, _errors.APIError)
