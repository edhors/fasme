"""LLM provider factory (configurable provider, NFR-8)."""
import importlib.util

import pytest

from modules.chat.response_provider import ResponseProvider


def has(pkg):
    return importlib.util.find_spec(pkg) is not None


@pytest.mark.req("NFR-8")
def test_unknown_provider_lists_supported_ones():
    with pytest.raises(ValueError, match="Unsupported provider type") as err:
        ResponseProvider.create_provider("skynet")
    assert "google" in str(err.value) and "anthropic" in str(err.value)


@pytest.mark.req("NFR-8")
@pytest.mark.parametrize("provider,pkg", [("google", "langchain_google_genai"), ("openai", "langchain_openai"),
                                          ("anthropic", "langchain_anthropic"), ("mistral", "langchain_mistralai")])
def test_missing_api_key_is_a_clear_error(provider, pkg):
    if not has(pkg):
        pytest.skip(f"{pkg} not installed")
    with pytest.raises(ValueError, match="api_key is required"):
        ResponseProvider.create_provider(provider)


@pytest.mark.req("NFR-8")
def test_provider_name_is_case_insensitive():
    if not has("langchain_huggingface"):
        pytest.skip("langchain_huggingface not installed")
    with pytest.raises(ValueError, match="repo_id is required"):
        ResponseProvider.create_provider("HuggingFace")


@pytest.mark.req("NFR-8")
def test_huggingface_requires_repo_id():
    if not has("langchain_huggingface"):
        pytest.skip("langchain_huggingface not installed")
    with pytest.raises(ValueError, match="repo_id is required"):
        ResponseProvider.create_provider("huggingface")
