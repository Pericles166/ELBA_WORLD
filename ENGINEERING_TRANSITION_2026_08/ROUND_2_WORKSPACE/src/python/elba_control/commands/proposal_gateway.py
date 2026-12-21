from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any, Mapping

from elba_world_runtime.canonical_json import canonical_bytes, canonical_sha256

from ..contracts import PROPOSAL_ENVELOPE_SCHEMA, require_object_ref, typed_ref_document, validate_document
from ..protocol.errors import ControlError, ErrorDescriptor, PROPOSAL_KIND_MISMATCH
from ..security.write_boundary import WriteBoundaryPolicy

_COMMANDS = {
    "resolution_proposal.create": ("RESOLUTION_CHANGE", "PROPOSAL_RESOLUTION_STORE", True),
    "resolution_proposal.revise": ("RESOLUTION_CHANGE", "PROPOSAL_RESOLUTION_STORE", False),
    "entity_change_proposal.create": ("ENTITY_CHANGE", "PROPOSAL_ENTITY_STORE", True),
    "entity_change_proposal.revise": ("ENTITY_CHANGE", "PROPOSAL_ENTITY_STORE", False),
    "branch_proposal.create": ("BRANCH_INTERVENTION", "PROPOSAL_BRANCH_STORE", True),
    "branch_proposal.revise": ("BRANCH_INTERVENTION", "PROPOSAL_BRANCH_STORE", False),
}


