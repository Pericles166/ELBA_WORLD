from __future__ import annotations

from dataclasses import FrozenInstanceError
from math import inf, nan

import pytest

from elba_simulation_runtime.actor_model import (
    CALIBRATED_ACTOR_PROFILE,
    CALIBRATED_NUMERIC_FIELDS,
    LEGACY_ACTOR_PROFILE,
    CalibratedActorModel,
    actor_profile_kind,
    calibrated_actor_or_none,
    deterministic_actor_update,
    deterministic_decision_utilities,
    select_deterministic_action,
)
from elba_simulation_runtime.evolution import (
    DecisionRecord,
    EffectProposalRecord,
    EventRecord,
    EvolutionFrame,
    EvolutionReference,
)


def _calibrated_fields() -> dict[str, float]:
    return {
        "calibration_version": 1.0,
        "goal_security": 0.40,
        "goal_stability": 0.40,
        "goal_growth": 0.40,
        "goal_legitimacy": 0.40,
        "goal_peace": 0.40,
        "constraint_authority": 0.40,
        "constraint_resources": 0.40,
        "constraint_escalation": 0.40,
        "political_tendency": 0.0,
        "diplomatic_memory_threat": 0.40,
        "diplomatic_memory_trust": 0.40,
        "military_posture_readiness": 0.40,
        "military_posture_mobilization": 0.40,
        "military_posture_threat": 0.40,
        "military_posture_war_exhaustion": 0.40,
    }


def _model(actor_id: str = "actor:a") -> CalibratedActorModel:
    return CalibratedActorModel.from_numeric_state(actor_id, _calibrated_fields())


def _decision(
    decision_id: str = "decision:a:0", actor_id: str = "actor:a"
) -> DecisionRecord:
    return DecisionRecord(
        decision_id=decision_id,
        actor_id=actor_id,
        historical_date="1891-01-01",
        knowledge_cutoff="1891-01-01",
        selected_action="respond",
        scores={"respond": 0.8, "hold": 0.3},
        calibration_sha256=_model(actor_id).content_sha256,
    )


def _effect(
    decision: DecisionRecord,
    effect_id: str = "effect:a:0",
    selector: str = "actor.a.readiness",
) -> EffectProposalRecord:
    return EffectProposalRecord(
        effect_id=effect_id,
        component_id="sr3.actor-response",
        effective_date="1891-01-01",
        scheduler_phase=2,
        dependency_layer=2,
        selector=selector,
        operation="SET",
        value=0.5,
        source_id=decision.decision_id,
        source_kind="ACTOR_DECISION",
        source_decision_ref=decision.reference,
    )


def _system_effect() -> EffectProposalRecord:
    return EffectProposalRecord(
        effect_id="effect:system:0",
        component_id="sr3.exogenous-forcing",
        effective_date="1891-01-01",
        scheduler_phase=0,
        dependency_layer=0,
        selector="world.external_pressure",
        operation="SET",
        value=0.42,
        source_id="sr3.semantic-forcing",
        source_kind="SYSTEM_COMPONENT",
    )


def _event(
    decisions: tuple[DecisionRecord, ...],
    effects: tuple[EffectProposalRecord, ...],
) -> EventRecord:
    return EventRecord(
        event_id="event:period:0",
        event_type="PERIOD_RESOLVED",
        historical_date="1891-01-01",
        participant_ids=tuple(item.actor_id for item in reversed(decisions)),
        decision_refs=tuple(item.reference for item in reversed(decisions)),
        effect_refs=tuple(item.reference for item in reversed(effects)),
        metadata={"nested": {"labels": ["diagnostic", "nonofficial"]}},
    )


def _frame(*, reverse: bool = False) -> EvolutionFrame:
    first = _decision()
    second = _decision("decision:b:0", "actor:b")
    first_effect = _effect(first)
    second_effect = _effect(second, "effect:b:0", "actor.b.readiness")
    system_effect = _system_effect()
    decisions = (second, first) if reverse else (first, second)
    actor_effects = (
        (second_effect, first_effect) if reverse else (first_effect, second_effect)
    )
    effects = (*actor_effects, system_effect)
    system_event = EventRecord(
        event_id="event:system:0",
        event_type="EXOGENOUS_FORCING",
        historical_date="1891-01-01",
        participant_ids=("world",),
        decision_refs=(),
        effect_refs=(system_effect.reference,),
    )
    return EvolutionFrame(
        tick_index=0,
        historical_date="1891-01-01",
        parent_state_sha256="1" * 64,
        resulting_state_sha256="2" * 64,
        decisions=decisions,
        effect_proposals=effects,
        events=(_event(decisions, actor_effects), system_event),
    )


def test_sr0_actor_is_unambiguously_legacy() -> None:
    state = {"readiness": 0.2, "sensitivity": 0.8}
    assert actor_profile_kind(state) == LEGACY_ACTOR_PROFILE
    assert calibrated_actor_or_none("actor:legacy", state) is None


def test_calibrated_contract_is_exact_but_allows_unreserved_runtime_values() -> None:
    state = {**_calibrated_fields(), "readiness": 0.25}
    assert actor_profile_kind(state) == CALIBRATED_ACTOR_PROFILE
    model = calibrated_actor_or_none("actor:a", state)
    assert model is not None
    assert set(model.to_numeric_fields()) == CALIBRATED_NUMERIC_FIELDS
    assert model.to_dict()["official"] is False

    partial = _calibrated_fields()
    partial.pop("goal_security")
    with pytest.raises(ValueError, match="missing"):
        actor_profile_kind(partial)

    unknown = {**_calibrated_fields(), "goal_unknown": 0.2}
    with pytest.raises(ValueError, match="unknown reserved"):
        actor_profile_kind(unknown)


