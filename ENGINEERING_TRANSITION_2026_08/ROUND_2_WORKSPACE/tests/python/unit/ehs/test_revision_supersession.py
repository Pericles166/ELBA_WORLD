from __future__ import annotations

from dataclasses import FrozenInstanceError, replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from elba_ehs.catalog.store import EHSObjectStore, SQLiteEHSObjectStore
from elba_ehs.core import EHSConflictError, EHSValidationError
from elba_ehs.synthesis.revision import create_revision
from elba_ehs.validation.schemas import canonical_object_ref_for

from .fixtures import NOW, charter, ref


class RevisionSupersessionTests(unittest.TestCase):
    def test_store_requires_exact_predecessor_and_preserves_old_revision(self) -> None:
        store = EHSObjectStore()
        first_value = charter()
        second_value = replace(first_value, revision=2, subject="European and global political economy")
        first = store.append(
            kind="research-charter",
            object_id=first_value.charter_id,
            revision=1,
            value=first_value,
        )
        second = store.append(
            kind="research-charter",
            object_id=second_value.charter_id,
            revision=2,
            value=second_value,
            predecessor_ref=first.ref,
        )
        self.assertEqual(first_value, store.resolve(first.ref))
        self.assertEqual(second_value, store.resolve(second.ref))
        with self.assertRaisesRegex(EHSConflictError, "EHS_DOMAIN_PROJECTION_CONFLICT"):
            store.append(
                kind="research-charter",
                object_id=second_value.charter_id,
                revision=2,
                value=replace(second_value, subject="silent rewrite"),
                predecessor_ref=first.ref,
            )

    def test_governed_store_rejects_untyped_payload_without_writes(self) -> None:
        store = EHSObjectStore()
        with self.assertRaisesRegex(EHSValidationError, "EHS_SCHEMA_TYPE_MISMATCH"):
            store.append(
                kind="claim",
                object_id="claim-1",
                revision=1,
                value={"claim_id": "claim-1", "claim_text": "untyped bypass"},
            )
        self.assertEqual((), store.records())

    def test_revision_record_binds_successor_without_mutating_predecessor(self) -> None:
        predecessor_value = charter()
        predecessor = canonical_object_ref_for(
            "research-charter",
            predecessor_value.charter_id,
            predecessor_value.revision,
            predecessor_value,
        )
        successor_value = replace(
            predecessor_value,
            revision=2,
            subject="European and global political economy",
        )
        successor = canonical_object_ref_for(
            "research-charter",
            successor_value.charter_id,
            successor_value.revision,
            successor_value,
        )
        revision = create_revision(
            revision_id="revision-2",
            predecessor_ref=predecessor,
            changed_fields=("claim_text",),
            change_reason="new evidence",
            author_principal_id="author",
            agent_run_ref=None,
            dependency_refs=(ref("evidence-item", "new"),),
            impact_preview_ref=ref("revision-impact", "preview"),
            supersedes_refs=(predecessor,),
            created_at=NOW,
            successor_ref=successor,
            successor_value=successor_value,
        )
        self.assertEqual(successor.sha256, revision.successor_content_sha256)
        with self.assertRaisesRegex(EHSValidationError, "EHS_REVISION_SUCCESSOR_HASH_MISMATCH"):
            create_revision(
                revision_id="revision-tampered",
                predecessor_ref=predecessor,
                changed_fields=("subject",),
                change_reason="tampered ref",
                author_principal_id="author",
                agent_run_ref=None,
                dependency_refs=(ref("evidence-item", "new"),),
                impact_preview_ref=ref("revision-impact", "preview"),
                supersedes_refs=(predecessor,),
                created_at=NOW,
                successor_ref=replace(successor, sha256=ref("research-charter", "wrong").sha256),
                successor_value=successor_value,
            )
        with self.assertRaises(FrozenInstanceError):
            revision.change_reason = "silent rewrite"  # type: ignore[misc]

    def test_sqlite_ledger_rehydrates_typed_objects_after_restart(self) -> None:
        value = charter()
        with TemporaryDirectory() as directory:
            database = Path(directory) / "ehs-ledger.sqlite3"
            with SQLiteEHSObjectStore(database) as store:
                receipt = store.append(kind="research-charter", object_id=value.charter_id, revision=1, value=value)
            with SQLiteEHSObjectStore(database) as reopened:
                self.assertEqual(value, reopened.resolve(receipt.ref))
                reopened.verify()
