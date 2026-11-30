"""FR-1: authentication. Current build only has an X-User-Id placeholder."""
import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from modules.auth.dependencies import get_current_user_id

app = FastAPI()


@app.get("/whoami")
def whoami(uid: str = Depends(get_current_user_id)):
    return {"user": uid}


client = TestClient(app)


@pytest.mark.req("FR-1", "Auth-1B")
def test_request_without_identity_is_rejected():
    assert client.get("/whoami").status_code == 401


@pytest.mark.req("FR-1", "Auth-1A")
def test_request_with_identity_header_is_accepted():
    r = client.get("/whoami", headers={"X-User-Id": "alice"})
    assert r.status_code == 200 and r.json() == {"user": "alice"}


@pytest.mark.req("FR-1", "Sec-2A")
@pytest.mark.defect("DEF-1")
@pytest.mark.xfail(strict=True, reason="DEF-1: any client can claim any user id; no token is verified (TODO(auth) in code)")
def test_a_forged_user_id_without_a_token_is_rejected():
    r = client.get("/whoami", headers={"X-User-Id": "someone-elses-id"})
    assert r.status_code == 401
