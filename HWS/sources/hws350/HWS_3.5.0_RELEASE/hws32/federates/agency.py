from __future__ import annotations

"""Federates for proposal, institutional authorization and execution."""

from ..agency import (
    ACTION_SCOPES,
    apply_authorized_action,
    cast_ballot,
    evaluate_proposal,
    submit_proposal,
)
from ..core import Federate, FederateContract
from ..state import canonical_json_hash
from .common import event


class InstitutionProposalFederate(Federate):
    name = "INSTITUTION_PROPOSAL"
    domain = "agency"
    cadence_months = 1
    contract = FederateContract(
        reads=("actors.*.current_action", "actors.*.perceptions", "agency.procedures"),
        writes=("agency.proposal_ledger", "agency.proposal_archive_hash", "agency.proposal_archive_count", "runtime.warnings"),
        canonical_status="qualified_contract",
    )

    def step(self, state, rng, context):
        month = int(context.get("month_index", 0))
        semantic = []
        agency = state["agency"]
        # The transition event log retains every complete proposal record.
        # Once a terminal proposal is from an earlier month, the live state
        # folds it into a tamper-evident archive chain.  Keeping only current
        # month terminal records prevents every later federate transition from
        # repeatedly copying historical proposals during long simulations.
        archive_before = month
        for proposal_id in sorted(list(agency.get("proposal_ledger", {}))):
            proposal = agency["proposal_ledger"][proposal_id]
            if (
                int(proposal.get("month_index", month)) < archive_before
                and proposal.get("status") in {"rejected", "effect_applied", "failed"}
                and proposal.get("temporary_authorization_id") is None
            ):
                agency["proposal_archive_hash"] = canonical_json_hash(
                    {
                        "previous": agency.get("proposal_archive_hash", "GENESIS"),
                        "proposal_id": proposal_id,
                        "proposal": proposal,
                    }
                )
                agency["proposal_archive_count"] = int(
                    agency.get("proposal_archive_count", 0)
                ) + 1
                del agency["proposal_ledger"][proposal_id]
        existing = {
            (item.get("proposer_actor_id"), item.get("month_index"))
            for item in state["agency"].get("proposal_ledger", {}).values()
        }
        for actor_id in sorted(state.get("actors", {})):
            actor = state["actors"][actor_id]
            action = actor.get("current_action", {})
            kind = action.get("type")
            if kind in {None, "hold"} or kind not in ACTION_SCOPES:
                continue
            if (actor_id, month) in existing:
                continue
            try:
                proposal = submit_proposal(
                    state,
                    actor_id,
                    action,
                    None,
                    month_index=month,
                )
                cast_ballot(state, proposal["proposal_id"], actor_id, "approve", month_index=month)
            except ValueError as exc:
                reason = str(exc)
                state["runtime"].setdefault("warnings", []).append(
                    {"month_index": month, "producer": self.name, "actor_id": actor_id, "warning": reason}
                )
                semantic.append(
                    event(
                        context, self.name, actor_id, "institutional_proposal_rejected",
                        f"{actor_id} proposal was rejected before registration.",
                        "proposal_admission_fail_closed", grade="M", confidence="HC-D",
                        metadata={"reason_sha256": canonical_json_hash(reason)},
                    )
                )
                continue
            semantic.append(
                event(
                    context,
                    self.name,
                    proposal["proposal_id"],
                    "institutional_proposal",
                    f"{actor_id} submitted {kind} for institutional authorization.",
                    "perceived_state_bound_proposal",
                    grade="M",
                    confidence="HC-D",
                    metadata={
                        "procedure_id": proposal["procedure_id"],
                        "authority_scope": proposal["authority_scope"],
                    },
                )
            )
        return state, semantic


