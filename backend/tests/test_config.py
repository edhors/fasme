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


@pytest.mark.req("Sec-4A")
def test_defaults_do_not_point_at_a_public_host(monkeypatch):
    for v in ("CHAT_SPICEDB_ADDRESS", "CHAT_CHROMA_IP"):
        monkeypatch.delenv(v, raising=False)
    s = ChatSettings(_env_file=None)
    assert s.spicedb_address.startswith(("localhost", "127.0.0.1"))
    assert s.chroma_ip in ("localhost", "127.0.0.1")


@pytest.mark.req("Sec-4A")
def test_jwt_secret_and_spicedb_token_have_no_defaults(monkeypatch):
    for v in ("CHAT_JWT_SECRET", "CHAT_SPICEDB_TOKEN", "CHAT_SPICEDB_PREFIX"):
        monkeypatch.delenv(v, raising=False)
    with pytest.raises(Exception):
        ChatSettings(_env_file=None)


@pytest.mark.req("Sec-4A")
def test_short_jwt_secret_is_rejected(monkeypatch):
    monkeypatch.setenv("CHAT_JWT_SECRET", "too-short")
    with pytest.raises(Exception):
        ChatSettings(_env_file=None)


@pytest.mark.req("Sec-4A")
def test_legacy_spicedb_prefix_name_still_supplies_the_token(monkeypatch):
    monkeypatch.delenv("CHAT_SPICEDB_TOKEN", raising=False)
    monkeypatch.setenv("CHAT_SPICEDB_PREFIX", "legacy-key")
    assert ChatSettings(_env_file=None).spicedb_token.get_secret_value() == "legacy-key"


@pytest.mark.req("Sec-4A")
@pytest.mark.parametrize("address,insecure,expect_tls", [
    ("localhost:50051", False, False),
    ("127.0.0.1:50051", False, False),
    ("spicedb.example.com:443", False, True),
    ("spicedb.example.com:443", True, False),
])
def test_remote_spicedb_uses_tls_unless_explicitly_allowed_insecure(monkeypatch, address, insecure, expect_tls):
    from core import spice

    made = []
    monkeypatch.setattr(spice, "InsecureClient", lambda *a: made.append("insecure"))
    monkeypatch.setattr(spice, "Client", lambda *a: made.append("tls"))
    monkeypatch.setattr(spice, "bearer_token_credentials", lambda token: token)
    s = ChatSettings(_env_file=None, spicedb_address=address, spicedb_allow_insecure=insecure)
    spice.build_spice_client(s)
    assert made == (["tls"] if expect_tls else ["insecure"])
