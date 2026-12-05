"""FR-11 / FR-12 / FR-20: bulk permission checks against SpiceDB (faked)."""
import pytest
from authzed.api.v1 import CheckPermissionResponse

from modules.permissions.access_guard import AccessGuard
from tests.fakes import FakeSpice

P = CheckPermissionResponse.Permissionship


def c(doc):
    return {"doc_id": doc, "chunk_id": f"{doc}_0", "score": 0.1}


@pytest.mark.req("FR-11", "FR-12", "Perm-1A")
def test_only_viewable_documents_are_returned_in_candidate_order():
    spice = FakeSpice(allowed={"a", "c"})
    assert AccessGuard().get_allowed_doc_ids("u1", [c("a"), c("b"), c("c")], spice) == ["a", "c"]


@pytest.mark.req("FR-12", "Sec-3B")
def test_user_with_no_permission_gets_nothing():
    assert AccessGuard().get_allowed_doc_ids("u1", [c("a")], FakeSpice()) == []


@pytest.mark.req("FR-12")
@pytest.mark.parametrize("answer", [P.PERMISSIONSHIP_NO_PERMISSION,
                                    P.PERMISSIONSHIP_CONDITIONAL_PERMISSION,
                                    P.PERMISSIONSHIP_UNSPECIFIED])
def test_anything_other_than_has_permission_is_denied(answer):
    spice = FakeSpice(permissionship=answer)
    assert AccessGuard().get_allowed_doc_ids("u1", [c("a")], spice) == []


@pytest.mark.req("FR-11")
def test_no_candidates_means_no_spicedb_call():
    spice = FakeSpice()
    assert AccessGuard().get_allowed_doc_ids("u1", [], spice) == []
    assert spice.check_requests == []


@pytest.mark.req("FR-11")
def test_each_document_is_checked_once_even_with_many_chunks():
    spice = FakeSpice(allowed={"a"})
    cands = [c("a"), c("a"), c("a"), c("b")]
    AccessGuard().get_allowed_doc_ids("u1", cands, spice)
    assert [i.resource.object_id for i in spice.check_requests[0].items] == ["a", "b"]


@pytest.mark.req("FR-12")
def test_check_is_made_for_the_right_user_resource_and_permission():
    spice = FakeSpice(allowed={"a"})
    AccessGuard().get_allowed_doc_ids("alice", [c("a")], spice)
    item = spice.check_requests[0].items[0]
    assert (item.resource.object_type, item.resource.object_id) == ("document", "a")
    assert item.permission == "view"
    assert (item.subject.object.object_type, item.subject.object.object_id) == ("user", "alice")


@pytest.mark.req("FR-12")
def test_candidates_without_doc_id_are_ignored():
    spice = FakeSpice(allowed={"a"})
    assert AccessGuard().get_allowed_doc_ids("u", [{"chunk_id": "x"}, c("a")], spice) == ["a"]
    assert AccessGuard().get_allowed_doc_ids("u", [{"chunk_id": "x"}], spice) == []


@pytest.mark.req("FR-12", "NFR-8")
def test_spicedb_failure_does_not_fail_open():
    class Down(FakeSpice):
        def CheckBulkPermissions(self, request):
            raise ConnectionError("down")

    with pytest.raises(ConnectionError):  # an error, never "everything allowed"
        AccessGuard().get_allowed_doc_ids("u", [c("a")], Down())


@pytest.mark.req("FR-20", "Perm-1B")
def test_revoking_access_applies_on_the_very_next_check_without_reingest():
    spice = FakeSpice(allowed={"a"})
    guard = AccessGuard()
    assert guard.get_allowed_doc_ids("u", [c("a")], spice) == ["a"]
    spice.allowed.discard("a")  # admin revokes in SpiceDB
    assert guard.get_allowed_doc_ids("u", [c("a")], spice) == []


@pytest.mark.req("FR-20", "Perm-1B", "Sec-2A")
def test_permission_check_requests_a_fresh_answer():
    spice = FakeSpice(allowed={"a"})
    AccessGuard().get_allowed_doc_ids("u1", [c("a")], spice)
    assert spice.check_requests[0].consistency.fully_consistent


@pytest.mark.req("Admin-2A", "Sec-2A")
def test_is_admin_checks_the_platform_admin_permission_freshly():
    spice = FakeSpice(admins={"root"})
    assert AccessGuard().is_admin("root", spice) is True
    assert AccessGuard().is_admin("alice", spice) is False
    req = spice.check_requests[0]
    assert (req.resource.object_type, req.resource.object_id, req.permission) == ("platform", "main", "is_admin")
    assert req.consistency.fully_consistent


@pytest.mark.req("FR-11", "FR-12", "FR-20")
def test_lookup_lists_viewable_documents_with_a_fresh_answer():
    spice = FakeSpice(allowed={"b", "a"})
    assert AccessGuard().list_viewable_doc_ids("alice", spice) == ["a", "b"]
    req = spice.check_requests[0]
    assert req.consistency.fully_consistent
    assert (req.resource_object_type, req.permission) == ("document", "view")
    assert (req.subject.object.object_type, req.subject.object.object_id) == ("user", "alice")


@pytest.mark.req("FR-12", "NFR-8")
def test_lookup_failure_does_not_fail_open():
    class Down(FakeSpice):
        def LookupResources(self, request):
            raise ConnectionError("down")

    with pytest.raises(ConnectionError):
        AccessGuard().list_viewable_doc_ids("u", Down())
