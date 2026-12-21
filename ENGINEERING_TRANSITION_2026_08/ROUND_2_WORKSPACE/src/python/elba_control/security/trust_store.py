from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True, slots=True)
class TrustKey:
    key_id: str
    profile: str
    public_key_base64url: str
    permitted_subject_types: tuple[str, ...]
    valid_from: datetime
    valid_until: datetime | None
    revoked_from: datetime | None = None


class TrustStore:
    def __init__(self, keys: tuple[TrustKey, ...]) -> None:
        self._keys = {key.key_id: key for key in keys}

    def resolve(self, key_id: str, subject_type: str, at: datetime) -> TrustKey | None:
        key = self._keys.get(key_id)
        if not key or subject_type not in key.permitted_subject_types:
            return None
        if at < key.valid_from or (key.valid_until and at >= key.valid_until) or (key.revoked_from and at >= key.revoked_from):
            return None
        return key
