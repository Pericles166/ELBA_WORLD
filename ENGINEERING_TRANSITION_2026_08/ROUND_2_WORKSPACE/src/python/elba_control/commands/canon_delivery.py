from __future__ import annotations

import hashlib
import os
from pathlib import Path
from threading import RLock
from typing import Any, Mapping

from ..integrity.canon_binding import CanonAdmission, verify_canon_binding
from ..contracts import typed_ref_document
from ..protocol.errors import ControlError, ErrorDescriptor
from ..protocol.messages import canonical_bytes
from ..security.signatures import AuthorityEnvelopeVerifier
from ..security.write_boundary import WriteBoundaryPolicy

_ALLOWED_KINDS = {"CANON_ADMISSION_RECORD", "CANON_HISTORICAL_CONTENT", "APPROVED_PRODUCT", "CANON_CONTENT_INDEX", "CANON_BOUNDARY_ADVANCEMENT"}
_PROHIBITED_KEYS = {
    "trust_root", "trust_store", "signer_registry", "authority_root", "delegation_root",
    "qualification_root", "controller", "runtime", "latch_root", "run_root", "checkpoint_root",
    "actual_root", "ehs_activation", "evidence_store", "gui_executable", "updater", "paths", "hashes",
}


class CanonDeliveryGateway:
    def __init__(self, boundaries: WriteBoundaryPolicy, *, authority_verifier: AuthorityEnvelopeVerifier | None = None) -> None:
        self.boundaries = boundaries
        self.authority_verifier = authority_verifier
        self._commit_lock = RLock()

    def validate(self, package: Mapping[str, Any], *, current_frontier: str | None) -> dict[str, Any]:
        members = package.get("members")
        if not isinstance(members, list) or not members:
            raise ControlError(ErrorDescriptor("EW-PKG-422-MANIFEST_INVALID", "MANIFEST_INVALID", "Canon package requires declared members."))
        prohibited = sorted(key for key in _PROHIBITED_KEYS if key in package)
        if prohibited:
            raise ControlError(ErrorDescriptor("EW-AUTH-403-TRUST_ROOT_MUTATION_PROHIBITED", "TRUST_ROOT_MUTATION_PROHIBITED", "Canon delivery attempts a prohibited trust or runtime mutation.", details={"keys": prohibited}))
        plans: list[dict[str, Any]] = []
        for member in members:
            if not isinstance(member, dict) or member.get("kind") not in _ALLOWED_KINDS:
                raise ControlError(ErrorDescriptor("EW-PKG-422-PACKAGE_MEMBER_NOT_ALLOWED", "PACKAGE_MEMBER_NOT_ALLOWED", "Canon package member is outside the positive allow-list."))
            unknown = set(member) - {"kind", "relative_path", "content", "sha256", "before_sha256", "after_sha256"}
            if unknown:
                raise ControlError(ErrorDescriptor("EW-PKG-422-PACKAGE_KEY_NOT_ALLOWED", "PACKAGE_KEY_NOT_ALLOWED", "Canon member contains an unknown key.", details={"keys": sorted(unknown)}))
            relative = str(member.get("relative_path") or "")
            content = member.get("content")
            actual = hashlib.sha256(canonical_bytes(content)).hexdigest()
            if actual != member.get("sha256"):
                raise ControlError(ErrorDescriptor("EW-INTEGRITY-422-MEMBER_HASH_MISMATCH", "MEMBER_HASH_MISMATCH", "Canon member content hash does not match."))
            target = self.boundaries.require("CANON_STORE", relative)
            plans.append({"relative_path": relative, "canonical_target": str(target), "sha256": actual, "kind": member["kind"]})
        plan_hash = hashlib.sha256(canonical_bytes(plans)).hexdigest()
        return {"status": "WRITE_PLAN_READY", "current_frontier": current_frontier, "write_plan": plans, "write_plan_hash": plan_hash, "package_sha256": hashlib.sha256(canonical_bytes(package)).hexdigest()}

    def verify_admission(self, admission: CanonAdmission | None, candidate: Mapping[str, str], *, canon_frontier: str | None) -> tuple[str, tuple[str, ...]]:
        return verify_canon_binding(admission, candidate, canon_frontier=canon_frontier)

    def commit(
        self,
        package: Mapping[str, Any],
        validation: Mapping[str, Any],
        *,
        confirmation_write_plan_hash: str,
        expected_package_sha256: str,
        authority_envelope: Mapping[str, Any] | None,
        admission: CanonAdmission | None,
        candidate_binding: Mapping[str, str],
        canon_frontier: str | None,
        dry_run: bool = False,
    ) -> dict[str, Any]:
        # Serialize the complete revalidation/exclusive-create transaction.
        # This makes concurrent losers observe the winner as an immutable
        # target, while each call still rolls back only paths it created.
        with self._commit_lock:
            return self._commit_locked(
                package,
                validation,
                confirmation_write_plan_hash=confirmation_write_plan_hash,
                expected_package_sha256=expected_package_sha256,
                authority_envelope=authority_envelope,
                admission=admission,
                candidate_binding=candidate_binding,
                canon_frontier=canon_frontier,
                dry_run=dry_run,
            )

    def _commit_locked(
        self,
        package: Mapping[str, Any],
        validation: Mapping[str, Any],
        *,
        confirmation_write_plan_hash: str,
        expected_package_sha256: str,
        authority_envelope: Mapping[str, Any] | None,
        admission: CanonAdmission | None,
        candidate_binding: Mapping[str, str],
        canon_frontier: str | None,
        dry_run: bool = False,
    ) -> dict[str, Any]:
        fresh = self.validate(package, current_frontier=validation.get("current_frontier"))
        if (
            fresh["package_sha256"] != expected_package_sha256
            or fresh["write_plan_hash"] != confirmation_write_plan_hash
            or validation.get("write_plan_hash") != confirmation_write_plan_hash
        ):
            raise ControlError(ErrorDescriptor("EW-STATE-409-CONFIRMATION_STALE", "CONFIRMATION_STALE", "Package or write plan changed after validation."))
        if self.authority_verifier is None:
            raise ControlError(ErrorDescriptor("EW-AUTH-403-NO_EFFECTIVE_AUTHORITY", "AUTHORITY_MISSING", "No immutable Canon authority verifier is bound."))
        verified_authority = self.authority_verifier.verify(
            authority_envelope,
            package,
            subject_type="CANON_DELIVERY",
            required_action="CANON_DELIVERY_COMMIT",
        )
        admission_status, admission_reasons = self.verify_admission(admission, candidate_binding, canon_frontier=canon_frontier)
        if admission_status != "CANON_VERIFIED":
            raise ControlError(ErrorDescriptor(
                "EW-CANON-422-BINDING_MISMATCH" if admission is not None else "EW-CANON-422-BINDING_MISSING",
                "CANON_BINDING_MISMATCH" if admission is not None else "CANON_BINDING_MISSING",
                "Canon delivery is not bound to one active exact admission decision.",
                details={"status": admission_status, "reasons": list(admission_reasons)},
            ))
        if dry_run:
            return {
                "status": "COMPLETED",
                "outcome": "NO_OP",
                "write_plan": fresh["write_plan"],
                "write_plan_hash": fresh["write_plan_hash"],
                "authority_envelope_sha256": verified_authority.envelope_sha256,
                "canon_admission": admission_status,
                "changed_destinations": [],
            }
        committed_refs = [
            typed_ref_document({
                "ref_type": "object",
                "object_id": f"urn:elba:canon-member:{plan['relative_path']}",
                "revision_id": "1",
                "sha256": plan["sha256"],
                "schema_sha256": None,
                "artifact_path_hint": plan["relative_path"],
                "valid_time": None,
                "selector": None,
            })
            for plan in fresh["write_plan"]
        ]
        # Commit into an isolated gateway-owned boundary using exclusive creates.
        # Pointer replacement is an explicit content member and never inferred.
        staged: list[tuple[Path, bytes]] = []
        for member in package["members"]:
            target = self.boundaries.require("CANON_STORE", member["relative_path"])
            if target.exists():
                raise ControlError(ErrorDescriptor("EW-STATE-409-CANON_TARGET_EXISTS", "CANON_TARGET_EXISTS", "Immutable Canon target already exists."))
            staged.append((target, canonical_bytes(member["content"])))
        created: list[Path] = []
        try:
            for target, content in staged:
                target.parent.mkdir(parents=True, exist_ok=True)
                try:
                    descriptor = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                except FileExistsError as exc:
                    raise ControlError(ErrorDescriptor("EW-STATE-409-CANON_TARGET_EXISTS", "CANON_TARGET_EXISTS", "Immutable Canon target already exists.")) from exc
                created.append(target)
                with os.fdopen(descriptor, "wb") as stream:
                    stream.write(content)
                    stream.flush()
                    os.fsync(stream.fileno())
        except Exception:
            for target in created:
                target.unlink(missing_ok=True)
            raise
        return {
            "status": "COMPLETED",
            "outcome": "COMMITTED",
            "changed_destinations": ["CANON_STORE"],
            "committed_revision_refs": committed_refs,
        }
