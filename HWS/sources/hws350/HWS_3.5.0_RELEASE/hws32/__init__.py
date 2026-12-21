"""HWS 3.5 - auditable institution-bound historical simulation Core."""
from .version import MODEL_VERSION as __version__
from .core import HWS32Core
from .ensemble import ReducedOrderEnsemble, RealizationPlan, replay_rom_candidate
from .identity import (
    build_execution_manifest,
    build_realization_manifest,
    build_scenario_manifest,
    lift_realization_manifest,
)
from .regime import RegimeDetector
