import logging
from functools import lru_cache

from core.config import settings
from modules.chat.orchestrator import Orchestrator
from modules.chat.orchestrator_tools import tools
from modules.chat.response_provider import ResponseProvider

logger = logging.getLogger(__name__)


def _primary():
    return ResponseProvider.create_provider(
        settings.provider_type,
        model=settings.model,
        temperature=settings.temperature,
        timeout=settings.llm_timeout_seconds,
        max_retries=settings.llm_max_retries,
        google_api_key=settings.google_api_key,
        openai_api_key=settings.openai_api_key,
        anthropic_api_key=settings.anthropic_api_key,
        mistral_api_key=settings.mistral_api_key,
        zhipuai_api_key=settings.zhipuai_api_key,
    )


def _local():
    return ResponseProvider.create_provider(
        "ollama",
        model=settings.fallback_model,
        temperature=settings.temperature,
        base_url=settings.ollama_base_url,
        timeout=settings.fallback_timeout_seconds,
    )


def _orchestrator(provider, prompt, fallback=None) -> Orchestrator:
    return Orchestrator(
        provider,
        tools,
        prompt,
        fallback=fallback,
        fallback_prompt=settings.local_system_prompt,
        require_evidence=True,
    )


@lru_cache
def get_orchestrator() -> Orchestrator:
    if not settings.fallback_enabled:
        return _orchestrator(_primary(), settings.system_prompt)
    try:
        primary = _primary()
    except (ValueError, ImportError) as exc:  # e.g. no API key configured
        logger.warning("Primary model unavailable, using the local model only: %s", exc)
        return _orchestrator(_local(), settings.local_system_prompt)
    return _orchestrator(primary, settings.system_prompt, fallback=_local())
