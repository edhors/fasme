import csv
import os
import socket
from pathlib import Path

import pytest

# Never let the suite talk to the shared Oracle host that config.py defaults to.
os.environ.setdefault("CHAT_SPICEDB_ADDRESS", "localhost:50051")
os.environ.setdefault("CHAT_CHROMA_IP", "localhost")
# Required secrets have no defaults in config.py; give the suite throwaway values.
os.environ.setdefault("CHAT_SPICEDB_TOKEN", "test-token")
os.environ.setdefault("CHAT_JWT_SECRET", "test-only-jwt-secret-0123456789abcdef")
os.environ.setdefault("CHAT_AUTH_DB_PATH", ":memory:")

from tests.fakes import FakeSpice, FakeVectorStore  # noqa: E402


@pytest.fixture(autouse=True)
def _block_remote_network(monkeypatch):
    real_connect = socket.socket.connect

    def guarded(self, address):
        host = address[0] if isinstance(address, tuple) else address
        if host not in ("127.0.0.1", "localhost", "::1") and not str(host).startswith("/"):
            raise RuntimeError(f"Test tried to reach a remote host: {host}")
        return real_connect(self, address)

    monkeypatch.setattr(socket.socket, "connect", guarded)


@pytest.fixture
def store():
    return FakeVectorStore()


@pytest.fixture
def spice():
    return FakeSpice()


# ---- results export: tests/results.csv (test, requirements, outcome) ----------
def pytest_sessionfinish(session, exitstatus):
    tr = session.config.pluginmanager.get_plugin("terminalreporter")
    if tr is None:
        return
    outcomes = {}
    for key in ("passed", "failed", "skipped", "xfailed", "xpassed", "error"):
        for rep in tr.stats.get(key, []):
            outcomes[rep.nodeid] = key
    path = Path(session.config.rootpath) / "tests" / "results.csv"
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["test", "requirements", "outcome"])
        for item in session.items:
            ids = [a for m in item.iter_markers("req") for a in m.args]
            w.writerow([item.nodeid, ";".join(ids), outcomes.get(item.nodeid, "not_run")])
