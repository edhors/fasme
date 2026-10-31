from functools import lru_cache

from core.config import settings
from modules.chat.orchestrator import Orchestrator
from modules.chat.orchestrator_tools import tools
from modules.chat.response_provider import ResponseProvider


@lru_cache
def get_orchestrator() -> Orchestrator:
    provider = ResponseProvider.create_provider(
        settings.provider_type,
        model=settings.model,
        temperature=settings.temperature,
        google_api_key=settings.google_api_key,
        openai_api_key=settings.openai_api_key,
        anthropic_api_key=settings.anthropic_api_key,
        mistral_api_key=settings.mistral_api_key,
        zhipuai_api_key=settings.zhipuai_api_key,
    )
    return Orchestrator(provider, tools, settings.system_prompt)
