"""Integration tests against a REAL, LOCAL, THROWAWAY SpiceDB (docker compose in docs/spicedb).

Run ONLY against a local container, never the shared Oracle server (WriteSchema replaces the
whole schema). Skipped unless you opt in:

    docker compose -f docs/spicedb/docker-compose.yml up -d
    set FASME_SPICEDB_INTEGRATION=1        (cmd)   |   $env:FASME_SPICEDB_INTEGRATION="1"   (PowerShell)
    pytest tests/integration -v

Two kinds of check are used on purpose:
  * fresh_view()  = a FULLY CONSISTENT check. Tests the schema and tuples themselves, so results do
                    not depend on timing.
  * guard_view()  = the app's real AccessGuard (default consistency). Used only for the DEF-14 tests,
                    which measure whether permission changes are visible on the very next request.
Every test uses fresh random ids, so tests do not interfere with each other.
"""
import os
import time
import uuid

import pytest
from authzed.api.v1 import (
    CheckPermissionRequest,
    CheckPermissionResponse,
    Consistency,
    DeleteRelationshipsRequest,
    InsecureClient,
    ObjectReference,
    Relationship,
    RelationshipFilter,
    RelationshipUpdate,
    SubjectReference,
    WriteRelationshipsRequest,
    WriteSchemaRequest,
)

from modules.permissions.access_guard import AccessGuard
from modules.permissions.access_guard_writer import AccessGuardWriter
from modules.permissions.apply_schema import SCHEMA

ADDRESS = os.environ.get("FASME_TEST_SPICEDB", "localhost:50051")
TOKEN = os.environ.get("FASME_TEST_SPICEDB_TOKEN", "test")

pytestmark = pytest.mark.skipif(
    os.environ.get("FASME_SPICEDB_INTEGRATION") != "1",
    reason="set FASME_SPICEDB_INTEGRATION=1 and start local SpiceDB to run",
)

HAS = CheckPermissionResponse.Permissionship.PERMISSIONSHIP_HAS_PERMISSION


@pytest.fixture(scope="module")
def client():
    host = ADDRESS.split(":")[0]
    if host not in ("localhost", "127.0.0.1"):
        pytest.exit(f"Refusing to apply a schema to non-local SpiceDB: {ADDRESS}", returncode=2)
    c = InsecureClient(ADDRESS, TOKEN)
    c.WriteSchema(WriteSchemaRequest(schema=SCHEMA.strip()))
    return c


def uid(prefix):
    return f"{prefix}{uuid.uuid4().hex[:8]}"


def fresh_view(client, user, doc):
    """Fully consistent check: always reflects every write made so far."""
    resp = client.CheckPermission(CheckPermissionRequest(
        consistency=Consistency(fully_consistent=True),
        resource=ObjectReference(object_type="document", object_id=doc),
        permission="view",
        subject=SubjectReference(object=ObjectReference(object_type="user", object_id=user)),
    ))
    return resp.permissionship == HAS


def guard_view(client, user, doc):
    """The app's own AccessGuard, exactly as retrieve_context uses it."""
    return bool(AccessGuard().get_allowed_doc_ids(user, [{"doc_id": doc, "chunk_id": "c0", "score": 0.1}], client))


def wait_until(fn, timeout=12.0, interval=0.25):
    """Seconds until fn() is true, or None if it never became true."""
    start = time.monotonic()
    while time.monotonic() - start < timeout:
        if fn():
            return time.monotonic() - start
        time.sleep(interval)
    return None


class World:
    """One document + one user, with helpers to grant/revoke each of the three requirements."""

    def __init__(self, client):
        self.c, self.w = client, AccessGuardWriter()
        self.user, self.doc = uid("u"), uid("doc")
        self.dept, self.project, self.clear = uid("dept"), uid("proj"), uid("clr")
        self.w.write_document_access(
            [{"document_id": self.doc, "viewer_dept_role_id": self.dept,
              "viewer_project_role_id": self.project, "required_clearance_id": self.clear}], client)

    def grant_all(self, user=None):
        self.grant_dept(user); self.grant_project(user); self.grant_clearance(user)

    def grant_dept(self, user=None):
        self.w.write_role_members([{"role_id": self.dept, "user_id": user or self.user}], self.c)

    def grant_project(self, user=None):
        self.w.write_role_members([{"role_id": self.project, "user_id": user or self.user}], self.c)

    def grant_clearance(self, user=None):
        self.w.write_clearance_members([{"clearance_id": self.clear, "user_id": user or self.user}], self.c)

    def revoke(self, kind, resource_id, user=None):
        rtype = "clearance" if kind == "clearance" else "role"
        rel = Relationship(
            resource=ObjectReference(object_type=rtype, object_id=resource_id), relation="member",
            subject=SubjectReference(object=ObjectReference(object_type="user", object_id=user or self.user)))
        self.c.WriteRelationships(WriteRelationshipsRequest(
            updates=[RelationshipUpdate(operation=RelationshipUpdate.Operation.OPERATION_DELETE, relationship=rel)]))

    def view(self, user=None, doc=None):
        return fresh_view(self.c, user or self.user, doc or self.doc)


@pytest.fixture
def world(client):
    return World(client)


# ---- schema behaviour (fully consistent, so no timing involved) ---------------------------------
@pytest.mark.req("FR-12", "Perm-1A")
def test_user_with_dept_project_and_clearance_can_view(world):
    world.grant_all()
    assert world.view()


