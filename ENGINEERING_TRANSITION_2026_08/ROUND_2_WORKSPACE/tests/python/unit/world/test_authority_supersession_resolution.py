from __future__ import annotations

from elba_world_runtime.authority import AuthorityGrant, AuthorityResolver
from .helpers import ref


def grant(identity,status="ACTIVE",supersedes=()):
    return AuthorityGrant(identity,"urn:test:subject","RUN","execute",status,"2026-01-01T00:00:00Z",None,tuple(supersedes),(ref(identity),),True)


def test_authority_supersession_resolution():
    decision=AuthorityResolver().resolve((grant("a"),grant("b",supersedes=("a",))),"urn:test:subject","execute","2026-08-25T00:00:00Z",external_authority_complete=True)
    assert decision.status=="EFFECTIVE" and decision.evidence_path==("b","a")


def test_external_authority_unknown_fail_closed():
    decision=AuthorityResolver().resolve((),"urn:test:subject","execute","2026-08-25T00:00:00Z")
    assert decision.status=="EXTERNAL_AUTHORITY_RECONCILIATION_REQUIRED"


def test_ambiguous_successor_conflict():
    decision=AuthorityResolver().resolve((grant("a"),grant("b",supersedes=("a",)),grant("c",supersedes=("a",))),"urn:test:subject","execute","2026-08-25T00:00:00Z",external_authority_complete=True)
    assert decision.status=="CONFLICT"


def test_authority_cycle_and_unresolved_predecessor_fail_closed():
    cycle=AuthorityResolver().resolve((grant("a",supersedes=("b",)),grant("b",supersedes=("a",))),"urn:test:subject","execute","2026-08-25T00:00:00Z",external_authority_complete=True)
    assert cycle.status=="CONFLICT" and cycle.reasons==("authority supersession cycle",)
    unresolved=AuthorityResolver().resolve((grant("successor",supersedes=("external-predecessor",)),),"urn:test:subject","execute","2026-08-25T00:00:00Z")
    assert unresolved.status=="INCOMPLETE"


def test_authority_scope_and_transaction_frontier_are_independent():
    scoped=AuthorityGrant("scoped","urn:test:subject","RUN","execute","ACTIVE","2026-01-01T00:00:00Z",None,(),(ref("scoped"),),True,frozenset({"FORMAL_RUN"}),"2026-09-01T00:00:00Z")
    before=AuthorityResolver().resolve((scoped,),"urn:test:subject","execute","2026-08-25T00:00:00Z",required_scope="FORMAL_RUN",external_authority_complete=True)
    after=AuthorityResolver().resolve((scoped,),"urn:test:subject","execute","2026-09-02T00:00:00Z",required_scope="FORMAL_RUN",external_authority_complete=True)
    wrong_scope=AuthorityResolver().resolve((scoped,),"urn:test:subject","execute","2026-09-02T00:00:00Z",required_scope="DIAGNOSTIC",external_authority_complete=True)
    assert before.status=="INACTIVE" and after.status=="EFFECTIVE" and wrong_scope.status=="INACTIVE"
