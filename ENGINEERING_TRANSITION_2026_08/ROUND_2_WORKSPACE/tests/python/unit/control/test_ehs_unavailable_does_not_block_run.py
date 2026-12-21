from dataclasses import replace

from elba_control.commands.tranche_admission import evaluate_successor_tranche_admission

from ._admission import valid_bundle


def test_ehs_source_ecology_and_publication_have_no_grant_or_veto_effect():
    registry, inputs = valid_bundle()
    variants = (
        {},
        {"EHS": "ABSENT", "SOURCE_ECOLOGY": "ABSENT"},
        {"EHS": "UNAVAILABLE", "SOURCE_ECOLOGY": "STALE"},
        {"EHS": "HASH_DIFFERENT", "SOURCE_ECOLOGY": "HASH_DIFFERENT", "PUBLICATION": "DENIED"},
    )
    decisions = [
        evaluate_successor_tranche_admission(replace(inputs, non_execution_observations=value), registry)
        for value in variants
    ]
    assert all(item.decision == "ALLOW" for item in decisions)
    assert len({item.binding_sha256 for item in decisions}) == 1
