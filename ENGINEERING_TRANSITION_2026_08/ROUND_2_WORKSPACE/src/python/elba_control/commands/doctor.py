from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
from pathlib import Path
from typing import Iterable, Mapping

from ..integrity.manifests import ManifestMember, verify_tree


@dataclass(frozen=True, slots=True)
class DoctorSubject:
    subject_id: str
    root: Path
    qualified_members: tuple[ManifestMember, ...]
    qualification_subject_sha256: str
    installer_import_origin: str


class DoctorCommand:
    """Identity/drift doctor; this never reports mere operational health as qualification."""

    def inspect(self, subjects: Iterable[DoctorSubject]) -> dict:
        reports=[]
        for subject in subjects:
            result=verify_tree(subject.root,subject.qualified_members)
            reports.append({
                "subject_id":subject.subject_id,
                "qualification_subject_sha256":subject.qualification_subject_sha256,
                "installer_import_origin":subject.installer_import_origin,
                "source_drift":result.status,
                "qualified_successor":False if result.status!="MATCH" else "REQUIRES_SEPARATE_QUALIFICATION_DECISION",
                "comparison":asdict(result),
            })
        return {"status":"DRIFTED" if any(item["source_drift"]!="MATCH" for item in reports) else "IDENTITY_MATCH_NO_SUCCESSOR_DECISION", "subjects":reports}

    def inspect_controller_reconciliation(
        self,
        *,
        drift_binding_path: str | Path,
        live_controller_root: str | Path,
        provenance_paths: Iterable[str | Path] = (),
    ) -> dict:
        """Verify the historical 41/40 comparison against the live read-only tree."""

        binding_source = Path(drift_binding_path).resolve(strict=True)
        live_root = Path(live_controller_root).resolve(strict=True)
        document = json.loads(binding_source.read_text(encoding="utf-8"))
        required = {
            "qualified_file_count": 41,
            "current_file_count": 40,
            "counts": {"added": 0, "removed": 1, "modified": 4, "unchanged": 36},
            "status": "DRIFT_CONFIRMED_NOT_A_QUALIFIED_SUCCESSOR",
        }
        structure_match = all(document.get(name) == expected for name, expected in required.items())
        checked: list[dict] = []
        live_match = True
        for member in document.get("files", []):
            relative = Path(str(member.get("path") or ""))
            candidate = (live_root / relative).resolve(strict=False)
            try:
                candidate.relative_to(live_root)
            except ValueError:
                live_match = False
                checked.append({"path": relative.as_posix(), "status": "BOUNDARY_INVALID"})
                continue
            expected_current = member.get("current_sha256")
            if expected_current is None:
                status = "EXPECTED_ABSENT" if not candidate.exists() else "UNEXPECTEDLY_PRESENT"
                actual = None if not candidate.is_file() else hashlib.sha256(candidate.read_bytes()).hexdigest()
                live_match &= status == "EXPECTED_ABSENT"
            elif not candidate.is_file():
                status, actual = "MISSING", None
                live_match = False
            else:
                actual = hashlib.sha256(candidate.read_bytes()).hexdigest()
                status = "MATCH" if actual == expected_current else "DRIFTED_SINCE_RECONCILIATION"
                live_match &= status == "MATCH"
            checked.append({"path": relative.as_posix(), "expected_current_sha256": expected_current, "actual_sha256": actual, "status": status})
        provenance = []
        for item in provenance_paths:
            source = Path(item).resolve(strict=True)
            provenance.append({
                "path": str(source),
                "sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
                "origin": "ROUND2_IMPORTED_PROVENANCE_RECORD",
            })
        integrity = structure_match and live_match and len(checked) == 41
        return {
            "status": "DRIFT_CONFIRMED_NOT_A_QUALIFIED_SUCCESSOR" if integrity else "RECONCILIATION_EVIDENCE_DRIFTED",
            "qualified_subject": {
                "file_count": document.get("qualified_file_count"),
                "inventory_sha256": document.get("qualified_inventory_sha256"),
            },
            "live_subject": {
                "file_count": document.get("current_file_count"),
                "inventory_sha256": document.get("current_inventory_sha256"),
            },
            "comparison_counts": document.get("counts"),
            "official_execution_admission_impact": document.get("official_execution_admission_impact"),
            "source_drift_detected": integrity,
            "qualified_successor": False,
            "external_authority_reconciliation_required": True,
            "requalification_evidence": False,
            "binding_artifact": {
                "path": str(binding_source),
                "sha256": hashlib.sha256(binding_source.read_bytes()).hexdigest(),
            },
            "installer_migration_provenance": provenance,
            "live_file_verification": checked,
        }
