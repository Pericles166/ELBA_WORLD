from __future__ import annotations

"""Counter-addressed random streams.

Every draw is scoped by realization, month, federate, entity and channel.  A
country's stochastic history therefore does not depend on JSON key order or on
whether an unrelated country is added to the scenario.
"""

import hashlib
import math
import copy
from dataclasses import dataclass, field
from typing import Iterable

import numpy as np

from .processes import PROCESS_REGISTRY, ProcessRegistryError, resolve_process
from .state import canonical_json_hash
from .version import (
    RNG_ACCESS_TRACE_SCHEMA,
    RNG_ADDRESS_SCHEMA,
    RNG_COUPLING_REPORT_SCHEMA,
)


def _stable_u64(text: str) -> int:
    digest = hashlib.blake2b(text.encode("utf-8"), digest_size=8).digest()
    return int.from_bytes(digest, "little", signed=False)


class UnregisteredRandomProcessError(RuntimeError):
    pass


class DuplicateRandomAccessError(RuntimeError):
    pass


def semantic_counter_scope(address: dict) -> str:
    return (
        f"process:{address['process']}:version:{address['process_version']}:"
        f"time:{address['time']}:entity:{address['entity']}:"
        f"counterparty:{address['counterparty']}:event:{address['event']}:"
        f"channel:{address['channel']}:draw:{address['draw_index']}"
    )


@dataclass
class RNGAccessTrace:
    fidelity: str
    realization_id: str
    _records: dict[str, dict] = field(default_factory=dict)

    def record(
        self,
        address: dict,
        primitive: str,
        primitive_value_sha256: str,
    ) -> None:
        record = {
            "address": address,
            "primitive": str(primitive),
            "primitive_value_sha256": primitive_value_sha256,
            "address_sha256": canonical_json_hash(address),
            "primitive_address_sha256": canonical_json_hash(
                {"address": address, "primitive": primitive}
            ),
        }
        key = record["address_sha256"]
        if key in self._records:
            raise DuplicateRandomAccessError(
                "semantic random address was consumed more than once: " + key
            )
        self._records[key] = record

    def snapshot(self) -> dict[str, dict]:
        return copy.deepcopy(self._records)

    def restore(self, snapshot: dict[str, dict]) -> None:
        self._records = copy.deepcopy(snapshot)

    def to_document(self) -> dict:
        payload = {
            "schema": RNG_ACCESS_TRACE_SCHEMA,
            "address_schema": RNG_ADDRESS_SCHEMA,
            "fidelity": str(self.fidelity).upper(),
            "realization_id": self.realization_id,
            "accesses": [self._records[key] for key in sorted(self._records)],
        }
        payload["trace_sha256"] = canonical_json_hash(payload)
        return payload


