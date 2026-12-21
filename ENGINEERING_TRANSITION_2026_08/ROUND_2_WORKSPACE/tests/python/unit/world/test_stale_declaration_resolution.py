from __future__ import annotations

from elba_world_runtime.provenance import StateDeclaration, StaleDeclarationEvaluator

from .helpers import ref


def _declaration(identity, state, recorded, supersedes=(), valid_until=None):
    return StateDeclaration(
        identity,
        "urn:elba:runtime:frontier",
        state,
        recorded,
        valid_until,
        recorded,
        tuple(supersedes),
        (ref("authority-" + identity),),
        ref("source-" + identity),
    )


def test_stale_declaration_uses_explicit_supersession_not_filename_or_mtime():
    old = _declaration("z-filename-current", "CURRENT", "2026-01-01T00:00:00Z")
    successor = _declaration("a-detached-successor", "ACTIVE", "2026-08-01T00:00:00Z", (old.declaration_id,))
    decision = StaleDeclarationEvaluator().evaluate((successor, old), old.subject_id, "2026-08-25T00:00:00Z")
    assert decision.status == "CURRENT"
    assert decision.current_declaration_id == "a-detached-successor"
    assert decision.stale_declaration_ids == ("z-filename-current",)
    assert decision.evidence_path == ("a-detached-successor", "z-filename-current")


def test_missing_external_predecessor_is_not_inferred_absent():
    detached = _declaration("detached", "ACTIVE", "2026-08-01T00:00:00Z", ("external-authority",))
    decision = StaleDeclarationEvaluator().evaluate((detached,), detached.subject_id, "2026-08-25T00:00:00Z")
    assert decision.status == "EXTERNAL_AUTHORITY_RECONCILIATION_REQUIRED"