class ProposalGateway:
    """The only proposal write gateway; it has no runtime dependency."""

    def __init__(self, boundaries: WriteBoundaryPolicy) -> None:
        self.boundaries = boundaries

    @staticmethod
    def _partition(proposal_id: str) -> str:
        return hashlib.sha256(proposal_id.encode("utf-8", "strict")).hexdigest()

    def dispatch(
        self,
        command_type: str,
        envelope: Mapping[str, Any],
        *,
        dry_run: bool = False,
        confirmed_write_plan_hash: str | None = None,
        expected_snapshot_id: str | None = None,
        permission_context_ref: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        expected = _COMMANDS.get(command_type)
        if expected is None:
            raise ControlError(PROPOSAL_KIND_MISMATCH)
        kind, boundary_id, create = expected
        document = dict(envelope)
        if document.get("proposal_kind") != kind:
            raise ControlError(PROPOSAL_KIND_MISMATCH)
        validate_document(
            PROPOSAL_ENVELOPE_SCHEMA,
            document,
            code="EW-SCHEMA-422-PROPOSAL_INVALID",
            reason_key="PROPOSAL_INVALID",
            summary="Proposal does not conform to its exact WP01 variant.",
        )
        if canonical_sha256(document["payload"]) != document["payload_sha256"]:
            raise ControlError(
                ErrorDescriptor(
                    "EW-HASH-422-CONTENT_MISMATCH",
                    "HASH_MISMATCH",
                    "Proposal payload hash is not its canonical payload digest.",
                )
            )
        proposal_id = str(document["proposal_id"])
        revision = int(document["revision"])
        base_snapshot = require_object_ref(document["base_snapshot_ref"], field="proposal.base_snapshot_ref")
        permission_ref = require_object_ref(document["proposal_permission_ref"], field="proposal.proposal_permission_ref")
        if expected_snapshot_id is not None and base_snapshot.sha256 != expected_snapshot_id:
            raise ControlError(
                ErrorDescriptor(
                    "EW-STATE-409-SNAPSHOT_STALE",
                    "SNAPSHOT_STALE",
                    "Proposal base snapshot differs from the command snapshot.",
                )
            )
        if permission_context_ref is not None and permission_ref.to_dict() != dict(permission_context_ref):
            raise ControlError(
                ErrorDescriptor(
                    "EW-AUTH-403-ACCESS_DENIED",
                    "ACCESS_DENIED",
                    "Proposal permission ref differs from the command permission context.",
                )
            )
        predecessor_value = document["previous_revision_ref"]
        if create:
            if revision != 1 or predecessor_value is not None:
                raise ControlError(
                    ErrorDescriptor(
                        "EW-SCHEMA-422-PROPOSAL_CREATE_INVALID",
                        "PROPOSAL_CREATE_INVALID",
                        "Proposal creation requires revision 1 and no predecessor.",
                    )
                )
        else:
            predecessor = require_object_ref(predecessor_value, field="proposal.previous_revision_ref")
            current = self._current(boundary_id, proposal_id)
            if (
                revision <= 1
                or current is None
                or predecessor.object_id != proposal_id
                or predecessor.revision_id != str(revision - 1)
                or predecessor.sha256 != current["content_sha256"]
                or current["proposal"]["revision"] != revision - 1
                or current["proposal"]["proposal_kind"] != kind
                or current["proposal"]["base_snapshot_ref"] != document["base_snapshot_ref"]
            ):
                raise ControlError(
                    ErrorDescriptor(
                        "EW-STATE-409-PROPOSAL_PREDECESSOR_STALE",
                        "PROPOSAL_PREDECESSOR_STALE",
                        "Proposal predecessor/base snapshot is not the exact current revision.",
                    )
                )
        content_hash = canonical_sha256(document)
        record = {
            "storage_version": "1.0.0",
            "logical_store": boundary_id,
            "non_executable": True,
            "proposal": document,
            "content_sha256": content_hash,
        }
        relative = Path(self._partition(proposal_id)) / f"{revision:08d}-{content_hash}.json"
        destination = self.boundaries.require(boundary_id, relative)
        write_plan = {
            "boundary_id": boundary_id,
            "relative_target": relative.as_posix(),
            "content_sha256": content_hash,
        }
        if dry_run:
            return {
                "status": "COMPLETED",
                "outcome": "NO_OP",
                "write_plan": write_plan,
                "write_plan_hash": canonical_sha256(write_plan),
                "changed_destinations": [],
            }
        if confirmed_write_plan_hash != canonical_sha256(write_plan):
            raise ControlError(
                ErrorDescriptor(
                    "EW-WB-409-WRITE_PLAN_CHANGED",
                    "WRITE_PLAN_CHANGED",
                    "Fresh proposal write plan differs from the confirmed plan.",
                )
            )
        destination.parent.mkdir(parents=True, exist_ok=True)
        try:
            descriptor = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        except FileExistsError as exc:
            raise ControlError(
                ErrorDescriptor(
                    "EW-STATE-409-IMMUTABLE_REVISION_EXISTS",
                    "IMMUTABLE_REVISION_EXISTS",
                    "Proposal revision already exists.",
                )
            ) from exc
        try:
            with os.fdopen(descriptor, "wb") as stream:
                stream.write(canonical_bytes(record))
                stream.flush()
                os.fsync(stream.fileno())
        except Exception:
            destination.unlink(missing_ok=True)
            raise
        reference = {
            "ref_type": "object",
            "object_id": proposal_id,
            "revision_id": str(revision),
            "sha256": content_hash,
            "schema_sha256": None,
            "artifact_path_hint": None,
            "valid_time": None,
            "selector": None,
        }
        return {
            "status": "COMPLETED",
            "outcome": "COMMITTED",
            "committed_revision_refs": [typed_ref_document(reference)],
            "changed_destinations": [boundary_id],
        }

    def _current(self, boundary_id: str, proposal_id: str) -> Mapping[str, Any] | None:
        directory = self.boundaries.require(boundary_id, self._partition(proposal_id))
        if not directory.exists():
            return None
        candidates = sorted(directory.glob("*.json"))
        if not candidates:
            return None
        value = json.loads(candidates[-1].read_text(encoding="utf-8"))
        if not isinstance(value, dict) or value.get("content_sha256") != canonical_sha256(value.get("proposal")):
            raise IOError("proposal store integrity failure")
        return value

    def current_revision(self, command_type: str, proposal_id: str) -> int:
        expected = _COMMANDS.get(command_type)
        if expected is None:
            return 0
        current = self._current(expected[1], proposal_id)
        return 0 if current is None else int(current["proposal"]["revision"])

    def query(self, operation: str, request: Mapping[str, Any]) -> dict[str, Any]:
        if operation not in {"query-proposals", "get-proposal", "get-proposal-history"}:
            raise ValueError(f"unsupported proposal query: {operation}")
        proposal_id = request.get("proposal_id")
        if operation != "query-proposals" and (not isinstance(proposal_id, str) or not proposal_id):
            raise ControlError(ErrorDescriptor("EW-PROTO-400-PAYLOAD_INVALID", "PAYLOAD_INVALID", "Proposal identity is required."))
        records: list[dict[str, Any]] = []
        for boundary_id in sorted({item[1] for item in _COMMANDS.values()}):
            root = self.boundaries.require(boundary_id, ".")
            if not root.exists():
                continue
            candidates = root.rglob("*.json") if proposal_id is None else (root / self._partition(proposal_id)).glob("*.json")
            for path in candidates:
                value = json.loads(path.read_text(encoding="utf-8"))
                proposal = value.get("proposal")
                if not isinstance(proposal, dict) or value.get("content_sha256") != canonical_sha256(proposal):
                    raise IOError("proposal store integrity failure")
                if proposal_id is None or proposal.get("proposal_id") == proposal_id:
                    records.append(value)
        records.sort(key=lambda item: (item["proposal"]["proposal_id"], item["proposal"]["revision"]))
        if operation == "get-proposal" and records:
            records = [records[-1]]
        page = request.get("page", {})
        cursor = int((page.get("cursor") if isinstance(page, Mapping) else None) or 0)
        limit = int(page.get("limit", 100)) if isinstance(page, Mapping) else 100
        selected = records[cursor : cursor + limit]
        refs = [
            {
                "ref_type": "object", "object_id": item["proposal"]["proposal_id"],
                "revision_id": str(item["proposal"]["revision"]), "sha256": item["content_sha256"],
                "schema_sha256": None, "artifact_path_hint": None, "valid_time": None, "selector": None,
            }
            for item in selected
        ]
        return {
            "status": "READY",
            "items": [item["proposal"] for item in selected],
            "source_refs": refs,
            "next_cursor": cursor + limit if cursor + limit < len(records) else None,
            "partial": False,
            "stable_ordering_key": "proposal_id/revision",
            "integrity_summary": "KIND_ISOLATED_PROPOSAL_STORES",
        }

    def create_resolution(self, value: Mapping[str, Any], **kwargs: Any) -> dict[str, Any]:
        return self.dispatch("resolution_proposal.create", value, **kwargs)

    def revise_resolution(self, value: Mapping[str, Any], **kwargs: Any) -> dict[str, Any]:
        return self.dispatch("resolution_proposal.revise", value, **kwargs)

    def create_entity_change(self, value: Mapping[str, Any], **kwargs: Any) -> dict[str, Any]:
        return self.dispatch("entity_change_proposal.create", value, **kwargs)

    def revise_entity_change(self, value: Mapping[str, Any], **kwargs: Any) -> dict[str, Any]:
        return self.dispatch("entity_change_proposal.revise", value, **kwargs)

    def create_branch_intervention(self, value: Mapping[str, Any], **kwargs: Any) -> dict[str, Any]:
        return self.dispatch("branch_proposal.create", value, **kwargs)

    def revise_branch_intervention(self, value: Mapping[str, Any], **kwargs: Any) -> dict[str, Any]:
        return self.dispatch("branch_proposal.revise", value, **kwargs)