class InstitutionProcedureFederate(Federate):
    name = "INSTITUTION_PROCEDURE"
    domain = "agency"
    cadence_months = 1
    contract = FederateContract(
        reads=(
            "agency.proposal_ledger",
            "agency.procedures",
            "agency.offices",
            "agency.members",
            "agency.protected_target_registry",
        ),
        writes=(
            "agency.proposal_ledger",
            "agency.temporary_authorizations",
            "agency.deadline_queue",
            "agency.authorization_lifecycle_history",
        ),
        canonical_status="qualified_contract",
    )

    def step(self, state, rng, context):
        month = int(context.get("month_index", 0))
        semantic = []
        for proposal_id in sorted(state["agency"].get("proposal_ledger", {})):
            proposal = state["agency"]["proposal_ledger"][proposal_id]
            if proposal.get("status") != "proposed":
                continue
            procedure = state["agency"]["procedures"][proposal["procedure_id"]]
            voted_offices = {
                ballot["office_id"] for ballot in proposal.get("ballots", {}).values()
            }
            for office_id in procedure["eligible_offices"]:
                if office_id in voted_offices:
                    continue
                office = state["agency"]["offices"][office_id]
                person = state["agency"]["persons"].get(office.get("holder_id"), {})
                actor_id = person.get("actor_id")
                actor = state.get("actors", {}).get(actor_id)
                if actor is None:
                    continue
                # Synthetic automatic voting is intentionally confined to
                # actor-local properties; no structural true-state value is
                # consulted or copied into the ballot.
                role = actor.get("role")
                action_type = proposal["action"]["type"]
                if role == "military" and proposal["authority_scope"] == "force":
                    decision = "approve" if float(actor.get("risk_tolerance", 0.0)) >= 0.35 else "reject"
                elif role == "government" and action_type in {"challenge", "organize"}:
                    decision = "reject"
                else:
                    decision = "approve"
                cast_ballot(state, proposal_id, actor_id, decision, month_index=month)
            report = evaluate_proposal(state, proposal_id, month_index=month)
            semantic.append(
                event(
                    context,
                    self.name,
                    proposal_id,
                    f"proposal_{report['decision']}",
                    f"Institutional procedure {proposal['procedure_id']} {report['decision']} the proposal.",
                    "explicit_quorum_threshold_veto_procedure",
                    grade="M",
                    confidence="HC-D",
                    metadata={"report_sha256": report["report_sha256"]},
                )
            )
        return state, semantic


class AuthorizedActionExecutionFederate(Federate):
    name = "AUTHORIZED_ACTION_EXECUTION"
    domain = "agency"
    cadence_months = 1
    contract = FederateContract(
        reads=("agency.proposal_ledger", "agency.temporary_authorizations"),
        writes=(
            "agency.proposal_ledger",
            "agency.executed_actions",
            "agency.temporary_authorizations",
            "agency.deadline_queue",
            "agency.authorization_lifecycle_history",
            "structural.countries.*.policy",
            "structural.countries.*.military",
            "structural.world.diplomatic_action_ledger",
            "structural.world.force_action_ledger",
        ),
        canonical_status="qualified_contract",
    )

    def step(self, state, rng, context):
        month = int(context.get("month_index", 0))
        semantic = []
        world = state["structural"]["world"]
        world["diplomatic_action_ledger"] = []
        world["force_action_ledger"] = []
        for proposal_id in sorted(state["agency"].get("proposal_ledger", {})):
            proposal = state["agency"]["proposal_ledger"][proposal_id]
            if proposal.get("status") != "authorized":
                continue
            execution = apply_authorized_action(state, proposal_id, month_index=month)
            pending = bool(execution.get("effect_pending_multilateral_state_machine"))
            failed = proposal.get("status") == "failed"
            semantic.append(
                event(
                    context,
                    self.name,
                    proposal_id,
                    (
                        "authorized_action_failed"
                        if failed
                        else "authorized_action_executed"
                        if pending
                        else "authorized_effect_applied"
                    ),
                    (
                        f"Authorized {proposal['action']['type']} failed its execution-time lifecycle check."
                        if failed
                        else f"Authorized {proposal['action']['type']} was executed and awaits multilateral state effect."
                        if pending
                        else f"Authorized {proposal['action']['type']} was executed and its effect recorded."
                    ),
                    "authorized_action_contract_fail_closed" if failed else "authorized_action_contract",
                    grade="M",
                    confidence="HC-D",
                    metadata={"execution_sha256": execution["report_sha256"], "effect_pending": pending},
                )
            )
        return state, semantic
