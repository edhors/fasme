"""Configuration and security hygiene (NFR-8, Section VIII)."""
import pytest

from core.config import ChatSettings


@pytest.mark.req("NFR-1")
def test_defaults_are_sane():
    s = ChatSettings()
    assert s.default_top_k >= 1 and s.max_upload_mb == 25 and s.server_port == 8000


@pytest.mark.req("Sec-4A")
def test_env_prefix_overrides_defaults(monkeypatch):
    monkeypatch.setenv("CHAT_MAX_UPLOAD_MB", "5")
    monkeypatch.setenv("CHAT_SPICEDB_ADDRESS", "localhost:50051")
    s = ChatSettings()
    assert s.max_upload_mb == 5 and s.spicedb_address == "localhost:50051"


@pytest.mark.req("Sec-4A")
def test_api_keys_come_from_environment(monkeypatch):
    monkeypatch.setenv("GOOGLE_API_KEY", "k-123")
    assert ChatSettings().google_api_key == "k-123"


@pytest.mark.req("Sec-4A")
def test_top_k_below_one_is_rejected():
    with pytest.raises(Exception):
        ChatSettings(default_top_k=0)


@pytest.mark.defect("DEF-7")
@pytest.mark.xfail(strict=True, reason="DEF-7: defaults hard-code a public IP for SpiceDB/Chroma, so a missing .env points tests/dev at the shared server")
@pytest.mark.req("Sec-4A")
def test_defaults_do_not_point_at_a_public_host(monkeypatch):
    for v in ("CHAT_SPICEDB_ADDRESS", "CHAT_CHROMA_IP"):
        monkeypatch.delenv(v, raising=False)
    s = ChatSettings(_env_file=None)
    assert s.spicedb_address.startswith(("localhost", "127.0.0.1"))
    assert s.chroma_ip in ("localhost", "127.0.0.1")
