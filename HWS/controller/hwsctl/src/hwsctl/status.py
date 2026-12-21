from __future__ import annotations

from typing import Any
from .config import ProjectConfig


def build_status(config: ProjectConfig) -> dict[str, Any]:
    governance = config.governance
    controller = config.document["controller"]
    return {
        "schema": "HWSCTL-STATUS-1",
        "project": config.project,
        "controller_version": controller["version"],
        "controller_qualification_status": controller.get("qualification_status"),
        "official_mode_qualification_status": controller.get("official_mode_qualification_status"),
        "noncanonical_execution_enabled": bool(controller.get("noncanonical_execution_enabled")),
        "official_execution_enabled": bool(controller.get("official_execution_enabled")),
        "official_execution_requires_scoped_authority": bool(
            controller.get("official_execution_requires_scoped_authority")
        ),
        "official_execution_lock_reason": controller.get("official_execution_lock_reason"),
        "official_boundary": governance["official_boundary"],
        "january_1891_canon": governance.get("january_1891_canon"),
        "official_second_tick_authorized": governance["official_second_tick_authorized"],
        "february_1891_authorized": governance["february_1891_authorized"],
        "canonical_freeze": governance["canonical_freeze"],
        "execution_profile_id": config.execution_profile["profile_id"],
    }
