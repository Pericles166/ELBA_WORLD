from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Mapping


@dataclass(frozen=True)
class LegacyKernelIdentity:
    version: str
    artifact_sha256: str
    import_manifest_sha256: str
    qualification_inherited: bool = False

    def __post_init__(self):
        if self.version != "3.5.0" or self.qualification_inherited:
            raise ValueError("HWS adapter binds 3.5.0 without qualification inheritance")


class Hws35KernelAdapter:
    def __init__(self, identity: LegacyKernelIdentity, transition: Callable[[Mapping[str, object]], Mapping[str, object]]):
        self.identity = identity; self._transition = transition

    @staticmethod
    def verify_artifact(path: str | Path, expected_sha256: str) -> None:
        observed = hashlib.sha256(Path(path).read_bytes()).hexdigest()
        if observed != expected_sha256: raise ValueError("EW-HASH-422-CONTENT_MISMATCH")

    def invoke(self, projection: Mapping[str, object]) -> Mapping[str, object]:
        if projection.get("projection_authority") != "DERIVED_NONAUTHORITATIVE":
            raise ValueError("successor checkpoint cannot be passed as legacy state")
        return dict(self._transition(dict(projection)))
