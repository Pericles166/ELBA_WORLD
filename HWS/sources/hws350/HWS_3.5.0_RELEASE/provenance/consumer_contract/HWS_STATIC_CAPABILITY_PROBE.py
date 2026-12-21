from __future__ import annotations
import hashlib, json, pathlib, sys
from hws32.agency import evaluate_proposal
from hws32.adapters import AdapterContract, validate_adapter_contract

out = pathlib.Path(__file__).with_name("HWS_DUAL_THRESHOLD_STATIC_TEST.json")
weights = {"OFF-A": 0.40, "OFF-B": 0.30, "OFF-C": 0.20, "OFF-D": 0.10}
persons = {f"P-{x}": {"person_id": f"P-{x}", "status": "active"} for x in "ABCD"}
offices = {f"OFF-{x}": {"office_id": f"OFF-{x}", "status": "active", "holder_id": f"P-{x}"} for x in "ABCD"}
procedure = {"procedure_id": "PROC-STATIC-DUAL", "eligible_offices": list(weights), "vote_weights": weights, "quorum": 2/3, "approval_threshold": 2/3, "veto_offices": [], "authorized_scopes": ["legislation"], "member_count_threshold": 2/3}
ballots = {f"ACT-{x}": {"office_id": f"OFF-{x}", "person_id": f"P-{x}", "decision": "approve"} for x in "AB"}
state = {"agency": {"procedures": {"PROC-STATIC-DUAL": procedure}, "proposal_ledger": {"PROP-STATIC": {"status": "proposed", "procedure_id": "PROC-STATIC-DUAL", "authority_scope": "legislation", "ballots": ballots, "stage_history": []}}, "offices": offices, "persons": persons}}
report = evaluate_proposal(state, "PROP-STATIC", month_index=0)
member_fraction = len(ballots) / len(offices)
author_rule = report["approval_weight"] / report["eligible_weight"] >= 2/3 and member_fraction >= 2/3
def contract_error(input_paths, output_paths):
    try:
        contract = AdapterContract("STATIC-GOVERNANCE", "governance", "0", tuple(input_paths), tuple(output_paths), ("STATIC",), (), "0"*64, "1"*64, "2"*64)
        validate_adapter_contract(contract)
        return None
    except Exception as exc:
        return f"{type(exc).__name__}: {exc}"
result = {
  "artifact_id": "EUROPE1890-HWS341-DUAL-THRESHOLD-STATIC-PROBE", "artifact_version": "0.9.0", "status": "PASS_GAP_REPRODUCED",
  "execution_class": "STATIC_MONTH_ZERO_SINGLE_PROPOSAL_NO_CAMPAIGN_NO_TIME_ADVANCE",
  "case": {"weights": weights, "approving_offices": list(ballots), "weighted_yes_over_eligible": report["approval_weight"] / report["eligible_weight"], "approving_member_count_over_eligible": member_fraction, "required_weight_fraction": 2/3, "required_member_fraction": 2/3},
  "hws_report": report, "hws_authorized": report["decision"] == "authorized", "author_dual_rule_authorized": author_rule,
  "semantic_mismatch_reproduced": report["decision"] == "authorized" and not author_rule,
  "member_count_threshold_field_ignored_by_current_evaluator": procedure["member_count_threshold"] == 2/3 and report["decision"] == "authorized",
  "adapter_input_agency_error": contract_error(["agency.procedures"], ["structural.countries.GER_CONF.governance"]),
  "adapter_output_agency_error": contract_error(["structural.countries.GER_CONF"], ["agency.procedures.GER_CONF"]),
}
out.write_text(json.dumps(result, indent=2, sort_keys=True)+"\n", encoding="utf-8")
print(json.dumps({"status": result["status"], "semantic_mismatch_reproduced": result["semantic_mismatch_reproduced"]}))
