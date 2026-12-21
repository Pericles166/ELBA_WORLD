from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable

from .manifests import ManifestMember, verify_tree


@dataclass(frozen=True, slots=True)
class ComponentAttestation:
    component_id: str
    subject_sha256: str
    qualification_status: str
    live_status: str
    import_origin: str
    drift: dict


def attest_component(component_id: str, root: str | Path, members: Iterable[ManifestMember], *, subject_sha256: str, qualification_status: str, import_origin: str) -> ComponentAttestation:
    verification = verify_tree(root, members)
    return ComponentAttestation(component_id, subject_sha256, qualification_status, verification.status, import_origin, asdict(verification))