@pytest.mark.parametrize("bad", [nan, inf, -inf])
def test_actor_calibration_rejects_nonfinite_values(bad: float) -> None:
    state = _calibrated_fields()
    state["goal_security"] = bad
    with pytest.raises(ValueError, match="finite"):
        CalibratedActorModel.from_numeric_state("actor:a", state)


def test_every_required_actor_dimension_changes_deterministic_utility() -> None:
    base = _calibrated_fields()
    baseline = tuple(deterministic_decision_utilities(_model(), 0.55).values())
    for field_name in sorted(CALIBRATED_NUMERIC_FIELDS - {"calibration_version"}):
        changed = dict(base)
        changed[field_name] = float(changed[field_name]) + 0.01
        actor = CalibratedActorModel.from_numeric_state("actor:a", changed)
        observed = tuple(deterministic_decision_utilities(actor, 0.55).values())
        assert observed != baseline, field_name


def test_decision_and_update_are_deterministic_and_immutable() -> None:
    actor = _model()
    scores = deterministic_decision_utilities(actor, 0.75)
    assert select_deterministic_action(scores) in {"hold", "respond"}
    assert select_deterministic_action({"z": 1.0, "a": 1.0}) == "a"
    with pytest.raises(TypeError):
        scores["hold"] = 99.0  # type: ignore[index]

    first = deterministic_actor_update(
        actor, selected_action="respond", world_tension=0.75
    )
    second = deterministic_actor_update(
        actor, selected_action="respond", world_tension=0.75
    )
    assert dict(first) == dict(second)
    assert set(first) == CALIBRATED_NUMERIC_FIELDS
    with pytest.raises(TypeError):
        first["goal_security"] = 0.0  # type: ignore[index]


def test_evolution_records_are_deeply_immutable_and_nonofficial() -> None:
    frame = _frame()
    decision = frame.decisions[0]
    event = next(item for item in frame.events if item.metadata)
    assert frame.official is False
    assert all(item.official is False for item in (*frame.decisions, *frame.effect_proposals, *frame.events))
    with pytest.raises(TypeError):
        decision.scores["hold"] = 4.0  # type: ignore[index]
    nested = event.metadata["nested"]
    assert isinstance(nested, dict) is False
    with pytest.raises(TypeError):
        nested["labels"] = ()  # type: ignore[index]
    with pytest.raises(FrozenInstanceError):
        frame.tick_index = 1  # type: ignore[misc]


def test_evolution_ordering_and_round_trip_are_deterministic() -> None:
    forward = _frame()
    reversed_input = _frame(reverse=True)
    assert forward.to_dict() == reversed_input.to_dict()
    assert forward.content_sha256 == reversed_input.content_sha256
    assert EvolutionFrame.from_dict(forward.to_dict()).to_dict() == forward.to_dict()


def test_evolution_from_dict_rejects_missing_unknown_and_hash_tampering() -> None:
    frame = _frame()
    missing = frame.to_dict()
    missing.pop("events")
    with pytest.raises(ValueError, match="missing"):
        EvolutionFrame.from_dict(missing)

    unknown = frame.to_dict()
    unknown["authority"] = "NONE"
    with pytest.raises(ValueError, match="unknown"):
        EvolutionFrame.from_dict(unknown)

    tampered = frame.to_dict()
    tampered["resulting_state_sha256"] = "3" * 64
    with pytest.raises(ValueError, match="content hash mismatch"):
        EvolutionFrame.from_dict(tampered)

    decision = _decision()
    altered_decision = decision.to_dict()
    altered_decision["actor_id"] = "actor:other"
    with pytest.raises(ValueError, match="content hash mismatch"):
        DecisionRecord.from_dict(altered_decision)


def test_records_reject_nonfinite_data_and_broken_chain_references() -> None:
    with pytest.raises(ValueError, match="finite"):
        DecisionRecord(
            decision_id="decision:a:0",
            actor_id="actor:a",
            historical_date="1891-01-01",
            knowledge_cutoff="1891-01-01",
            selected_action="respond",
            scores={"respond": nan},
            calibration_sha256="4" * 64,
        )

    decision = _decision()
    with pytest.raises(ValueError, match="finite"):
        EffectProposalRecord(
            effect_id="effect:a:0",
            component_id="sr3.actor-response",
            effective_date="1891-01-01",
            scheduler_phase=2,
            dependency_layer=2,
            selector="actor.a.readiness",
            operation="SET",
            value=inf,
            source_id=decision.decision_id,
            source_kind="ACTOR_DECISION",
            source_decision_ref=decision.reference,
        )

    effect = _effect(decision)
    event = EventRecord(
        event_id="event:period:0",
        event_type="PERIOD_RESOLVED",
        historical_date="1891-01-01",
        participant_ids=(decision.actor_id,),
        decision_refs=(decision.reference,),
        effect_refs=(effect.reference,),
    )
    forged = EvolutionReference("effect-proposal", effect.effect_id, "9" * 64)
    broken_event = EventRecord(
        event_id=event.event_id,
        event_type=event.event_type,
        historical_date=event.historical_date,
        participant_ids=event.participant_ids,
        decision_refs=event.decision_refs,
        effect_refs=(forged,),
    )
    with pytest.raises(ValueError, match="unknown or altered effect"):
        EvolutionFrame(
            tick_index=0,
            historical_date="1891-01-01",
            parent_state_sha256="1" * 64,
            resulting_state_sha256="2" * 64,
            decisions=(decision,),
            effect_proposals=(effect,),
            events=(broken_event,),
        )