def validate_rng_access_trace(
    document: dict,
    *,
    realization_id: str | None = None,
    fidelity: str | None = None,
) -> dict:
    if not isinstance(document, dict) or set(document) != {
        "schema",
        "address_schema",
        "fidelity",
        "realization_id",
        "accesses",
        "trace_sha256",
    }:
        raise ValueError("RNG access-trace field coverage mismatch")
    if document.get("schema") != RNG_ACCESS_TRACE_SCHEMA:
        raise ValueError("unsupported RNG access-trace schema")
    if document.get("address_schema") != RNG_ADDRESS_SCHEMA:
        raise ValueError("RNG access-trace address schema mismatch")
    if realization_id is not None and document.get("realization_id") != realization_id:
        raise ValueError("RNG access-trace realization identity mismatch")
    if fidelity is not None and document.get("fidelity") != str(fidelity).upper():
        raise ValueError("RNG access-trace fidelity mismatch")
    if document.get("fidelity") not in {"ROM", "DETAILED"}:
        raise ValueError("RNG access-trace fidelity must be ROM or DETAILED")
    accesses = document.get("accesses")
    if not isinstance(accesses, list):
        raise ValueError("RNG access-trace accesses must be an array")
    seen: set[str] = set()
    for access in accesses:
        if not isinstance(access, dict) or not isinstance(access.get("address"), dict):
            raise ValueError("invalid RNG access record")
        address = access["address"]
        required = {
            "schema",
            "realization_id",
            "process",
            "process_version",
            "entity",
            "counterparty",
            "time",
            "event",
            "channel",
            "draw_index",
        }
        if set(address) != required:
            raise ValueError("RNG semantic address field coverage mismatch")
        if address["schema"] != RNG_ADDRESS_SCHEMA:
            raise ValueError("RNG semantic address schema mismatch")
        if address["realization_id"] != document.get("realization_id"):
            raise ValueError("RNG semantic address realization mismatch")
        if not isinstance(address["entity"], str) or not isinstance(address["event"], str):
            raise ValueError("RNG semantic address entity/event type mismatch")
        if not isinstance(address["channel"], str) or not address["channel"]:
            raise ValueError("RNG semantic address channel missing")
        if address["counterparty"] is not None and not isinstance(
            address["counterparty"], str
        ):
            raise ValueError("RNG semantic address counterparty type mismatch")
        for field_name in ("time", "draw_index"):
            value = address[field_name]
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"RNG semantic address {field_name} must be non-negative integer")
        process = PROCESS_REGISTRY.get(address["process"])
        if process is None or address["process_version"] != process.version:
            raise ValueError("RNG semantic address process/version mismatch")
        expected_primitive = {
            "normal": "normal_box_muller",
            "uniform": "uniform01",
            "categorical_uniform": "categorical_uniform01",
        }[process.primitive]
        if access.get("primitive") != expected_primitive:
            raise ValueError("RNG primitive type does not match process registry")
        address_sha = canonical_json_hash(address)
        if access.get("address_sha256") != address_sha:
            raise ValueError("RNG address hash mismatch")
        expected_primitive_address = canonical_json_hash(
            {"address": address, "primitive": access.get("primitive")}
        )
        if access.get("primitive_address_sha256") != expected_primitive_address:
            raise ValueError("RNG primitive-address hash mismatch")
        value_sha = access.get("primitive_value_sha256")
        if (
            not isinstance(value_sha, str)
            or len(value_sha) != 64
            or any(character not in "0123456789abcdef" for character in value_sha)
        ):
            raise ValueError("RNG primitive value hash missing")
        if address_sha in seen:
            raise ValueError("duplicate RNG semantic address in trace")
        seen.add(address_sha)
    if [access["address_sha256"] for access in accesses] != sorted(seen):
        raise ValueError("RNG access-trace addresses are not in canonical order")
    unsigned = {key: copy.deepcopy(value) for key, value in document.items() if key != "trace_sha256"}
    if document.get("trace_sha256") != canonical_json_hash(unsigned):
        raise ValueError("RNG access-trace hash mismatch")
    return {
        "passed": True,
        "fidelity": document["fidelity"],
        "realization_id": document["realization_id"],
        "access_count": len(accesses),
        "trace_sha256": document["trace_sha256"],
    }


class _RandomAccessHandle:
    def __init__(self, gateway, spec, entity: str, counterparty: str | None, channel: str):
        self.gateway = gateway
        self.spec = spec
        self.entity = str(entity)
        self.counterparty = None if counterparty is None else str(counterparty)
        self.channel = str(channel)

    def _address(self, draw_index: int) -> dict:
        return {
            "schema": RNG_ADDRESS_SCHEMA,
            "realization_id": self.gateway.realization_id,
            "process": self.spec.process_id,
            "process_version": self.spec.version,
            "entity": self.entity,
            "counterparty": self.counterparty,
            "time": int(self.gateway.month_index),
            "event": self.gateway.event,
            "channel": self.channel,
            "draw_index": int(draw_index),
        }

    def _next_address(self) -> dict:
        return self._address(
            self.gateway.next_draw_index(
                self.spec.process_id,
                self.entity,
                self.counterparty,
                self.channel,
                self.gateway.event,
            )
        )

    def _uniforms(self, address: dict, count: int) -> list[float]:
        counter = CounterRNG(self.gateway.master_seed)
        return [
            counter.scalar_uniform(
                self.gateway.sample_index,
                semantic_counter_scope(address),
                lane,
            )
            for lane in range(int(count))
        ]

    def normal(self, mean: float = 0.0, sd: float = 1.0, size=None):
        if size is not None:
            raise ValueError("RandomGateway normal() requires scalar draws and explicit draw_index")
        address = self._next_address()
        u1, u2 = self._uniforms(address, 2)
        u1 = max(u1, np.finfo(float).tiny)
        self.gateway.trace.record(
            address,
            "normal_box_muller",
            canonical_json_hash({"u1": u1, "u2": u2}),
        )
        return float(mean) + float(sd) * math.sqrt(-2.0 * math.log(u1)) * math.cos(2.0 * math.pi * u2)

    def uniform(self, low: float = 0.0, high: float = 1.0, size=None):
        if size is not None:
            raise ValueError("RandomGateway uniform() requires scalar draws and explicit draw_index")
        address = self._next_address()
        value = self._uniforms(address, 1)[0]
        self.gateway.trace.record(address, "uniform01", canonical_json_hash(value))
        return float(low) + (float(high) - float(low)) * value

    def random(self, size=None):
        return self.uniform(0.0, 1.0, size=size)

    def choice(self, a, p=None):
        size = int(a) if isinstance(a, (int, np.integer)) else len(a)
        if size <= 0:
            raise ValueError("choice population must be positive")
        probabilities = np.asarray(p if p is not None else np.full(size, 1.0 / size), dtype=float)
        if probabilities.shape != (size,) or np.any(probabilities < 0) or probabilities.sum() <= 0:
            raise ValueError("invalid choice probabilities")
        probabilities = probabilities / probabilities.sum()
        address = self._next_address()
        value = self._uniforms(address, 1)[0]
        self.gateway.trace.record(address, "categorical_uniform01", canonical_json_hash(value))
        index = int(np.searchsorted(np.cumsum(probabilities), value, side="right"))
        index = min(size - 1, index)
        return index if isinstance(a, (int, np.integer)) else a[index]


