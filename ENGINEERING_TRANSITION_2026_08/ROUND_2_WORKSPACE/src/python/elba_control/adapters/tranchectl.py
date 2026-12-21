from __future__ import annotations

import hashlib
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Mapping


LEGACY_TRANCHE_EVIDENCE: Mapping[str, tuple[str, str]] = {
    "tranchectl": ("HWS/tools/tranchectl/tranchectl.py", "3b446f98512ae828b973193ea70ba814f49a98c0b87d7bd1cf7f7fce11aa5253"),
    "standing_delegation": ("HWS/governance/ELBA_WORLD_MAIN_GOVERNANCE_STANDING_DELEGATION_v1.0.json", "46909f362e7f8ca4236495984942da626d0d0e187f49303f76e5296323b18af6"),
    "workflow_decision": ("Governance/Methodology/Tranche/ELBA_WORLD_PROJECT_AUTHOR_TRANCHE_WORKFLOW_DECISION_v1.0.json", "5b936557be36b6a3d7511ec7a74a80ba815fc732a7ee9a477824ea5a3a4f80ac"),
    "standing_delegation_addendum": ("Governance/Methodology/Tranche/ELBA_WORLD_MAIN_GOVERNANCE_STANDING_DELEGATION_ADDENDUM_v1.1.json", "90d98016f479ba74e28b04ba8690b52adc253c056305618388c73e3985c4c844"),
    "continuation_qualification": ("HWS/governance/ELBA_WORLD_OFFICIAL_LOCAL_CONTINUATION_AUTHORITY_QUALIFICATION_v1.0.json", "0f11006795a5a0a19ee4970ef8b26c9f1ee74ff634cbd540aca3e25b2964e48f"),
    "parent_authority": ("HWS/official_tranches/tranchectl/ELBA1890_TRANCHE_1891_03_08_001/TRANCHE_AUTHORITY.json", "0a454f3cc5d9239737b57af63d92debaab196cd6eebe9a1925e91234bc3c890f"),
    "terminal_state": ("HWS/official_tranches/tranchectl/ELBA1890_TRANCHE_1891_03_08_001/TRANCHE_STATE.json", "1542f96a8fbdbab5e2d381fcb645883bb834f0ef4a13bd76ffc83cc98db7d27e"),
}


@dataclass(frozen=True, slots=True)
class LegacyEvidenceMember:
    name: str
    source_path: str
    expected_sha256: str
    actual_sha256: str | None
    status: str


class TranchectlAdapter:
    """Evidence-only projection. It intentionally exposes no execute method."""

    def __init__(self, project_root: str | Path) -> None:
        self.project_root = Path(project_root).resolve(strict=True)

    def project(self) -> dict:
        members: list[LegacyEvidenceMember] = []
        for name, (relative, expected) in LEGACY_TRANCHE_EVIDENCE.items():
            candidate = (self.project_root / relative).resolve(strict=False)
            try:
                candidate.relative_to(self.project_root)
            except ValueError:
                members.append(LegacyEvidenceMember(name, str(candidate), expected, None, "BOUNDARY_INVALID"))
                continue
            if not candidate.is_file():
                members.append(LegacyEvidenceMember(name, str(candidate), expected, None, "MISSING"))
                continue
            actual = hashlib.sha256(candidate.read_bytes()).hexdigest()
            members.append(LegacyEvidenceMember(name, str(candidate), expected, actual, "MATCH" if actual == expected else "DRIFTED"))
        return {
            "status": "MATCH" if all(item.status == "MATCH" for item in members) else "DRIFTED_OR_INCOMPLETE",
            "historical_only": True,
            "reusable_authority": False,
            "members": [asdict(item) for item in members],
        }
