"""Complete SR-0 state codec over the V3 atomic checkpoint repository."""

from __future__ import annotations

import hashlib
import hmac
import json
import math
import os
import re
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Mapping

from .actor_model import CALIBRATED_ACTOR_PROFILE, actor_profile_kind
from .baseline import FrozenBaseline
from .calendar import build_tick_periods
from .evolution import EvolutionFrame
from .session import SessionStore
from .state import SimulationState, ZERO_SHA256


_PAYLOAD_SCHEMA = "ELBA-SR0-CHECKPOINT-PAYLOAD/1"
_CHECKPOINT_ID = re.compile(r"^cp-(\d{8})-(\d{4,})$")
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_REASONS = frozenset(
    {"INTERVAL", "COMPLETE", "OPERATOR_REQUEST", "KEYBOARD_INTERRUPT"}
)
_LEGACY_OPERATOR_FIELDS = frozenset(
    {
        "elapsed_seconds",
        "checkpoint_sequence",
        "last_checkpoint_id",
        "last_checkpoint_sha256",
        "last_checkpoint_reason",
        "result_path",
        "state_sha256",
        "reproducibility_sha256",
        "adapter_configuration_sha256",
        "event_log_bytes",
        "event_log_sha256",
        "event_log_records",
        "rng_trace_log_bytes",
        "rng_trace_log_sha256",
        "rng_trace_log_records",
        "journal_frontiers",
    }
)
_INTEGRATED_OPERATOR_FIELDS = frozenset(
    {
        *_LEGACY_OPERATOR_FIELDS,
        "runtime_profile",
        "initial_state_id",
        "initial_state_sha256",
        "initial_reproducibility_sha256",
        "evolution_log_bytes",
        "evolution_log_sha256",
        "evolution_log_records",
        "evolution_chain_head",
    }
)
_INTEGRATED_RUNTIME_PROFILE = "SR1_INTEGRATED"
_INTEGRATED_OPERATOR_MARKERS = frozenset(
    _INTEGRATED_OPERATOR_FIELDS - _LEGACY_OPERATOR_FIELDS
)
_MANIFEST_FIELDS = frozenset(
    {
        "checkpoint_id",
        "world_id",
        "branch_id",
        "lane",
        "baseline_ref",
        "parent_checkpoint_ref",
        "world_valid_time",
        "transaction_time",
        "state_root_hash",
        "entity_registry_hash",
        "process_queue_hash",
        "resolution_state_hash",
        "coverage_manifest_hash",
        "uncertainty_context_hash",
        "event_chain_head",
        "rng_trace_head",
        "scheduler_manifest_hash",
        "migration_lineage",
        "content_sha256",
    }
)
_TYPED_REF_FIELDS = frozenset(
    {
        "ref_type",
        "object_id",
        "revision_id",
        "sha256",
        "schema_sha256",
        "artifact_path_hint",
        "valid_time",
        "selector",
    }
)
_HISTORICAL_INSTANT_FIELDS = frozenset(
    {
        "calendar_id",
        "original_label",
        "normalized_ordinal",
        "subday_fraction",
        "precision",
        "boundary_convention",
        "uncertainty",
    }
)


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    value: dict[str, Any] = {}
    for key, item in pairs:
        if key in value:
            raise ValueError(f"duplicate JSON key: {key!r}")
        value[key] = item
    return value


def _reject_constant(value: str) -> None:
    raise ValueError(f"non-finite JSON number is not permitted: {value}")


