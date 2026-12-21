from __future__ import annotations

import hashlib
import os
from pathlib import Path
from typing import Any, Mapping

from ..protocol.errors import ControlError, ErrorDescriptor
from ..protocol.messages import canonical_bytes
from ..security.signatures import AuthorityEnvelopeVerifier
from ..security.write_boundary import WriteBoundaryPolicy

DEFAULT_ALLOWED_RECORD_TYPES = frozenset({
    "AUTHORITY_RECORD", "CAPABILITY_GRANT", "CAPABILITY_REVOCATION", "GOVERNANCE_ASSIGNMENT",
    "GOVERNANCE_DECISION", "QUALIFICATION_PROFILE", "PUBLICATION_DECISION",
})


class GovernancePackageGateway:
    def __init__(
        self,
        boundaries: WriteBoundaryPolicy,
        *,
        authority_verifier: AuthorityEnvelopeVerifier | None = None,
        allowed_types: frozenset[str] = DEFAULT_ALLOWED_RECORD_TYPES,
    ) -> None:
        self.boundaries = boundaries
        self.authority_verifier = authority_verifier
        self.allowed_types = allowed_types

    def validate(self, package: Mapping[str, Any]) -> dict[str, Any]:
        unknown_package_keys = set(package) - {"records", "authority_envelope"}
        if unknown_package_keys:
            raise ControlError(ErrorDescriptor("EW-PKG-422-PACKAGE_KEY_NOT_ALLOWED", "PACKAGE_KEY_NOT_ALLOWED", "Governance package contains unsupported or self-asserted fields.", details={"keys": sorted(unknown_package_keys)}))
        records = package.get("records")
        if not isinstance(records, list) or not records:
            raise ControlError(ErrorDescriptor("EW-PKG-422-MANIFEST_INVALID", "MANIFEST_INVALID", "Governance package has no records."))
        if self.authority_verifier is None:
            raise ControlError(ErrorDescriptor("EW-AUTH-403-NO_EFFECTIVE_AUTHORITY", "AUTHORITY_MISSING", "No immutable governance authority verifier is bound."))
        verified_authority = self.authority_verifier.verify(
            package.get("authority_envelope"),
            {"records": records},
            subject_type="GOVERNANCE_PACKAGE",
            required_action="GOVERNANCE_PACKAGE_IMPORT",
        )
        plan: list[dict[str, str]] = []
        for record in records:
            if not isinstance(record, dict) or record.get("record_type") not in self.allowed_types:
                raise ControlError(ErrorDescriptor("EW-PKG-422-PACKAGE_MEMBER_NOT_ALLOWED", "PACKAGE_MEMBER_NOT_ALLOWED", "Governance record is outside the positive allow-list."))
            if record.get("record_type") == "TRUST_ROOT_UPDATE":
                raise ControlError(ErrorDescriptor("EW-AUTH-403-TRUST_ROOT_MUTATION_PROHIBITED", "TRUST_ROOT_MUTATION_PROHIBITED", "Trust root update requires its separately typed gateway."))
            digest = hashlib.sha256(canonical_bytes(record)).hexdigest()
            relative = f"{record['record_type'].lower()}/{record.get('record_id', digest)}-{digest}.json"
            self.boundaries.require("GOVERNANCE_STORE", relative)
            plan.append({"relative_path": relative, "sha256": digest})
        return {
            "status": "WRITE_PLAN_READY",
            "write_plan": plan,
            "write_plan_hash": hashlib.sha256(canonical_bytes(plan)).hexdigest(),
            "authority_envelope_sha256": verified_authority.envelope_sha256,
            "authority_id": verified_authority.authority_id,
        }

    def commit(self, package: Mapping[str, Any], *, write_plan_hash: str, dry_run: bool) -> dict[str, Any]:
        validation = self.validate(package)
        if not dry_run and validation["write_plan_hash"] != write_plan_hash:
            raise ControlError(ErrorDescriptor("EW-STATE-409-CONFIRMATION_STALE", "CONFIRMATION_STALE", "Governance write plan changed."))
        if dry_run:
            return {
                "status": "COMPLETED",
                "outcome": "NO_OP",
                "write_plan": validation["write_plan"],
                "write_plan_hash": validation["write_plan_hash"],
                "changed_destinations": [],
            }
        created: list[Path] = []
        try:
            for record, plan in zip(package["records"], validation["write_plan"], strict=True):
                target = self.boundaries.require("GOVERNANCE_STORE", plan["relative_path"])
                target.parent.mkdir(parents=True, exist_ok=True)
                try:
                    descriptor = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                except FileExistsError as exc:
                    raise ControlError(ErrorDescriptor("EW-STATE-409-IMMUTABLE_REVISION_EXISTS", "IMMUTABLE_REVISION_EXISTS", "Governance revision already exists.")) from exc
                created.append(target)
                with os.fdopen(descriptor, "wb") as stream:
                    stream.write(canonical_bytes(record))
                    stream.flush()
                    os.fsync(stream.fileno())
        except Exception:
            for target in created:
                target.unlink(missing_ok=True)
            raise
        return {"status": "COMPLETED", "outcome": "COMMITTED", "changed_destinations": ["GOVERNANCE_STORE"]}