class RandomGateway:
    """Fail-closed semantic random-access gateway bound to one realization."""

    def __init__(
        self,
        realization_manifest: dict,
        month_index: int,
        federate_name: str,
        trace: RNGAccessTrace,
        *,
        event: str = "step",
    ):
        self.realization_id = str(realization_manifest["realization_id"])
        self.month_index = int(month_index)
        self.federate_name = str(federate_name).upper()
        self.trace = trace
        self.event = str(event)
        stochastic_root = realization_manifest["stochastic_root"]
        self.master_seed = int(stochastic_root["master_seed"])
        self.sample_index = int(stochastic_root["sample_index"])
        self._draw_counters: dict[tuple[str, str, str | None, str, str], int] = {}
        if trace.realization_id != self.realization_id:
            raise ValueError("RNG trace realization identity mismatch")

    def next_draw_index(
        self,
        process_id: str,
        entity: str,
        counterparty: str | None,
        channel: str,
        event: str,
    ) -> int:
        key = (process_id, entity, counterparty, channel, event)
        index = self._draw_counters.get(key, 0)
        self._draw_counters[key] = index + 1
        return index

    def _resolve(self, channel: str):
        try:
            return resolve_process(self.federate_name, channel)
        except ProcessRegistryError as exc:
            raise UnregisteredRandomProcessError(str(exc)) from exc

    def for_entity(self, entity_id: str, channel: str = "default"):
        spec = self._resolve(channel)
        return _RandomAccessHandle(self, spec, str(entity_id), None, channel)

    def for_edge(self, a: str, b: str, channel: str = "default", *, directed: bool = False):
        spec = self._resolve(channel)
        a, b = str(a), str(b)
        if not directed and b < a:
            a, b = b, a
        return _RandomAccessHandle(self, spec, a, b, channel)

    def for_channel(self, channel: str):
        spec = self._resolve(channel)
        return _RandomAccessHandle(self, spec, "GLOBAL", None, channel)


def compare_rng_access_traces(
    rom_trace: dict,
    detailed_trace: dict,
    *,
    required_shared_processes: tuple[str, ...] = ("economy.output", "finance.stress"),
) -> dict:
    validate_rng_access_trace(rom_trace, fidelity="ROM")
    validate_rng_access_trace(detailed_trace, fidelity="DETAILED")
    if rom_trace.get("realization_id") != detailed_trace.get("realization_id"):
        return {"passed": False, "reason": "realization_id_mismatch", "shared_access_count": 0}
    required = set(required_shared_processes)
    rom = {
        access["address_sha256"]: access
        for access in rom_trace.get("accesses", [])
        if access.get("address", {}).get("process") in required
    }
    detailed = {
        access["address_sha256"]: access
        for access in detailed_trace.get("accesses", [])
        if access.get("address", {}).get("process") in required
    }
    missing_in_detailed = sorted(set(rom) - set(detailed))
    extra_in_detailed = sorted(set(detailed) - set(rom))
    primitive_mismatches = sorted(
        key
        for key in set(rom) & set(detailed)
        if rom[key].get("primitive") != detailed[key].get("primitive")
        or rom[key].get("primitive_value_sha256")
        != detailed[key].get("primitive_value_sha256")
    )
    observed_processes = {
        access["address"]["process"] for access in rom.values()
    }
    missing_processes = sorted(required - observed_processes)
    passed = (
        not missing_in_detailed
        and not extra_in_detailed
        and not primitive_mismatches
        and not missing_processes
    )
    payload = {
        "schema": RNG_COUPLING_REPORT_SCHEMA,
        "passed": passed,
        "realization_id": rom_trace.get("realization_id"),
        "required_shared_processes": sorted(required),
        "observed_shared_processes": sorted(observed_processes),
        "shared_access_count": len(set(rom) & set(detailed)),
        "missing_in_detailed": missing_in_detailed,
        "extra_in_detailed": extra_in_detailed,
        "primitive_mismatches": primitive_mismatches,
        "missing_required_processes": missing_processes,
    }
    payload["report_sha256"] = canonical_json_hash(payload)
    return payload


