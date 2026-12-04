"""FR-19: writing role / clearance / document relationships to SpiceDB."""
import pytest

from modules.permissions.access_guard_writer import AccessGuardWriter
from tests.fakes import FakeSpice

w = AccessGuardWriter()


@pytest.mark.req("FR-19", "Perm-1A")
def test_role_member_relationship():
    s = FakeSpice()
    w.write_role_members([{"role_id": "hr", "user_id": "alice"}], s)
    assert s.written() == ["role:hr#member@user:alice"]


@pytest.mark.req("FR-19")
def test_clearance_member_relationship():
    s = FakeSpice()
    w.write_clearance_members([{"clearance_id": "secret", "user_id": "bob"}], s)
    assert s.written() == ["clearance:secret#member@user:bob"]


@pytest.mark.req("FR-19")
def test_hierarchy_writes_one_higher_clearance_tuple():
    s = FakeSpice()
    w.write_clearance_hierarchy([{"higher_clearance_id": "secret", "lower_clearance_id": "internal"}], s)
    assert len(s.written()) == 1 and "#higher_clearance@clearance:" in s.written()[0]


@pytest.mark.req("FR-12", "FR-19", "Sec-2A", "Sec-3B")
def test_hierarchy_direction_matches_the_schema():
    s = FakeSpice()
    w.write_clearance_hierarchy([{"higher_clearance_id": "secret", "lower_clearance_id": "internal"}], s)
    assert s.written() == ["clearance:internal#higher_clearance@clearance:secret"]


@pytest.mark.req("FR-19", "FR-20")
def test_document_access_writes_dept_project_and_clearance_tuples():
    s = FakeSpice()
    w.write_document_access([{"document_id": "d1", "viewer_dept_role_id": "hr",
                              "viewer_project_role_id": "p1", "required_clearance_id": "internal"}], s)
    assert s.written() == [
        "document:d1#viewer_dept@role:hr",
        "document:d1#viewer_project@role:p1",
        "document:d1#required_clearance@clearance:internal",
    ]


@pytest.mark.req("FR-19")
def test_writes_use_touch_so_repeating_a_grant_is_idempotent():
    s = FakeSpice()
    w.write_role_members([{"role_id": "hr", "user_id": "a"}], s)
    assert all(u.operation == 2 for u in s.write_requests[0].updates)  # OPERATION_TOUCH


@pytest.mark.req("FR-19")
@pytest.mark.parametrize("item", [{"role_id": "", "user_id": "a"}, {"role_id": "hr"}, {"user_id": "a"}, {},
                                  {"role_id": "  ", "user_id": "a"}])
def test_incomplete_role_member_is_rejected_without_calling_spicedb(item):
    s = FakeSpice()
    with pytest.raises(ValueError):
        w.write_role_members([item], s)
    assert s.write_requests == []


@pytest.mark.req("FR-19", "Sec-2A")
def test_document_access_with_a_missing_id_is_rejected_not_silently_skipped():
    s = FakeSpice()
    with pytest.raises(ValueError):
        w.write_document_access([{"document_id": "d1", "viewer_dept_role_id": "",
                                  "viewer_project_role_id": "p", "required_clearance_id": "c"}], s)
    assert s.write_requests == []


@pytest.mark.req("FR-19", "FR-20")
def test_deletes_use_the_delete_operation_on_the_same_tuples():
    s = FakeSpice()
    w.delete_role_members([{"role_id": "hr", "user_id": "alice"}], s)
    w.delete_clearance_hierarchy([{"higher_clearance_id": "secret", "lower_clearance_id": "internal"}], s)
    assert s.written() == ["role:hr#member@user:alice", "clearance:internal#higher_clearance@clearance:secret"]
    assert all(u.operation == 3 for r in s.write_requests for u in r.updates)  # OPERATION_DELETE


@pytest.mark.req("Admin-2A")
def test_platform_admin_relationship():
    s = FakeSpice()
    w.write_platform_admins(["root"], s)
    assert s.written() == ["platform:main#admin@user:root"]
