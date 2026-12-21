from __future__ import annotations

import copy
import json
import os
from pathlib import Path

from hws32.audit import audit_report
from hws32.core import HWS32Core
from hws32.ensemble import ReducedOrderEnsemble, detailed_state_to_rom_initial
from hws32.federates import DEFAULT_FEDERATES
from hws32.agency import cast_ballot, evaluate_proposal, submit_proposal
from hws32.migration import migrate_hws31_state, migrate_hws341_state


def test_360_month_full_federation_is_materially_stable(base_state):
    core = HWS32Core(base_state, master_seed=31)
    core.run(DEFAULT_FEDERATES, 360)
    report = audit_report(core.state, core._anchor_hash)
    assert report["passed"], report["errors"]
    assert core.verify_full_replay()
    for country in core.state["structural"]["countries"].values():
        assert country["fiscal"]["debt_ratio"] < 3.0
        assert abs(country["finance"]["money_growth"]) < 0.30
        assert abs(country["economy"]["inflation"]) < 0.50
        assert country["military"]["personnel"] > 0
        assert 0 <= country["military"]["mobilization"] <= 1
        assert country["economy"]["capital_stock"] > 0
        assert country["demography"]["population"] > 0
    capture = os.environ.get("HWS32_VALIDATION_CAPTURE")
    if capture:
        countries = core.state["structural"]["countries"]
        Path(capture).write_text(
            json.dumps(
                {
                    "months": 360,
                    "audit": report,
                    "trace_manifest": core.trace_manifest(),
                    "bounds": {
                        "max_debt_ratio": max(c["fiscal"]["debt_ratio"] for c in countries.values()),
                        "max_abs_money_growth": max(abs(c["finance"]["money_growth"]) for c in countries.values()),
                        "max_abs_inflation": max(abs(c["economy"]["inflation"]) for c in countries.values()),
                        "min_personnel": min(c["military"]["personnel"] for c in countries.values()),
                        "min_population": min(c["demography"]["population"] for c in countries.values()),
                        "min_capital_stock": min(c["economy"]["capital_stock"] for c in countries.values()),
                    },
                },
                indent=2,
            ),
            encoding="utf-8",
        )


def test_100_year_rom_stress_has_no_numeric_or_boundary_collapse(base_state):
    initial = detailed_state_to_rom_initial(base_state)
    ensemble = ReducedOrderEnsemble(initial, initial, 400, seed=88).run(1200)
    for key, values in ensemble.x.items():
        assert values.shape == (400, 2)
        assert (values == values).all(), key
    assert float(ensemble.x["debt_ratio"].max()) < 8.0
    assert float(abs(ensemble.x["inflation"]).max()) < 2.0
    assert float(ensemble.x["population"].min()) > 0


def test_hws31_migration_is_explicitly_noncanonical_and_repairs_recorded(base_state):
    legacy = copy.deepcopy(base_state)
    legacy["schema_version"] = "HWS-STATE-3.1"
    legacy["model_version"] = "3.1.0"
    legacy.pop("actors", None)
    legacy.pop("provenance", None)
    legacy["epistemic"] = {"parameter_draw": {}, "model_forms": {}}
    legacy["runtime"] = {"month_index": 0}
    legacy["structural"]["countries"]["A"]["military"].update(
        {"personnel": 0.0, "mobilization": 0.4}
    )
    migrated, report = migrate_hws31_state(legacy)
    assert report["validation_passed"]
    assert report["repairs"]
    assert "BLOCKED" in report["canonical_status"]
    assert migrated["provenance"]["canonical_promotion_allowed"] is False
    assert migrated["provenance"]["hws31_result_leakage"] is True
    assert migrated["structural"]["countries"]["A"]["military"]["mobilization"] == 0


def test_hws341_state_migration_preserves_legacy_procedure_semantics(base_state):
    legacy = copy.deepcopy(base_state)
    legacy["schema_version"] = "HWS-STATE-3.4"
    legacy["model_version"] = "3.4.1"
    legacy["agency"]["schema"] = "HWS34-AGENCY-1"
    for field in (
        "members",
        "protected_target_registry",
        "temporary_authorizations",
        "deadline_queue",
        "authorization_lifecycle_history",
    ):
        legacy["agency"].pop(field, None)
    for procedure in legacy["agency"]["procedures"].values():
        procedure.pop("procedure_semantics", None)
    legacy["agency"]["action_contracts"].pop("ratify_temporary_authorization", None)

    migrated, report = migrate_hws341_state(legacy)
    assert report["validation_passed"]
    assert report["legacy_semantics_preserved"] is True
    assert report["binary_checkpoint_compatibility"] == "NOT_CLAIMED"
    procedure = migrated["agency"]["procedures"]["A::procedure::cabinet"]
    assert procedure["procedure_semantics"] == "HWS34-LEGACY-1"
    proposal = submit_proposal(
        migrated,
        "A::government",
        {"type": "reform", "target": "A", "intensity": 0.2},
        "A::procedure::cabinet",
        month_index=0,
    )
    cast_ballot(migrated, proposal["proposal_id"], "A::government", "approve", month_index=0)
    decision = evaluate_proposal(migrated, proposal["proposal_id"], month_index=0)
    assert decision["decision"] == "authorized"
    assert decision["quorum_passed"] is True
    assert decision["threshold_passed"] is True