class ScopedRNG:
    def __init__(self, master_seed: int, scope: tuple[str, ...]):
        self.master_seed = int(master_seed)
        self.scope = tuple(str(part) for part in scope)
        self._generator = np.random.default_rng(self._seed("local"))

    def _seed(self, suffix: str) -> int:
        payload = "|".join(("HWS32", str(self.master_seed), *self.scope, str(suffix)))
        return _stable_u64(payload)

    def for_entity(self, entity_id: str, channel: str = "default") -> np.random.Generator:
        """Return an entity-local generator; no shared-loop consumption."""
        return np.random.default_rng(self._seed(f"entity:{entity_id}:channel:{channel}"))

    def for_edge(self, a: str, b: str, channel: str = "default", *, directed: bool = False):
        if not directed and b < a:
            a, b = b, a
        return self.for_entity(f"edge:{a}->{b}" if directed else f"edge:{a}<->{b}", channel)

    def for_channel(self, channel: str) -> np.random.Generator:
        return np.random.default_rng(self._seed(f"channel:{channel}"))

    # Direct methods are reserved for genuinely global draws.  They proxy a
    # local generator for compatibility with specialist federates.
    def __getattr__(self, name):
        return getattr(self._generator, name)


class RNGRegistry:
    """Stateless registry for random-access, reproducible substreams."""

    def __init__(self, master_seed: int, realization_id: str = "0"):
        self.master_seed = int(master_seed)
        self.realization_id = str(realization_id)

    def scope(self, *parts: object) -> ScopedRNG:
        return ScopedRNG(self.master_seed, (f"realization:{self.realization_id}", *(str(p) for p in parts)))

    def generator(self, name: str) -> np.random.Generator:
        return self.scope("legacy", name).for_channel("default")

    def fresh_generator(self, name: str) -> np.random.Generator:
        return self.generator(name)


class CounterRNG:
    """Vector counter generator used by ROM and Detailed lifting.

    It is intentionally random-access: ``sample_ids`` may be sliced or
    reordered without changing any realization's draw.
    """

    _MASK = np.uint64(0xFFFFFFFFFFFFFFFF)

    def __init__(self, master_seed: int):
        self.master_seed = int(master_seed)

    @staticmethod
    def _mix(values: np.ndarray) -> np.ndarray:
        with np.errstate(over="ignore"):
            z = values.astype(np.uint64, copy=True)
            z = (z + np.uint64(0x9E3779B97F4A7C15)) & CounterRNG._MASK
            z = ((z ^ (z >> np.uint64(30))) * np.uint64(0xBF58476D1CE4E5B9)) & CounterRNG._MASK
            z = ((z ^ (z >> np.uint64(27))) * np.uint64(0x94D049BB133111EB)) & CounterRNG._MASK
            return z ^ (z >> np.uint64(31))

    def _counter(self, sample_ids: Iterable[int] | np.ndarray, scope: str, lane: int) -> np.ndarray:
        ids = np.asarray(sample_ids, dtype=np.uint64)
        base = np.uint64(_stable_u64(f"HWS32|{self.master_seed}|{scope}|{lane}"))
        return self._mix(ids ^ base)

    def uniform(self, sample_ids: Iterable[int] | np.ndarray, scope: str, lane: int = 0) -> np.ndarray:
        bits = self._counter(sample_ids, scope, lane)
        return ((bits >> np.uint64(11)).astype(np.float64) + 0.5) * (1.0 / 2**53)

    def normal(self, sample_ids: Iterable[int] | np.ndarray, scope: str) -> np.ndarray:
        u1 = np.maximum(self.uniform(sample_ids, scope, 0), np.finfo(float).tiny)
        u2 = self.uniform(sample_ids, scope, 1)
        return np.sqrt(-2.0 * np.log(u1)) * np.cos(2.0 * np.pi * u2)

    def scalar_normal(self, sample_id: int, scope: str) -> float:
        return float(self.normal(np.asarray([sample_id], dtype=np.uint64), scope)[0])

    def scalar_uniform(self, sample_id: int, scope: str, lane: int = 0) -> float:
        return float(self.uniform(np.asarray([sample_id], dtype=np.uint64), scope, lane)[0])
