"""Strict consumer of the shared V3 wire-error catalog.

No control-plane error vocabulary is maintained here. The JSON contract is
the sole authority and both code and localization-neutral reason key are
validated as a bijection before any descriptor can be emitted.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping


_CODE_PATTERN = re.compile(r"^EW-[A-Z][A-Z0-9]*-[1-5][0-9]{2}-[A-Z][A-Z0-9_]*$")


def _shared_catalog_path() -> Path:
    for parent in Path(__file__).resolve().parents:
        candidate = parent / "contracts" / "v3" / "protocol" / "error-code-catalog.json"
        if candidate.is_file():
            return candidate
    raise RuntimeError("shared V3 error-code catalog cannot be located")


@dataclass(frozen=True, slots=True)
class CatalogEntry:
    code: str
    reason_key: str
    http_status: int
    retryable: bool
    severity: str


class ErrorCatalog:
    def __init__(self, entries: tuple[CatalogEntry, ...]) -> None:
        self.entries = entries
        self.by_code = {entry.code: entry for entry in entries}
        self.by_reason = {entry.reason_key: entry for entry in entries}
        if not entries or len(self.by_code) != len(entries) or len(self.by_reason) != len(entries):
            raise RuntimeError("shared error catalog is empty or not bijective")

    @classmethod
    def load(cls, source: str | Path) -> "ErrorCatalog":
        document = json.loads(Path(source).read_text(encoding="utf-8"))
        if not isinstance(document, Mapping) or not isinstance(document.get("errors"), list):
            raise RuntimeError("shared error catalog has an invalid root")
        entries: list[CatalogEntry] = []
        for index, value in enumerate(document["errors"]):
            if not isinstance(value, Mapping):
                raise RuntimeError(f"shared error catalog entry {index} is not an object")
            try:
                entry = CatalogEntry(
                    code=str(value["code"]),
                    reason_key=str(value["reason_key"]),
                    http_status=int(value["http_status"]),
                    retryable=value["retryable"],
                    severity=str(value["severity"]),
                )
            except (KeyError, TypeError, ValueError) as exc:
                raise RuntimeError(f"shared error catalog entry {index} is incomplete") from exc
            if not _CODE_PATTERN.fullmatch(entry.code):
                raise RuntimeError(f"shared error catalog entry {index} has an invalid wire code")
            if not entry.reason_key or not isinstance(entry.retryable, bool):
                raise RuntimeError(f"shared error catalog entry {index} has invalid semantics")
            entries.append(entry)
        return cls(tuple(entries))

    def resolve(self, value: str) -> CatalogEntry:
        entry = self.by_code.get(value) or self.by_reason.get(value)
        if entry is None:
            raise KeyError(f"unmapped shared error: {value}")
        return entry

    def require_pair(self, code: str, reason_key: str) -> CatalogEntry:
        entry = self.by_code.get(code)
        if entry is None or entry.reason_key != reason_key or self.by_reason.get(reason_key) is not entry:
            raise RuntimeError(f"unmapped or non-bijective wire error pair: {code}/{reason_key}")
        return entry


CATALOG = ErrorCatalog.load(_shared_catalog_path())
BY_CODE = CATALOG.by_code
BY_REASON = CATALOG.by_reason


def resolve(value: str) -> CatalogEntry:
    return CATALOG.resolve(value)


def require_pair(code: str, reason_key: str) -> CatalogEntry:
    return CATALOG.require_pair(code, reason_key)
