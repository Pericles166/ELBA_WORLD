from __future__ import annotations

import ast
import json
from pathlib import Path

from hws32.core import HWS32Core
from hws32.federates.conflict import ConflictFederate
from hws32.federates.decision import ActorDecisionFederate
from hws32.federates.demography import DemographyFederate
from hws32.federates.diplomacy import DiplomacyFederate
from hws32.federates.economy import EconomyFederate
from hws32.federates.finance import FinanceFederate
from hws32.federates.fiscal import FiscalFederate
from hws32.federates.health import HealthFederate
from hws32.federates.perception import PerceptionFederate
from hws32.federates.politics import PoliticsFederate
from hws32.federates.technology import TechnologyFederate
from hws32.parameters import PARAMETERS, REGISTRY_SHA256, registry_document
from hws32.model_forms import model_form_registry_document
from hws32.processes import PROCESS_REGISTRY, process_registry_document, resolve_process
from hws32.adapters import adapter_registry_document
from hws32.agency import action_contract_registry_document, procedure_registry_document
from hws32.multilateral import treaty_clause_registry_document


ROOT = Path(__file__).resolve().parents[1]


def test_exported_parameter_registry_matches_executable_registry():
    exported = json.loads((ROOT / "config/HWS32_PARAMETER_REGISTRY.json").read_text())
    assert exported == registry_document()
    assert exported["registry_sha256"] == REGISTRY_SHA256


def test_exported_model_form_and_process_registries_match_executable_registries():
    model_forms = json.loads((ROOT / "config/HWS32_MODEL_FORM_REGISTRY.json").read_text())
    processes = json.loads(
        (ROOT / "config/HWS34_STOCHASTIC_PROCESS_REGISTRY.json").read_text()
    )
    assert model_forms == model_form_registry_document()
    assert processes == process_registry_document()


def test_exported_historical_agency_registries_match_executable_registries():
    mappings = {
        "HWS35_PROCEDURE_REGISTRY.json": procedure_registry_document(),
        "HWS35_ACTION_CONTRACT_REGISTRY.json": action_contract_registry_document(),
        "HWS34_TREATY_CLAUSE_REGISTRY.json": treaty_clause_registry_document(),
        "HWS34_ADAPTER_REGISTRY.json": adapter_registry_document(),
    }
    for filename, expected in mappings.items():
        assert json.loads((ROOT / "config" / filename).read_text()) == expected


def test_every_detailed_stochastic_route_is_registered():
    routes = {
        ("ECONOMY", "output"): "economy.output",
        ("FINANCE", "stress"): "finance.stress",
        ("PERCEPTION", "domestic:any.path"): "actors.observation",
        ("ACTOR_DECISIONS", "choice"): "actors.choice",
        ("AGRICULTURE", "harvest"): "agriculture.harvest",
        ("CONFLICT", "escalation"): "conflict.escalation",
        ("MULTILATERAL_CONFLICT", "escalation"): "conflict.escalation",
        ("ENTERPRISE_MESO", "innovation"): "enterprise.innovation",
        ("ENVIRONMENT", "weather"): "environment.weather",
        ("TECHNOLOGY", "knowledge"): "technology.knowledge",
        ("TECHNOLOGY", "adoption"): "technology.adoption",
        ("POLITICAL_TRANSITION", "transition_outcome"): "politics.transition_outcome",
        ("CONTINGENCY", "hazard"): "contingency.hazard",
    }
    assert set(routes.values()) == set(PROCESS_REGISTRY)
    for (federate, channel), process_id in routes.items():
        assert resolve_process(federate, channel).process_id == process_id


def test_every_parameter_lookup_is_registered():
    referenced = set()
    for path in (ROOT / "hws32").rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id == "parameter"
                and len(node.args) >= 2
                and isinstance(node.args[1], ast.Constant)
                and isinstance(node.args[1].value, str)
            ):
                referenced.add(node.args[1].value)
    assert referenced
    assert referenced <= set(PARAMETERS)


def test_every_registered_model_form_executes(base_state):
    registry = json.loads((ROOT / "config/HWS32_MODEL_FORM_REGISTRY.json").read_text())
    federates = {
        "economy": [EconomyFederate()],
        "actors": [PerceptionFederate(), ActorDecisionFederate()],
        "politics": [PoliticsFederate()],
        "conflict": [ConflictFederate()],
        "diplomacy": [DiplomacyFederate()],
        "finance": [FinanceFederate()],
        "fiscal": [FiscalFederate()],
        "demography": [DemographyFederate()],
        "health": [HealthFederate()],
        "technology": [TechnologyFederate()],
    }
    for domain, specification in registry["domains"].items():
        for form in specification["forms"]:
            state = json.loads(json.dumps(base_state))
            state["epistemic"]["model_forms"][domain] = form
            core = HWS32Core(state, master_seed=100)
            core.run(federates[domain], 1)
            assert core.verify_full_replay(), (domain, form)