def _strict_json_bytes(raw: bytes, label: str) -> Any:
    try:
        text = raw.decode("utf-8")
        return json.loads(
            text,
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=_reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ValueError(f"invalid JSON in {label}") from error


def _strict_object(raw: bytes, label: str) -> dict[str, Any]:
    value = _strict_json_bytes(raw, label)
    if not isinstance(value, dict):
        raise ValueError(f"expected JSON object in {label}")
    return value


def _require_exact_fields(
    value: Mapping[str, Any], expected: frozenset[str], label: str
) -> None:
    actual = frozenset(value)
    if actual != expected:
        missing = sorted(expected - actual)
        unknown = sorted(actual - expected)
        raise ValueError(
            f"{label} fields are incomplete or unknown "
            f"(missing={missing}, unknown={unknown})"
        )


def _raw_sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _read_journal(path: Path) -> bytes:
    try:
        return path.read_bytes()
    except FileNotFoundError:
        return b""


def _parse_jsonl(raw: bytes, label: str) -> tuple[dict[str, Any], ...]:
    if not raw:
        return ()
    if not raw.endswith(b"\n"):
        raise ValueError(f"{label} contains a partial final record")
    records: list[dict[str, Any]] = []
    for line_number, line in enumerate(raw.splitlines(), start=1):
        if not line:
            raise ValueError(f"{label} contains an empty record at line {line_number}")
        records.append(_strict_object(line, f"{label} line {line_number}"))
    return tuple(records)


@dataclass(frozen=True, slots=True)
class CheckpointRecord:
    checkpoint_id: str
    checkpoint_sha256: str
    payload_path: Path
    state: SimulationState
    operator_state: dict[str, object]


@dataclass(frozen=True, slots=True)
class _JournalPlan:
    path: Path
    label: str
    prefix: bytes
    suffix: bytes


class RuntimeCheckpointStore:
    """Serialize, verify, reconcile, and rehydrate all SR-0 restart state."""

    PAYLOAD_NAME = "runtime-state.json"

    def __init__(self, baseline: FrozenBaseline, session: SessionStore) -> None:
        self.baseline = baseline
        self.session = session
        self.repository = baseline.checkpoint.CheckpointRepository(session.run_root)

    def commit(
        self,
        state: SimulationState,
        operator_state: Mapping[str, object],
        *,
        reason: str,
    ) -> CheckpointRecord:
        if not self.session.execution_lease_held:
            raise RuntimeError("checkpoint commit requires the session execution lease")
        if reason not in _REASONS:
            raise ValueError(f"unsupported checkpoint reason: {reason!r}")
        self._verify_state_baseline(state)
        integrated = self._integrated_mode(operator_state, state)
        initial_reproducibility_sha256 = (
            self._integrated_initial_sha256(operator_state)
            if integrated
            else None
        )
        frontiers = self._inspect_journals(
            state,
            integrated=integrated,
            initial_reproducibility_sha256=initial_reproducibility_sha256,
        )
        prior_sequence = self._operator_sequence(operator_state)
        sequence = prior_sequence + 1
        checkpoint_id = f"cp-{state.tick:08d}-{sequence:04d}"
        parent_sha256 = self.repository.current_hash(state.run_id)
        declared_parent = operator_state.get("last_checkpoint_sha256")
        if parent_sha256 != declared_parent:
            raise ValueError("checkpoint CURRENT differs from the runtime session binding")
        parent_id = operator_state.get("last_checkpoint_id")
        if parent_sha256 is None:
            if (
                prior_sequence != 0
                or parent_id is not None
                or operator_state.get("last_checkpoint_reason") is not None
            ):
                raise ValueError("root checkpoint must begin from an empty lineage")
        else:
            actual_parent_id = self._checkpoint_id_for_hash(parent_sha256)
            if parent_id != actual_parent_id:
                raise ValueError("checkpoint parent ID differs from authoritative CURRENT")
            parent_match = _CHECKPOINT_ID.fullmatch(actual_parent_id)
            if (
                parent_match is None
                or int(parent_match.group(2)) != prior_sequence
                or operator_state.get("last_checkpoint_reason") not in _REASONS
            ):
                raise ValueError("checkpoint parent sequence/reason is inconsistent")

        encoded_operator = dict(operator_state)
        encoded_operator.update(self._flat_frontiers(frontiers))
        encoded_operator["journal_frontiers"] = frontiers
        encoded_operator["checkpoint_sequence"] = sequence
        self._verify_operator_state(
            encoded_operator,
            state,
            checkpoint_id=checkpoint_id,
            manifest_parent=None,
            precommit_parent=(parent_id, parent_sha256),
        )
        body = {
            "schema_version": _PAYLOAD_SCHEMA,
            "reason": reason,
            "simulation_state": state.to_dict(),
            "operator_state": encoded_operator,
        }
        payload = {
            "body": body,
            "content_sha256": self.baseline.canonical_sha256(body),
        }
        parent_ref = (
            self.baseline.identity.TypedRef(
                "object", parent_sha256, str(parent_id), f"{parent_id}:1"
            )
            if parent_sha256 is not None
            else None
        )
        manifest = self.baseline.checkpoint.CheckpointManifest(
            checkpoint_id=checkpoint_id,
            world_id=f"urn:elba:world:{state.scenario_name}",
            branch_id=state.run_id,
            lane="DIAGNOSTIC",
            baseline_ref=self._baseline_ref(),
            parent_checkpoint_ref=parent_ref,
            world_valid_time=self.baseline.identity.HistoricalInstant.parse(
                state.current_date
            ),
            transaction_time=datetime.now(UTC).isoformat().replace("+00:00", "Z"),
            state_root_hash=self.baseline.canonical_sha256(state.to_dict()),
            entity_registry_hash=self.baseline.canonical_sha256(
                self._entity_registry_document(state)
            ),
            process_queue_hash=self.baseline.canonical_sha256(
                self._process_queue_document()
            ),
            resolution_state_hash=self.baseline.canonical_sha256(
                self._resolution_document(state, payload["content_sha256"])
            ),
            coverage_manifest_hash=self.baseline.canonical_sha256(
                self._coverage_document(state)
            ),
            uncertainty_context_hash=self.baseline.canonical_sha256(
                self._uncertainty_document(state)
            ),
            event_chain_head=state.event_chain_head,
            rng_trace_head=str(state.random_state["trace_head"]),
            scheduler_manifest_hash=state.scheduler_manifest_sha256,
        )
        sealed = self.repository.commit(
            manifest,
            expected_parent_hash=parent_sha256,
            payloads={self.PAYLOAD_NAME: self.baseline.canonical_bytes(payload)},
        )
        payload_path = self._payload_path(state.run_id, checkpoint_id)
        updated_operator = dict(encoded_operator)
        updated_operator.update(
            {
                "last_checkpoint_id": checkpoint_id,
                "last_checkpoint_sha256": sealed.content_sha256,
                "last_checkpoint_reason": reason,
            }
        )
        return CheckpointRecord(
            checkpoint_id,
            sealed.content_sha256,
            payload_path,
            state,
            updated_operator,
        )

    def load_current(self, *, recover: bool = False) -> CheckpointRecord:
        """Load only the checkpoint selected by the repository's CURRENT CAS."""

        current_sha256 = self._strict_current_hash()
        checkpoint_id = self._checkpoint_id_for_hash(current_sha256)
        manifest = self.repository.load_manifest(self.session.run_id, checkpoint_id)
        if manifest.get("content_sha256") != current_sha256:
            raise ValueError("checkpoint manifest differs from CURRENT")
        payload_path = self._payload_path(self.session.run_id, checkpoint_id)
        raw_payload = payload_path.read_bytes()
        payload = _strict_object(raw_payload, str(payload_path))
        _require_exact_fields(
            payload, frozenset({"body", "content_sha256"}), "checkpoint payload"
        )
        body = payload["body"]
        if not isinstance(body, dict):
            raise ValueError("checkpoint payload body must be an object")
        _require_exact_fields(
            body,
            frozenset(
                {"schema_version", "reason", "simulation_state", "operator_state"}
            ),
            "checkpoint body",
        )
        if body["schema_version"] != _PAYLOAD_SCHEMA:
            raise ValueError("unsupported runtime checkpoint payload schema")
        if body["reason"] not in _REASONS:
            raise ValueError("invalid checkpoint reason")
        recorded_payload_sha256 = payload["content_sha256"]
        if (
            not isinstance(recorded_payload_sha256, str)
            or _SHA256.fullmatch(recorded_payload_sha256) is None
            or recorded_payload_sha256 != self.baseline.canonical_sha256(body)
        ):
            raise ValueError("runtime checkpoint payload hash mismatch")
        simulation_document = body["simulation_state"]
        operator_document = body["operator_state"]
        if not isinstance(simulation_document, dict) or not isinstance(
            operator_document, dict
        ):
            raise ValueError("checkpoint state documents must be objects")
        state = SimulationState.from_dict(simulation_document)
        self._verify_state_baseline(state)
        self._verify_manifest_bindings(
            manifest, state, checkpoint_id, recorded_payload_sha256
        )
        self._verify_operator_state(
            operator_document,
            state,
            checkpoint_id=checkpoint_id,
            manifest_parent=manifest.get("parent_checkpoint_ref"),
            precommit_parent=None,
        )
        if raw_payload != self.baseline.canonical_bytes(payload):
            raise ValueError("runtime checkpoint payload is not canonically encoded")
        plans = self._journal_reconciliation_plans(operator_document, state)
        if recover:
            if not self.session.execution_lease_held:
                raise RuntimeError(
                    "journal recovery requires the session execution lease"
                )
            self._verify_recovery_snapshot(plans, current_sha256)
            for plan in plans:
                self._apply_reconciliation(plan, current_sha256)
        if self.repository.current_hash(self.session.run_id) != current_sha256:
            raise RuntimeError("checkpoint CURRENT changed during recovery")

        operator_state = dict(operator_document)
        operator_state.update(
            {
                "last_checkpoint_id": checkpoint_id,
                "last_checkpoint_sha256": current_sha256,
                "last_checkpoint_reason": body["reason"],
            }
        )
        return CheckpointRecord(
            checkpoint_id,
            current_sha256,
            payload_path,
            state,
            operator_state,
        )

    def load(
        self, checkpoint_id: str, expected_manifest_sha256: str
    ) -> CheckpointRecord:
        """Compatibility shim that still refuses anything except CURRENT."""

        record = self.load_current()
        if (
            record.checkpoint_id != checkpoint_id
            or record.checkpoint_sha256 != expected_manifest_sha256
        ):
            raise ValueError("requested checkpoint is not authoritative CURRENT")
        return record

    def _strict_current_hash(self) -> str:
        branch_root = self._branch_root()
        current_path = branch_root / "CURRENT"
        try:
            raw = current_path.read_bytes()
        except FileNotFoundError as error:
            raise ValueError("run has no authoritative checkpoint CURRENT") from error
        try:
            value = raw.decode("ascii")
        except UnicodeDecodeError as error:
            raise ValueError("checkpoint CURRENT is not ASCII") from error
        if _SHA256.fullmatch(value) is None:
            raise ValueError("checkpoint CURRENT must contain exactly one SHA-256")
        repository_value = self.repository.current_hash(self.session.run_id)
        if repository_value != value:
            raise ValueError("checkpoint CURRENT changed during recovery")
        return value

    def _checkpoint_id_for_hash(self, current_sha256: str) -> str:
        branch_root = self._branch_root()
        matches: list[str] = []
        for candidate in sorted(branch_root.iterdir(), key=lambda path: path.name):
            if not candidate.is_dir() or _CHECKPOINT_ID.fullmatch(candidate.name) is None:
                continue
            resolved_candidate = candidate.resolve()
            if branch_root not in resolved_candidate.parents:
                raise ValueError("checkpoint directory escapes its branch")
            self.session._assert_storage_path(resolved_candidate)
            manifest_path = (resolved_candidate / "manifest.json").resolve()
            if resolved_candidate not in manifest_path.parents:
                raise ValueError("checkpoint manifest escapes its directory")
            if not manifest_path.is_file():
                continue
            try:
                manifest = _strict_object(manifest_path.read_bytes(), str(manifest_path))
                _require_exact_fields(
                    manifest, _MANIFEST_FIELDS, "checkpoint manifest"
                )
                recorded = manifest["content_sha256"]
                body = {
                    key: value
                    for key, value in manifest.items()
                    if key != "content_sha256"
                }
                if (
                    not isinstance(recorded, str)
                    or _SHA256.fullmatch(recorded) is None
                    or self.baseline.canonical_sha256(body) != recorded
                    or manifest["checkpoint_id"] != candidate.name
                    or manifest["branch_id"] != self.session.run_id
                ):
                    continue
            except (KeyError, TypeError, ValueError):
                continue
            if manifest.get("content_sha256") == current_sha256:
                matches.append(candidate.name)
        if len(matches) != 1:
            raise ValueError(
                "checkpoint CURRENT must identify exactly one published checkpoint"
            )
        return matches[0]

    def _inspect_journals(
        self,
        state: SimulationState,
        *,
        integrated: bool,
        initial_reproducibility_sha256: str | None,
    ) -> dict[str, object]:
        self.session._assert_storage_path(self.session.events_path)
        self.session._assert_storage_path(self.session.rng_trace_path)
        self.session._assert_storage_path(self.session.evolution_path)
        event_raw = _read_journal(self.session.events_path)
        rng_raw = _read_journal(self.session.rng_trace_path)
        evolution_raw = _read_journal(self.session.evolution_path)
        event_records = _parse_jsonl(event_raw, "event journal")
        rng_records = _parse_jsonl(rng_raw, "RNG trace journal")
        event_head = self._event_head(event_records, state)
        rng_head = self._rng_head(rng_records, state)
        if len(event_records) != state.event_count or event_head != state.event_chain_head:
            raise ValueError("event journal differs from the simulation-state frontier")
        if len(rng_records) != state.tick or rng_head != state.random_state["trace_head"]:
            raise ValueError("RNG trace journal differs from the simulation-state frontier")
        frontiers: dict[str, object] = {
            "events": {
                "path": "events.jsonl",
                "bytes": len(event_raw),
                "sha256": _raw_sha256(event_raw),
                "records": len(event_records),
                "chain_head": event_head,
            },
            "rng_trace": {
                "path": "rng-trace.jsonl",
                "bytes": len(rng_raw),
                "sha256": _raw_sha256(rng_raw),
                "records": len(rng_records),
                "chain_head": rng_head,
            },
        }
        if not integrated:
            if evolution_raw:
                raise ValueError(
                    "legacy SR-0 runs cannot contain an evolution journal"
                )
            return frontiers

        evolution_records = _parse_jsonl(evolution_raw, "evolution journal")
        if initial_reproducibility_sha256 is None:
            raise ValueError(
                "integrated checkpoint requires an initial reproducibility hash"
            )
        evolution_head = self._evolution_head(
            evolution_records,
            state,
            event_records,
            initial_reproducibility_sha256=initial_reproducibility_sha256,
        )
        if len(evolution_records) != state.tick:
            raise ValueError(
                "evolution journal differs from the simulation-state frontier"
            )
        frontiers["evolution"] = {
            "path": "evolution.jsonl",
            "bytes": len(evolution_raw),
            "sha256": _raw_sha256(evolution_raw),
            "records": len(evolution_records),
            "chain_head": evolution_head,
        }
        return frontiers

    def _event_head(
        self,
        records: tuple[dict[str, Any], ...],
        state: SimulationState | None = None,
    ) -> str:
        head = ZERO_SHA256
        seen: set[str] = set()
        periods = (
            build_tick_periods(state.start_date, state.end_date, state.resolution)
            if state is not None
            else ()
        )
        required = frozenset(
            {"event_id", "event_type", "historical_date", "participant_ids", "tick_index"}
        )
        for record in records:
            _require_exact_fields(record, required, "event record")
            if not isinstance(record["event_id"], str) or not record["event_id"]:
                raise ValueError("event record has an invalid event_id")
            if record["event_id"] in seen:
                raise ValueError("event journal contains a duplicate event_id")
            seen.add(record["event_id"])
            if not isinstance(record["event_type"], str) or not record["event_type"]:
                raise ValueError("event record has an invalid event_type")
            if not isinstance(record["historical_date"], str):
                raise ValueError("event record has an invalid historical_date")
            self.baseline.identity.HistoricalInstant.parse(record["historical_date"])
            if type(record["tick_index"]) is not int or record["tick_index"] < 0:
                raise ValueError("event record has an invalid tick_index")
            if state is not None:
                tick_index = record["tick_index"]
                if tick_index >= len(periods):
                    raise ValueError("event record tick lies outside the simulation plan")
                if record["historical_date"] != periods[tick_index].end_date.isoformat():
                    raise ValueError("event record date differs from its tick boundary")
            participants = record["participant_ids"]
            if not isinstance(participants, list) or any(
                not isinstance(item, str) or not item for item in participants
            ):
                raise ValueError("event record has invalid participant_ids")
            head = self.baseline.canonical_sha256({"previous": head, "event": record})
        return head

    def _rng_head(
        self,
        records: tuple[dict[str, Any], ...],
        state: SimulationState,
        *,
        allow_uncommitted_suffix: bool = False,
    ) -> str:
        head = ZERO_SHA256
        required = frozenset({"previous_sha256", "entry", "trace_sha256"})
        periods = build_tick_periods(
            state.start_date, state.end_date, state.resolution
        )
        if not allow_uncommitted_suffix and len(records) != state.tick:
            raise ValueError("RNG trace record count differs from the simulation tick")
        if allow_uncommitted_suffix and not state.tick <= len(records) <= len(periods):
            raise ValueError("RNG trace suffix lies outside the simulation tick plan")
        random_root = str(state.random_state["random_root"])
        policy_ref = self.baseline.identity.TypedRef(
            "object",
            self.baseline.canonical_sha256({"policy": "HMAC-SHA256/U53/v1"}),
            "urn:elba:random-address-policy:HMAC-SHA256-U53-v1",
            "urn:elba:random-address-policy:HMAC-SHA256-U53-v1:1",
        ).to_dict()
        entry_fields = frozenset(
            {
                "address",
                "address_sha256",
                "algorithm_id",
                "profile_id",
                "policy_ref",
                "digest_hex",
                "value",
            }
        )
        for draw_index, record in enumerate(records):
            _require_exact_fields(record, required, "RNG trace record")
            if record["previous_sha256"] != head:
                raise ValueError("RNG trace journal has a broken previous-hash link")
            if not isinstance(record["entry"], dict):
                raise ValueError("RNG trace entry must be an object")
            entry = record["entry"]
            _require_exact_fields(entry, entry_fields, "semantic RNG trace entry")
            instant = self.baseline.identity.HistoricalInstant.parse(
                periods[draw_index].end_date.isoformat()
            ).to_dict()
            if instant["uncertainty"] is None:
                instant["uncertainty"] = {}
            expected_address = [
                f"round2:{self.baseline.revision}",
                f"sr0:{state.scenario_name}:{state.resolution}",
                f"seed:{random_root}",
                "sr0.exogenous-forcing",
                "urn:elba:world:sr0",
                "sr0-forcing",
                "external-pressure",
                instant,
                "SR0_TICK_FORCING",
                draw_index,
            ]
            if entry["address"] != expected_address:
                raise ValueError("semantic RNG trace address differs from the tick plan")
            address_sha256 = self.baseline.canonical_sha256(expected_address)
            if entry["address_sha256"] != address_sha256:
                raise ValueError("semantic RNG trace address hash mismatch")
            if (
                entry["algorithm_id"] != "HMAC-SHA256"
                or entry["profile_id"] != "UNIFORM-U53/v1"
                or entry["policy_ref"] != policy_ref
            ):
                raise ValueError("semantic RNG trace policy binding mismatch")
            digest = hmac.new(
                bytes.fromhex(random_root),
                self.baseline.canonical_bytes(expected_address),
                hashlib.sha256,
            ).digest()
            expected_value = (int.from_bytes(digest[:8], "big") >> 11) / (1 << 53)
            if entry["digest_hex"] != digest.hex() or entry["value"] != expected_value:
                raise ValueError("semantic RNG trace replay mismatch")
            expected = self.baseline.canonical_sha256(
                {"previous": head, "entry": entry}
            )
            if record["trace_sha256"] != expected:
                raise ValueError("RNG trace journal has an invalid record hash")
            head = expected
        return head

    def _evolution_head(
        self,
        records: tuple[dict[str, Any], ...],
        state: SimulationState,
        event_records: tuple[dict[str, Any], ...],
        *,
        initial_reproducibility_sha256: str,
        allow_uncommitted_suffix: bool = False,
    ) -> str:
        """Verify the SR-3 frame chain and its observable event projection."""

        if _SHA256.fullmatch(initial_reproducibility_sha256) is None:
            raise ValueError("initial reproducibility identity must be a SHA-256")
        periods = build_tick_periods(
            state.start_date, state.end_date, state.resolution
        )
        if not allow_uncommitted_suffix and len(records) != state.tick:
            raise ValueError(
                "evolution frame count differs from the simulation tick"
            )
        if allow_uncommitted_suffix and not state.tick <= len(records) <= len(periods):
            raise ValueError("evolution suffix lies outside the simulation tick plan")

        projected_by_tick: dict[int, list[dict[str, Any]]] = {}
        for event in event_records:
            tick_index = event.get("tick_index")
            if type(tick_index) is not int:
                raise ValueError("event record has an invalid tick_index")
            projected_by_tick.setdefault(tick_index, []).append(event)

        head = ZERO_SHA256
        prior_resulting_state: str | None = None
        wrapper_fields = frozenset(
            {"previous_sha256", "frame", "chain_sha256"}
        )
        for frame_index, wrapper in enumerate(records):
            _require_exact_fields(
                wrapper, wrapper_fields, "evolution journal record"
            )
            if wrapper["previous_sha256"] != head:
                raise ValueError(
                    "evolution journal has a broken previous-hash link"
                )
            frame_document = wrapper["frame"]
            if not isinstance(frame_document, dict):
                raise ValueError("evolution journal frame must be an object")
            frame = EvolutionFrame.from_dict(frame_document)
            if frame.tick_index != frame_index:
                raise ValueError("evolution frame tick sequence is not contiguous")
            if frame_index >= len(periods):
                raise ValueError("evolution frame lies outside the simulation plan")
            expected_date = periods[frame_index].end_date.isoformat()
            if frame.historical_date != expected_date:
                raise ValueError(
                    "evolution frame date differs from its tick boundary"
                )
            if (
                frame_index == 0
                and frame.parent_state_sha256
                != initial_reproducibility_sha256
            ):
                raise ValueError(
                    "evolution frame root differs from the initial runtime state"
                )
            if (
                prior_resulting_state is not None
                and frame.parent_state_sha256 != prior_resulting_state
            ):
                raise ValueError("evolution frame state-hash chain is broken")

            projected = projected_by_tick.get(frame_index, [])
            projected_ids = {str(item["event_id"]) for item in projected}
            causal_by_id = {item.event_id: item for item in frame.events}
            if set(causal_by_id) != projected_ids:
                raise ValueError(
                    "evolution frame event IDs differ from the event journal"
                )
            for projected_event in projected:
                causal_event = causal_by_id[str(projected_event["event_id"])]
                if (
                    causal_event.event_type != projected_event["event_type"]
                    or causal_event.historical_date
                    != projected_event["historical_date"]
                    or set(causal_event.participant_ids)
                    != set(projected_event["participant_ids"])
                ):
                    raise ValueError(
                        "evolution causal event differs from its event projection"
                    )

            expected_chain_sha256 = self.baseline.canonical_sha256(
                {"previous_sha256": head, "frame": frame_document}
            )
            chain_sha256 = wrapper["chain_sha256"]
            if (
                not isinstance(chain_sha256, str)
                or _SHA256.fullmatch(chain_sha256) is None
                or chain_sha256 != expected_chain_sha256
            ):
                raise ValueError("evolution journal record hash mismatch")
            prior_resulting_state = frame.resulting_state_sha256
            head = expected_chain_sha256

        if not allow_uncommitted_suffix and records:
            expected_state_sha256 = self.baseline.canonical_sha256(
                state.reproducibility_dict()
            )
            if prior_resulting_state != expected_state_sha256:
                raise ValueError(
                    "evolution frontier does not bind the simulation state"
                )
        return head

    @staticmethod
    def _flat_frontiers(frontiers: Mapping[str, object]) -> dict[str, object]:
        events = frontiers["events"]
        rng = frontiers["rng_trace"]
        if not isinstance(events, Mapping) or not isinstance(rng, Mapping):
            raise ValueError("journal frontier documents must be objects")
        flat: dict[str, object] = {
            "event_log_bytes": events["bytes"],
            "event_log_sha256": events["sha256"],
            "event_log_records": events["records"],
            "rng_trace_log_bytes": rng["bytes"],
            "rng_trace_log_sha256": rng["sha256"],
            "rng_trace_log_records": rng["records"],
        }
        if "evolution" in frontiers:
            evolution = frontiers["evolution"]
            if not isinstance(evolution, Mapping):
                raise ValueError("evolution frontier document must be an object")
            flat.update(
                {
                    "evolution_log_bytes": evolution["bytes"],
                    "evolution_log_sha256": evolution["sha256"],
                    "evolution_log_records": evolution["records"],
                    "evolution_chain_head": evolution["chain_head"],
                }
            )
        return flat

    def _journal_reconciliation_plans(
        self, operator_state: Mapping[str, object], state: SimulationState
    ) -> tuple[_JournalPlan, ...]:
        frontiers = operator_state["journal_frontiers"]
        if not isinstance(frontiers, Mapping):
            raise ValueError("journal_frontiers must be an object")
        event = frontiers["events"]
        rng = frontiers["rng_trace"]
        if not isinstance(event, Mapping) or not isinstance(rng, Mapping):
            raise ValueError("journal frontier entries must be objects")
        event_plan = self._plan_journal(
            self.session.events_path, "events", event, state, kind="events"
        )
        rng_plan = self._plan_journal(
            self.session.rng_trace_path, "rng-trace", rng, state, kind="rng"
        )
        integrated = self._integrated_mode(operator_state, state)
        if not integrated:
            if _read_journal(self.session.evolution_path):
                raise ValueError(
                    "legacy SR-0 runs cannot contain an evolution journal"
                )
            return event_plan, rng_plan
        initial_reproducibility_sha256 = self._integrated_initial_sha256(
            operator_state
        )
        evolution = frontiers.get("evolution")
        if not isinstance(evolution, Mapping):
            raise ValueError("evolution journal frontier must be an object")
        event_records = _parse_jsonl(
            event_plan.prefix + event_plan.suffix,
            "event journal used by evolution recovery",
        )
        evolution_plan = self._plan_journal(
            self.session.evolution_path,
            "evolution",
            evolution,
            state,
            kind="evolution",
            event_records=event_records,
            initial_reproducibility_sha256=initial_reproducibility_sha256,
        )
        # Evolution suffix validation depends on the matching event suffix.
        # Truncate that dependent journal first so an interrupted recovery can
        # be retried after events are later reduced to their committed prefix.
        return evolution_plan, rng_plan, event_plan

    def _plan_journal(
        self,
        path: Path,
        label: str,
        expected: Mapping[str, object],
        state: SimulationState,
        *,
        kind: str,
        event_records: tuple[dict[str, Any], ...] = (),
        initial_reproducibility_sha256: str | None = None,
    ) -> _JournalPlan:
        _require_exact_fields(
            expected,
            frozenset({"path", "bytes", "sha256", "records", "chain_head"}),
            f"{label} frontier",
        )
        expected_paths = {
            "events": "events.jsonl",
            "rng": "rng-trace.jsonl",
            "evolution": "evolution.jsonl",
        }
        try:
            expected_path = expected_paths[kind]
        except KeyError as error:
            raise ValueError(f"unsupported journal kind: {kind!r}") from error
        if expected["path"] != expected_path:
            raise ValueError(f"{label} frontier has an invalid path")
        byte_count = expected["bytes"]
        record_count = expected["records"]
        if type(byte_count) is not int or byte_count < 0:
            raise ValueError(f"{label} frontier byte count is invalid")
        if type(record_count) is not int or record_count < 0:
            raise ValueError(f"{label} frontier record count is invalid")
        if not isinstance(expected["sha256"], str) or _SHA256.fullmatch(
            expected["sha256"]
        ) is None:
            raise ValueError(f"{label} frontier digest is invalid")
        if not isinstance(expected["chain_head"], str) or _SHA256.fullmatch(
            expected["chain_head"]
        ) is None:
            raise ValueError(f"{label} frontier chain head is invalid")
        self.session._assert_storage_path(path)
        raw = _read_journal(path)
        if len(raw) < byte_count:
            raise ValueError(f"{label} journal is truncated before the committed frontier")
        prefix = raw[:byte_count]
        suffix = raw[byte_count:]
        if _raw_sha256(prefix) != expected["sha256"]:
            raise ValueError(f"{label} journal committed prefix hash mismatch")
        records = _parse_jsonl(prefix, f"committed {label} journal")
        if kind == "rng":
            head = self._rng_head(records, state)
            state_count = state.tick
            state_head = state.random_state["trace_head"]
        elif kind == "evolution":
            if initial_reproducibility_sha256 is None:
                raise ValueError(
                    "evolution frontier requires an initial reproducibility hash"
                )
            head = self._evolution_head(
                records,
                state,
                event_records,
                initial_reproducibility_sha256=initial_reproducibility_sha256,
            )
            state_count = state.tick
            state_head = expected["chain_head"]
        else:
            head = self._event_head(records, state)
            state_count = state.event_count
            state_head = state.event_chain_head
        if (
            len(records) != record_count
            or len(records) != state_count
            or head != expected["chain_head"]
            or head != state_head
        ):
            raise ValueError(f"{label} journal frontier does not bind simulation state")
        if suffix:
            suffix_records = _parse_jsonl(
                suffix, f"uncommitted {label} journal suffix"
            )
            combined = records + suffix_records
            if kind == "rng":
                self._rng_head(
                    combined, state, allow_uncommitted_suffix=True
                )
            elif kind == "evolution":
                self._evolution_head(
                    combined,
                    state,
                    event_records,
                    initial_reproducibility_sha256=initial_reproducibility_sha256,
                    allow_uncommitted_suffix=True,
                )
            else:
                self._event_head(combined, state)
                if any(record["tick_index"] < state.tick for record in suffix_records):
                    raise ValueError("event suffix rewinds before the committed tick frontier")
        return _JournalPlan(path, label, prefix, suffix)

    def _verify_recovery_snapshot(
        self, plans: tuple[_JournalPlan, ...], current_sha256: str
    ) -> None:
        if self._strict_current_hash() != current_sha256:
            raise RuntimeError("checkpoint CURRENT changed before journal recovery")
        for plan in plans:
            if _read_journal(plan.path) != plan.prefix + plan.suffix:
                raise RuntimeError(f"{plan.label} journal changed during recovery planning")

    @staticmethod
    def _fsync_directory(path: Path) -> None:
        if hasattr(os, "O_DIRECTORY"):
            descriptor = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(descriptor)
            finally:
                os.close(descriptor)

    def _apply_reconciliation(
        self, plan: _JournalPlan, current_sha256: str
    ) -> None:
        if not plan.suffix:
            return
        if not self.session.execution_lease_held:
            raise RuntimeError("journal recovery lost the session execution lease")
        if self._strict_current_hash() != current_sha256:
            raise RuntimeError("checkpoint CURRENT changed during journal recovery")
        if _read_journal(plan.path) != plan.prefix + plan.suffix:
            raise RuntimeError(f"{plan.label} journal changed during recovery")
        recovery_root = self.session.run_root / "recovery"
        self.session._assert_storage_path(recovery_root)
        recovery_root.mkdir(exist_ok=True)
        self._fsync_directory(self.session.run_root)
        archive = recovery_root / f"orphaned-{plan.label}-{uuid.uuid4().hex}.jsonl"
        self.session._assert_storage_path(archive)
        with archive.open("xb") as stream:
            stream.write(plan.suffix)
            stream.flush()
            os.fsync(stream.fileno())
        self._fsync_directory(recovery_root)
        if (
            self._strict_current_hash() != current_sha256
            or _read_journal(plan.path) != plan.prefix + plan.suffix
        ):
            raise RuntimeError(f"{plan.label} journal changed before truncation")
        with plan.path.open("r+b") as stream:
            stream.truncate(len(plan.prefix))
            stream.flush()
            os.fsync(stream.fileno())
        if _read_journal(plan.path) != plan.prefix:
            raise RuntimeError(f"{plan.label} journal recovery did not reach its frontier")
        self._fsync_directory(plan.path.parent)

    def _verify_operator_state(
        self,
        operator: Mapping[str, object],
        state: SimulationState,
        *,
        checkpoint_id: str,
        manifest_parent: object,
        precommit_parent: tuple[object, object] | None,
    ) -> None:
        integrated = self._integrated_mode(operator, state)
        expected_operator_fields = (
            _INTEGRATED_OPERATOR_FIELDS
            if integrated
            else _LEGACY_OPERATOR_FIELDS
        )
        _require_exact_fields(
            operator, expected_operator_fields, "checkpoint operator state"
        )
        if integrated:
            self._verify_integrated_identity(operator, state)
        elapsed = operator["elapsed_seconds"]
        if (
            isinstance(elapsed, bool)
            or not isinstance(elapsed, (int, float))
            or not math.isfinite(float(elapsed))
            or elapsed < 0
        ):
            raise ValueError("checkpoint elapsed time is invalid")
        match = _CHECKPOINT_ID.fullmatch(checkpoint_id)
        if match is None:
            raise ValueError("invalid checkpoint ID")
        if int(match.group(1)) != state.tick:
            raise ValueError("checkpoint ID tick differs from state")
        sequence = operator["checkpoint_sequence"]
        if type(sequence) is not int or sequence < 1 or int(match.group(2)) != sequence:
            raise ValueError("checkpoint sequence differs from checkpoint ID")
        expected_hashes = {
            "state_sha256": self.baseline.canonical_sha256(state.to_dict()),
            "reproducibility_sha256": self.baseline.canonical_sha256(
                state.reproducibility_dict()
            ),
        }
        for field_name, expected in expected_hashes.items():
            if operator[field_name] != expected:
                raise ValueError(f"checkpoint {field_name} differs from simulation state")
        adapter_hash = operator["adapter_configuration_sha256"]
        if not isinstance(adapter_hash, str) or _SHA256.fullmatch(adapter_hash) is None:
            raise ValueError("checkpoint adapter configuration identity is invalid")
        if operator["result_path"] is not None:
            raise ValueError("checkpoint cannot claim an unpublished result path")
        reason = operator["last_checkpoint_reason"]
        if reason is not None and reason not in _REASONS:
            raise ValueError("checkpoint parent reason is invalid")
        frontiers = operator["journal_frontiers"]
        expected_frontier_fields = (
            {"events", "rng_trace", "evolution"}
            if integrated
            else {"events", "rng_trace"}
        )
        if (
            not isinstance(frontiers, Mapping)
            or set(frontiers) != expected_frontier_fields
        ):
            raise ValueError("checkpoint journal_frontiers fields are invalid")
        expected_flat = self._flat_frontiers(frontiers)
        observed_flat = {
            field: operator[field] for field in expected_flat
        }
        integer_fields = [
            "event_log_bytes",
            "event_log_records",
            "rng_trace_log_bytes",
            "rng_trace_log_records",
        ]
        digest_fields = ["event_log_sha256", "rng_trace_log_sha256"]
        if integrated:
            integer_fields.extend(
                ["evolution_log_bytes", "evolution_log_records"]
            )
            digest_fields.extend(
                ["evolution_log_sha256", "evolution_chain_head"]
            )
        for field in integer_fields:
            if type(observed_flat[field]) is not int or observed_flat[field] < 0:
                raise ValueError(f"checkpoint {field} must be a non-negative integer")
        for field in digest_fields:
            if not isinstance(observed_flat[field], str) or _SHA256.fullmatch(
                observed_flat[field]
            ) is None:
                raise ValueError(f"checkpoint {field} must be a SHA-256")
        if any(
            type(observed_flat[field]) is not type(expected_flat[field])
            or observed_flat[field] != expected_flat[field]
            for field in expected_flat
        ):
            raise ValueError("flat journal frontiers differ from their bound document")

        stored_parent_id = operator["last_checkpoint_id"]
        stored_parent_sha256 = operator["last_checkpoint_sha256"]
        if precommit_parent is not None:
            if (stored_parent_id, stored_parent_sha256) != precommit_parent:
                raise ValueError("checkpoint operator parent differs from CURRENT")
            if precommit_parent == (None, None):
                if sequence != 1 or reason is not None:
                    raise ValueError("root checkpoint lineage must start at sequence one")
            elif sequence <= 1 or reason not in _REASONS:
                raise ValueError("non-root checkpoint lineage is incomplete")
            return
        if manifest_parent is None:
            if (
                sequence != 1
                or stored_parent_id is not None
                or stored_parent_sha256 is not None
                or reason is not None
            ):
                raise ValueError("root checkpoint operator state claims a parent")
        else:
            if (
                sequence <= 1
                or not isinstance(stored_parent_id, str)
                or not isinstance(stored_parent_sha256, str)
                or _SHA256.fullmatch(stored_parent_sha256) is None
                or reason not in _REASONS
            ):
                raise ValueError("non-root checkpoint operator lineage is incomplete")
            parent_match = _CHECKPOINT_ID.fullmatch(stored_parent_id)
            if parent_match is None or int(parent_match.group(2)) != sequence - 1:
                raise ValueError("checkpoint parent sequence is not contiguous")
            expected_parent = self.baseline.identity.TypedRef(
                "object",
                stored_parent_sha256,
                stored_parent_id,
                f"{stored_parent_id}:1",
            ).to_dict()
            if not isinstance(manifest_parent, Mapping):
                raise ValueError("checkpoint manifest parent reference is invalid")
            if dict(manifest_parent) != expected_parent:
                raise ValueError("checkpoint operator parent differs from manifest")

    def _verify_manifest_bindings(
        self,
        manifest: Mapping[str, Any],
        state: SimulationState,
        checkpoint_id: str,
        payload_sha256: str,
    ) -> None:
        _require_exact_fields(manifest, _MANIFEST_FIELDS, "checkpoint manifest")
        baseline_ref = manifest["baseline_ref"]
        if not isinstance(baseline_ref, Mapping):
            raise ValueError("checkpoint baseline reference must be an object")
        _require_exact_fields(
            baseline_ref, _TYPED_REF_FIELDS, "checkpoint baseline reference"
        )
        parent_ref = manifest["parent_checkpoint_ref"]
        if parent_ref is not None:
            if not isinstance(parent_ref, Mapping):
                raise ValueError("checkpoint parent reference must be null or an object")
            _require_exact_fields(
                parent_ref, _TYPED_REF_FIELDS, "checkpoint parent reference"
            )
        valid_time = manifest["world_valid_time"]
        if not isinstance(valid_time, Mapping):
            raise ValueError("checkpoint valid time must be an object")
        _require_exact_fields(
            valid_time, _HISTORICAL_INSTANT_FIELDS, "checkpoint valid time"
        )
        transaction_time = manifest["transaction_time"]
        if not isinstance(transaction_time, str):
            raise ValueError("checkpoint transaction time must be a string")
        self.baseline.identity.system_instant(transaction_time)
        if not isinstance(manifest["migration_lineage"], list):
            raise ValueError("checkpoint migration lineage must be an array")
        expected = {
            "checkpoint_id": checkpoint_id,
            "world_id": f"urn:elba:world:{state.scenario_name}",
            "branch_id": state.run_id,
            "lane": "DIAGNOSTIC",
            "baseline_ref": self._baseline_ref().to_dict(),
            "state_root_hash": self.baseline.canonical_sha256(state.to_dict()),
            "entity_registry_hash": self.baseline.canonical_sha256(
                self._entity_registry_document(state)
            ),
            "process_queue_hash": self.baseline.canonical_sha256(
                self._process_queue_document()
            ),
            "resolution_state_hash": self.baseline.canonical_sha256(
                self._resolution_document(state, payload_sha256)
            ),
            "coverage_manifest_hash": self.baseline.canonical_sha256(
                self._coverage_document(state)
            ),
            "uncertainty_context_hash": self.baseline.canonical_sha256(
                self._uncertainty_document(state)
            ),
            "event_chain_head": state.event_chain_head,
            "rng_trace_head": state.random_state["trace_head"],
            "scheduler_manifest_hash": state.scheduler_manifest_sha256,
            "migration_lineage": [],
        }
        mismatches = [
            name for name, expected_value in expected.items()
            if manifest.get(name) != expected_value
        ]
        if mismatches:
            raise ValueError(
                "checkpoint manifest/payload binding mismatch: " + ", ".join(mismatches)
            )
        expected_valid_time = self.baseline.identity.HistoricalInstant.parse(
            state.current_date
        ).to_dict()
        if dict(valid_time) != expected_valid_time:
            raise ValueError("checkpoint valid time differs from simulation state")

    def _verify_state_baseline(self, state: SimulationState) -> None:
        if state.run_id != self.session.run_id:
            raise ValueError("checkpoint run identity differs from the session")
        if state.baseline_revision != self.baseline.revision:
            raise ValueError("frozen baseline revision changed since checkpoint creation")
        if state.baseline_source_sha256 != self.baseline.source_root_sha256:
            raise ValueError("frozen baseline source identity changed since checkpoint creation")

    def _baseline_ref(self):
        return self.baseline.identity.TypedRef(
            "object",
            self.baseline.canonical_sha256(
                {
                    "revision": self.baseline.revision,
                    "version": self.baseline.version,
                    "source_root_sha256": self.baseline.source_root_sha256,
                    "conformance_index_sha256": self.baseline.conformance_index_sha256,
                }
            ),
            "urn:elba:baseline:round2-v3",
            f"urn:elba:baseline:round2-v3:{self.baseline.revision}",
        )

    @staticmethod
    def _entity_registry_document(state: SimulationState) -> dict[str, object]:
        return {
            "schema": "ELBA-SR0-ENTITY-REGISTRY-ADAPTER/1",
            "actor_ids": sorted(state.actors),
        }

    @staticmethod
    def _process_queue_document() -> dict[str, object]:
        return {"schema": "ELBA-SR0-PROCESS-QUEUE-ADAPTER/1", "entries": []}

    @staticmethod
    def _resolution_document(
        state: SimulationState, payload_sha256: object
    ) -> dict[str, object]:
        if not isinstance(payload_sha256, str) or _SHA256.fullmatch(payload_sha256) is None:
            raise ValueError("runtime payload identity must be a SHA-256")
        return {
            "schema": "ELBA-SR0-RESOLUTION-STATE-ADAPTER/1",
            "resolution": state.resolution,
            "tick": state.tick,
            "total_ticks": state.total_ticks,
            "current_date": state.current_date,
            "runtime_payload_sha256": payload_sha256,
        }

    @staticmethod
    def _coverage_document(state: SimulationState) -> dict[str, object]:
        return {
            "schema": "ELBA-SR0-SCENARIO-COVERAGE-ADAPTER/1",
            "scenario_name": state.scenario_name,
            "scenario_sha256": state.scenario_sha256,
        }

    @staticmethod
    def _uncertainty_document(state: SimulationState) -> dict[str, object]:
        return {
            "schema": "ELBA-SR0-UNCERTAINTY-CONTEXT-ADAPTER/1",
            "warnings": list(state.warnings),
        }

    @staticmethod
    def _integrated_mode(
        operator_state: Mapping[str, object], state: SimulationState
    ) -> bool:
        """Classify by reserved operator fields, never user-defined actor keys.

        Any one integrated marker selects the strict integrated schema, so a
        partial marker set fails closed.  Actor shape is validated only after
        profile selection; legacy scenarios remain free to use numeric keys
        that happen to resemble a later adapter schema.
        """

        del state
        return bool(set(operator_state) & _INTEGRATED_OPERATOR_MARKERS)

    @staticmethod
    def _verify_integrated_identity(
        operator: Mapping[str, object], state: SimulationState
    ) -> None:
        if operator["runtime_profile"] != _INTEGRATED_RUNTIME_PROFILE:
            raise ValueError("integrated checkpoint runtime_profile is invalid")
        if any(
            actor_profile_kind(actor) != CALIBRATED_ACTOR_PROFILE
            for actor in state.actors.values()
        ):
            raise ValueError(
                "integrated checkpoints require calibrated state for every actor"
            )
        initial_state_id = operator["initial_state_id"]
        if (
            not isinstance(initial_state_id, str)
            or not initial_state_id
            or initial_state_id != initial_state_id.strip()
        ):
            raise ValueError("integrated checkpoint initial_state_id is invalid")
        initial_state_sha256 = operator["initial_state_sha256"]
        if (
            not isinstance(initial_state_sha256, str)
            or _SHA256.fullmatch(initial_state_sha256) is None
        ):
            raise ValueError(
                "integrated checkpoint initial_state_sha256 is invalid"
            )
        RuntimeCheckpointStore._integrated_initial_sha256(operator)

    @staticmethod
    def _integrated_initial_sha256(
        operator: Mapping[str, object],
    ) -> str:
        value = operator.get("initial_reproducibility_sha256")
        if not isinstance(value, str) or _SHA256.fullmatch(value) is None:
            raise ValueError(
                "integrated checkpoint initial_reproducibility_sha256 is invalid"
            )
        return value

    @staticmethod
    def _operator_sequence(operator_state: Mapping[str, object]) -> int:
        sequence = operator_state.get("checkpoint_sequence", 0)
        if type(sequence) is not int or sequence < 0:
            raise ValueError("checkpoint sequence must be a non-negative integer")
        return sequence

    def _branch_root(self) -> Path:
        checkpoint_base = (self.repository.root / "checkpoints").resolve()
        branch_root = (checkpoint_base / self.session.run_id).resolve()
        self.session._assert_storage_path(checkpoint_base)
        self.session._assert_storage_path(branch_root)
        if checkpoint_base not in branch_root.parents:
            raise ValueError("checkpoint branch path escapes repository")
        if not branch_root.is_dir():
            raise ValueError("run has no published checkpoint branch")
        return branch_root

    def _payload_path(self, branch_id: str, checkpoint_id: str) -> Path:
        root = (
            self.repository.root / "checkpoints" / branch_id / checkpoint_id
        ).resolve()
        checkpoint_root = (self.repository.root / "checkpoints").resolve()
        if checkpoint_root not in root.parents:
            raise ValueError("checkpoint payload path escapes repository")
        payload = (root / self.PAYLOAD_NAME).resolve()
        if root not in payload.parents:
            raise ValueError("checkpoint payload file escapes its checkpoint directory")
        self.session._assert_storage_path(payload)
        return payload