@pytest.mark.req("FR-12", "Sec-2A")
def test_user_with_nothing_cannot_view(world):
    assert not world.view()


@pytest.mark.req("FR-12", "Sec-2A")
@pytest.mark.parametrize("missing", ["dept", "project", "clearance"])
def test_all_three_requirements_are_needed(world, missing):
    if missing != "dept": world.grant_dept()
    if missing != "project": world.grant_project()
    if missing != "clearance": world.grant_clearance()
    assert not world.view()


@pytest.mark.req("FR-12", "Sec-3B")
def test_another_users_membership_does_not_help_me(world):
    other = uid("other")
    world.grant_all(other)
    assert world.view(other) and not world.view(world.user)


@pytest.mark.req("FR-12")
def test_unknown_document_is_not_viewable(world):
    world.grant_all()
    assert not world.view(doc=uid("nodoc"))


@pytest.mark.req("FR-20", "Perm-1B")
@pytest.mark.parametrize("what", ["dept", "project", "clearance"])
def test_revoking_any_requirement_removes_access(world, what):
    world.grant_all()
    assert world.view()
    world.revoke("clearance" if what == "clearance" else "role",
                 {"dept": world.dept, "project": world.project, "clearance": world.clear}[what])
    assert not world.view()


@pytest.mark.req("UC-8", "FR-12")
def test_deleting_document_tuples_makes_it_unviewable(world):
    world.grant_all()
    assert world.view()
    world.c.DeleteRelationships(DeleteRelationshipsRequest(
        relationship_filter=RelationshipFilter(resource_type="document", optional_resource_id=world.doc)))
    assert not world.view()


# ---- clearance hierarchy (DEF-12, fixed) ----------------------------------------------------------
def hierarchy_world(client, doc_needs):
    """High and low clearance linked through the app's own writer; one doc requiring `doc_needs`."""
    w = AccessGuardWriter()
    high, low, doc = uid("secret"), uid("internal"), uid("doc")
    dept, proj = uid("d"), uid("p")
    w.write_clearance_hierarchy([{"higher_clearance_id": high, "lower_clearance_id": low}], client)
    w.write_document_access([{"document_id": doc, "viewer_dept_role_id": dept, "viewer_project_role_id": proj,
                              "required_clearance_id": high if doc_needs == "high" else low}], client)

    def user_with(clearance):
        user = uid("u")
        w.write_role_members([{"role_id": dept, "user_id": user}, {"role_id": proj, "user_id": user}], client)
        w.write_clearance_members([{"clearance_id": clearance, "user_id": user}], client)
        return user

    return doc, high, low, user_with


@pytest.mark.req("FR-12", "Sec-2A", "Sec-3B")
def test_lower_clearance_must_not_view_a_higher_clearance_document(client):
    doc, high, low, user_with = hierarchy_world(client, doc_needs="high")
    assert not fresh_view(client, user_with(low), doc)


@pytest.mark.req("FR-12", "FR-19")
def test_higher_clearance_can_view_a_lower_clearance_document(client):
    doc, high, low, user_with = hierarchy_world(client, doc_needs="low")
    assert fresh_view(client, user_with(high), doc)


@pytest.mark.req("FR-12")
def test_same_clearance_holder_can_view(client):
    doc, high, low, user_with = hierarchy_world(client, doc_needs="high")
    assert fresh_view(client, user_with(high), doc)


# ---- DEF-14 (fixed): does the app's AccessGuard see permission changes on the very next request? -------
@pytest.mark.req("FR-20", "Perm-1B")
def test_guard_sees_a_new_grant_on_the_very_next_check(world):
    world.grant_all()
    assert guard_view(world.c, world.user, world.doc)


@pytest.mark.req("FR-20", "Perm-1B", "Sec-2A")
def test_guard_applies_revocation_on_the_very_next_check(world):
    world.grant_all()
    assert wait_until(lambda: guard_view(world.c, world.user, world.doc)) is not None, "grant never became visible"
    world.revoke("role", world.dept)
    assert not guard_view(world.c, world.user, world.doc)


@pytest.mark.req("FR-20", "NFR-1")
def test_measure_how_long_a_grant_takes_to_reach_the_guard(world):
    """Not a pass/fail on speed: it records the delay so you can quote it in the report (run with -s)."""
    world.grant_all()
    lag = wait_until(lambda: guard_view(world.c, world.user, world.doc), timeout=15)
    print(f"\n[DEF-14 measurement] grant became visible to AccessGuard after {lag if lag is None else round(lag, 2)} s")
    assert lag is not None, "grant never became visible within 15 s"


# ---- platform admin -------------------------------------------------------------------------
def test_only_granted_users_are_platform_admins(client):
    admin, other = uid("admin"), uid("user")
    AccessGuardWriter().write_platform_admins([admin], client)
    guard = AccessGuard()
    assert guard.is_admin(admin, client) is True
    assert guard.is_admin(other, client) is False


@pytest.mark.req("FR-11", "FR-12", "FR-20", "Sec-2A")
def test_lookup_lists_only_viewable_documents_and_follows_revocation(world, client):
    other = World(client)  # a document this user has no access to
    world.grant_all()
    guard = AccessGuard()
    listed = guard.list_viewable_doc_ids(world.user, client)
    assert world.doc in listed and other.doc not in listed
    world.revoke("role", world.dept)
    assert world.doc not in guard.list_viewable_doc_ids(world.user, client)
