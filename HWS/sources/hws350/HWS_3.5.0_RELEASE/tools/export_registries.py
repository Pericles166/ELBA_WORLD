from __future__ import annotations

"""Export deterministic JSON copies of the executable HWS registries."""

import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from hws32.model_forms import model_form_registry_document
from hws32.parameters import registry_document
from hws32.processes import process_registry_document
from hws32.adapters import adapter_registry_document
from hws32.agency import action_contract_registry_document, procedure_registry_document
from hws32.multilateral import treaty_clause_registry_document


def _write(relative_path: str, document: dict) -> None:
    path = ROOT / relative_path
    path.write_text(
        json.dumps(document, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def main() -> None:
    _write("config/HWS32_PARAMETER_REGISTRY.json", registry_document())
    _write("config/HWS32_MODEL_FORM_REGISTRY.json", model_form_registry_document())
    _write("config/HWS34_STOCHASTIC_PROCESS_REGISTRY.json", process_registry_document())
    _write("config/HWS35_PROCEDURE_REGISTRY.json", procedure_registry_document())
    _write(
        "config/HWS35_ACTION_CONTRACT_REGISTRY.json",
        action_contract_registry_document(),
    )
    _write("config/HWS34_TREATY_CLAUSE_REGISTRY.json", treaty_clause_registry_document())
    _write("config/HWS34_ADAPTER_REGISTRY.json", adapter_registry_document())


if __name__ == "__main__":
    main()
