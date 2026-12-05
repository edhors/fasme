"""Local fallback when the primary model is unavailable (committee: external API dependency)."""
import logging

import pytest
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

from core.config import settings
from modules.chat import dependencies
from modules.chat.orchestrator import Orchestrator
from modules.chat.response_provider import ResponseProvider


class Fake(GenericFakeChatModel):
    def bind_tools(self, tools, **kwargs):
        return self


class Down(Fake):
    def _generate(self, *args, **kwargs):
        raise ConnectionError("secret-key-fragment")


def says(text):
    return Fake(messages=iter([AIMessage(content=text)]))


@pytest.mark.req("NFR-8")
def test_fallback_answers_when_the_primary_fails_and_it_is_logged(caplog):
    orchestrator = Orchestrator(Down(messages=iter([])), [], "s", fallback=says("local answer"))
    with caplog.at_level(logging.WARNING):
        assert orchestrator.ask("hi") == "local answer"
    assert "ConnectionError" in caplog.text and "secret-key-fragment" not in caplog.text


@pytest.mark.req("NFR-8")
def test_healthy_primary_is_not_replaced():
    assert Orchestrator(says("primary"), [], "s", fallback=says("local")).ask("hi") == "primary"


@pytest.mark.req("NFR-8")
def test_error_surfaces_when_both_models_fail():
    orchestrator = Orchestrator(
        Down(messages=iter([])), [], "s", fallback=Down(messages=iter([]))
    )
    with pytest.raises(ConnectionError):
        orchestrator.ask("hi")


@pytest.fixture
def configured(monkeypatch):
    dependencies.get_orchestrator.cache_clear()
    monkeypatch.setattr(settings, "provider_type", "openai")
    monkeypatch.setattr(settings, "openai_api_key", None)
    yield monkeypatch
    dependencies.get_orchestrator.cache_clear()


@pytest.mark.req("NFR-8")
def test_missing_api_key_uses_the_local_model_when_enabled(configured):
    configured.setattr(settings, "fallback_enabled", True)
    configured.setattr(dependencies, "_local", lambda: says("local only"))
    orchestrator = dependencies.get_orchestrator()
    assert orchestrator.run("hi")[-1].content == "local only"


@pytest.mark.req("NFR-8")
def test_missing_api_key_is_still_an_error_when_fallback_is_off(configured):
    configured.setattr(settings, "fallback_enabled", False)
    with pytest.raises(ValueError, match="api_key is required"):
        dependencies.get_orchestrator()


@pytest.mark.req("NFR-8")
def test_ollama_provider_gets_context_size_and_timeout():
    model = ResponseProvider.create_provider("ollama", model="m", timeout=7, base_url="http://localhost:1")
    assert (model.model, model.num_ctx, model.client_kwargs) == ("m", 8192, {"timeout": 7})


@pytest.mark.req("NFR-8")
def test_primary_gets_timeout_and_retry_limits():
    pytest.importorskip("langchain_openai")
    model = ResponseProvider.create_provider("openai", openai_api_key="k", timeout=9, max_retries=1)
    assert (model.request_timeout, model.max_retries) == (9, 1)


@pytest.mark.req("NFR-8", "Sec-2A")
def test_each_model_gets_its_own_system_prompt():
    seen = []

    class Recording(Fake):
        def _generate(self, messages, *args, **kwargs):
            seen.append(messages[0].content)
            return super()._generate(messages, *args, **kwargs)

    class RecordingDown(Recording):
        def _generate(self, messages, *args, **kwargs):
            seen.append(messages[0].content)
            raise ConnectionError

    orchestrator = Orchestrator(
        RecordingDown(messages=iter([])), [], "primary prompt",
        fallback=Recording(messages=iter([AIMessage(content="ok")])), fallback_prompt="local prompt",
    )
    assert orchestrator.ask("hi") == "ok"
    assert seen == ["primary prompt", "local prompt"]
