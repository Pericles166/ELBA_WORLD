from __future__ import annotations

import json
import hashlib
from pathlib import Path

import pytest

from elba_world_runtime.canonical_json import canonical_bytes, canonical_sha256
from elba_world_runtime.checkpoint import CheckpointManifest, CheckpointRepository
from elba_world_runtime.contracts import SchemaRegistry
from elba_world_runtime.resolution import InformationLossEntry, ResolutionEngine, ResolutionProfile, ResolutionVector
from elba_world_runtime.uncertainty import (
    PathDependenceCarrier,
    PathDependenceRules,
    PathDependenceState,
    Reducibility,
    UncertaintyCarrier,
    UncertaintyRepresentation,
    UncertaintyType,
    advance_path_dependence,
    propagate_uncertainty,
)

from .helpers import instant, ref


def _uncertainty(identity: str, kind: UncertaintyType) -> UncertaintyCarrier:
    return UncertaintyCarrier(
        identity,
        kind,
        ref(identity),
        UncertaintyRepresentation.INTERVAL,
        {"low": 0, "high": 1},
        (ref("dependence"),),
        (ref("evidence"),),
        Reducibility.PARTLY_REDUCIBLE,
        ref("bounded-union-rule"),
        None,
        {"widens_claim": True},
        (ref("provenance"),),
    )


def test_uncertainty_propagation_preserves_material_inputs_and_types():
    combined = propagate_uncertainty(
        "combined",
        (
            _uncertainty("measurement", UncertaintyType.MEASUREMENT),
            _uncertainty("semantic", UncertaintyType.SEMANTIC),
        ),
        ref("output"),
        ref("bounded-union-rule"),
    )
    assert combined.uncertainty_type is UncertaintyType.STRUCTURAL
    assert combined.claim_effect["material_sources"] == ("measurement", "semantic")
    schemas = SchemaRegistry(Path(__file__).resolve().parents[4] / "contracts" / "v3")
    schemas.validate("https://schemas.elba.world/v3/world/uncertainty.schema.json", combined.to_dict())
    for kind in UncertaintyType:
        schemas.validate(
            "https://schemas.elba.world/v3/world/uncertainty.schema.json",
            _uncertainty(kind.value.lower(), kind).to_dict(),
        )
    with pytest.raises(TypeError, match="frozen"):
        combined.parameters["source_types"] = []
    unknown = UncertaintyCarrier(
        "unknown",
        UncertaintyType.MODEL_FORM,
        ref("unknown"),
        UncertaintyRepresentation.NARRATIVE_LIMIT,
        {"dependence_status": "UNKNOWN"},
        (),
        (),
        Reducibility.UNKNOWN,
        ref("rule"),
        None,
        {},
        (),
    )
    assert unknown.to_dict()["parameters"]["dependence_status"] == "UNKNOWN"
    with pytest.raises(ValueError, match="explicitly UNKNOWN"):
        UncertaintyCarrier(
            "ambiguous",
            UncertaintyType.MODEL_FORM,
            ref("ambiguous"),
            UncertaintyRepresentation.SET,
            {},
            (),
            (),
            Reducibility.UNKNOWN,
            ref("rule"),
            None,
            {},
            (),
        )
    with pytest.raises(ValueError, match="at least one"):
        propagate_uncertainty("empty", (), ref("output"), ref("rule"))


