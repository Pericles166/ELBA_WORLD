from elba_control.commands.tranche_admission import qualification_gate

from ._admission import valid_bundle


def test_failed_research_profiles_do_not_veto_simulation():
    registry, inputs = valid_bundle()
    allowed, reasons = qualification_gate(
        simulation_qualification_ref=inputs.simulation_qualification_ref,
        registry=registry,
        non_execution_profiles={
            "Historical World": "FAILED", "Causal Model": "SUSPENDED",
            "EHS": "MISSING", "Historiographical Product": "EXPIRED",
        },
    )
    assert allowed
    assert len(reasons) == 4
