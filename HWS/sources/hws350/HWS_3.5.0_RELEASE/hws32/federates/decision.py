from __future__ import annotations

from ..actors import choose_action
from ..core import Federate, FederateContract
from ..parameters import parameter
from .common import clip, event


class ActorDecisionFederate(Federate):
    name = "ACTOR_DECISIONS"
    domain = "actors"
    cadence_months = 1
    contract = FederateContract(
        reads=("actors.*.perceptions", "actors.*.goals", "actors.*.memory"),
        writes=(
            "actors.*.current_action",
            "actors.*.decision_history",
            "actors.*.last_decision_diagnostics",
            "actors.*.memory",
            "structural.world.action_ledger",
        ),
        stochastic_entities="actor_id",
    )

    def step(self, state, rng, context):
        month = int(context.get("month_index", 0))
        ledger = []
        semantic = []
        decay = parameter(state, "actors.memory_decay")
        for actor_id in sorted(state.get("actors", {})):
            actor = state["actors"][actor_id]
            action, diagnostics = choose_action(actor, state, rng.for_entity(actor_id, "choice"))
            action.update({"actor_id": actor_id, "country": actor["country"], "month_index": month})
            actor["current_action"] = action
            history = actor.setdefault("decision_history", [])
            history.append({"month_index": month, "action": dict(action)})
            if len(history) > 12:
                del history[:-12]
            actor["last_decision_diagnostics"] = diagnostics
            memory = actor.setdefault("memory", {})
            for key in list(memory):
                memory[key] = float(memory[key]) * decay
            memory[f"action:{action['type']}"] = memory.get(f"action:{action['type']}", 0.0) + 1.0
            ledger.append(dict(action))
            if action["type"] != "hold":
                semantic.append(
                    event(
                        context,
                        self.name,
                        actor_id,
                        "actor_decision",
                        f"{actor_id} selected {action['type']}.",
                        "bounded_rational_choice_under_perceived_state",
                        grade="M",
                        confidence="HC-D",
                        metadata={"target": action["target"], "intensity": action["intensity"]},
                    )
                )
        state["structural"]["world"]["action_ledger"] = ledger
        return state, semantic


class ActionResolutionFederate(Federate):
    name = "ACTION_RESOLUTION"
    domain = "actors"
    cadence_months = 1
    contract = FederateContract(
        reads=("structural.world.action_ledger", "actors.*.authority"),
        writes=("structural.countries.*.policy", "structural.countries.*.politics", "structural.countries.*.military"),
    )

    def step(self, state, rng, context):
        countries = state["structural"]["countries"]
        actors = state.get("actors", {})
        for country in countries.values():
            policy = country.setdefault("policy", {})
            # Monthly decay prevents actions from becoming permanent hidden state.
            for key in ("fiscal_stance", "reform_effort", "repression", "conciliation", "deterrence", "opposition_pressure"):
                policy[key] = 0.70 * float(policy.get(key, 0.0))
        for action in state["structural"]["world"].get("action_ledger", []):
            actor = actors.get(action.get("actor_id"), {})
            country_name = actor.get("country")
            if country_name not in countries:
                continue
            country = countries[country_name]
            policy = country.setdefault("policy", {})
            strength = clip(actor.get("authority", 0.0)) * clip(action.get("intensity", 0.0))
            kind = action.get("type")
            if kind == "stimulate":
                policy["fiscal_stance"] = clip(policy.get("fiscal_stance", 0.0) + strength, -1, 1)
            elif kind == "austerity":
                policy["fiscal_stance"] = clip(policy.get("fiscal_stance", 0.0) - strength, -1, 1)
            elif kind == "reform":
                policy["reform_effort"] = clip(policy.get("reform_effort", 0.0) + strength)
            elif kind == "repress":
                policy["repression"] = clip(policy.get("repression", 0.0) + strength)
            elif kind in ("conciliate", "negotiate", "deescalate"):
                policy["conciliation"] = clip(policy.get("conciliation", 0.0) + strength)
            elif kind in ("deter", "arm"):
                policy["deterrence"] = clip(policy.get("deterrence", 0.0) + strength)
            elif kind in ("organize", "challenge", "pressure_government"):
                policy["opposition_pressure"] = clip(policy.get("opposition_pressure", 0.0) + strength)
        return state, []