def test_path_carrier_persists_across_checkpoint_and_resolution_identity(tmp_path):
    carrier = PathDependenceCarrier(
        "carrier",
        "LEGAL_PRECEDENT",
        (ref("state"),),
        (ref("event"),),
        ref("state-v1"),
        ref("persistence-rule"),
        ref("decay-rule"),
        ref("reinforcement-rule"),
        ({"predicate": "shock-at-least-threshold"},),
        ref("cross-resolution-rule"),
        (ref("uncertainty"),),
        (ref("evidence"),),
        {"restricts_claim": "path state must be cited"},
    )
    schemas = SchemaRegistry(Path(__file__).resolve().parents[4] / "contracts" / "v3")
    schemas.validate(
        "https://schemas.elba.world/v3/world/path-dependence-carrier.schema.json",
        carrier.to_dict(),
    )
    rules = PathDependenceRules(
        ref("persistence-rule"),
        1.0,
        ref("decay-rule"),
        0.1,
        ref("reinforcement-rule"),
        0.5,
        5.0,
    )
    initial = PathDependenceState(
        "state-v1",
        "carrier",
        ref("state-v1"),
        ref("checkpoint-v1"),
        ref("resolution-v1"),
        10.0,
    )
    decayed = advance_path_dependence(
        carrier,
        initial,
        rules,
        next_state_id="state-v2",
        next_state_ref=ref("state-v2"),
        checkpoint_ref=ref("checkpoint-v2"),
        resolution_profile_ref=ref("resolution-v1"),
    )
    checkpoint_payload = canonical_bytes(decayed.to_dict())
    checkpoint_manifest = CheckpointManifest(
        "path-state-checkpoint",
        "world",
        "path-branch",
        "DIAGNOSTIC",
        ref("baseline"),
        None,
        instant(),
        "2026-08-25T00:00:00Z",
        hashlib.sha256(checkpoint_payload).hexdigest(),
        "2" * 64,
        "3" * 64,
        "4" * 64,
        "5" * 64,
        "6" * 64,
        "7" * 64,
        "8" * 64,
        "9" * 64,
    )
    committed_checkpoint = CheckpointRepository(tmp_path).commit(
        checkpoint_manifest,
        expected_parent_hash=None,
        payloads={"path-state.json": checkpoint_payload},
    )
    high = ResolutionVector(1, 1, 2, 1, 1, 1, 1, 1)
    low = ResolutionVector(1, 1, 1, 1, 1, 1, 1, 1)
    profile = ResolutionProfile(
        "resolution-v1",
        "state",
        high,
        high,
        ResolutionVector(0, 0, 0, 0, 0, 0, 0, 0),
        {},
        1,
        0.75,
        0.25,
        frozenset({"identity", "path-carrier"}),
        2.0,
        True,
        instant().normalized_ordinal,
    )
    successor_profile, resolution_transition = ResolutionEngine().evaluate(
        profile,
        low,
        trigger_score=0.0,
        at=instant("1891-03-01T00:00:00"),
        transition_id="resolution-down",
        loss_ledger=(InformationLossEntry("actor", "aggregate", 1, "wider", ("claim",), "archive:path", True, 1.0),),
    )
    resolution_v2_ref = ref(
        "resolution-v2",
        canonical_sha256({"profile_id": successor_profile.profile_id, "actor": successor_profile.current.actor, "transition_id": resolution_transition.transition_id}),
    )
    reinforced = advance_path_dependence(
        carrier,
        decayed,
        rules,
        next_state_id="state-v3",
        next_state_ref=ref("state-v3"),
        checkpoint_ref=ref("path-state-checkpoint", committed_checkpoint.content_sha256),
        resolution_profile_ref=resolution_v2_ref,
        reinforcement=2.0,
    )
    disrupted = advance_path_dependence(
        carrier,
        reinforced,
        rules,
        next_state_id="state-v4",
        next_state_ref=ref("state-v4"),
        checkpoint_ref=ref("checkpoint-v4"),
        resolution_profile_ref=ref("resolution-v2"),
        disruption=5.0,
    )
    assert decayed.value == 9.0
    assert reinforced.value == pytest.approx(9.1)
    assert disrupted.value == 0.0 and disrupted.disrupted
    assert decayed.checkpoint_ref != reinforced.checkpoint_ref
    assert decayed.resolution_profile_ref != reinforced.resolution_profile_ref
    assert json.loads(canonical_bytes(reinforced.to_dict())) == reinforced.to_dict()
    assert canonical_sha256(carrier.to_dict()) != canonical_sha256(reinforced.to_dict())
