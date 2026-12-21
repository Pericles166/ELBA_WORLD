from __future__ import annotations

from elba_world_runtime.entity_store import EntityRecord, EntityStore, EntityKindRegistry
from elba_world_runtime.identity import HistoricalInstant, TypedRef
from elba_world_runtime.state import ValidInterval


HASH = "0" * 64


def ref(name: str, digest: str = HASH) -> TypedRef:
    return TypedRef("object", digest, f"urn:test:{name}", f"urn:test:{name}:rev1")


def instant(label: str = "1891-01-01T00:00:00") -> HistoricalInstant:
    return HistoricalInstant.parse(label)


def entity(entity_id: str, kind: str = "state", status: str = "ACTIVE", start: str = "1891-01-01T00:00:00") -> EntityRecord:
    return EntityRecord(entity_id, kind, "v3", ValidInterval(instant(start)), status, provenance_refs=(ref("provenance"),))


def store(*entities: EntityRecord) -> EntityStore:
    return EntityStore(EntityKindRegistry(), {item.entity_id:item for item in entities}, {})
