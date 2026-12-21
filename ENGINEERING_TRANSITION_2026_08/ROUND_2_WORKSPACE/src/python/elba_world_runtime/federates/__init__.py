"""V3 federates built exclusively on typed projections/effects."""

from .entity_lifecycle import EntityLifecycleFederate
from .global_flows import GlobalFlowFederate
from .observation_generation import ObservationGenerationFederate
from .political_order import PoliticalOrderFederate
from .resolution_transition import ResolutionTransitionFederate

__all__ = ["EntityLifecycleFederate", "GlobalFlowFederate", "ObservationGenerationFederate", "PoliticalOrderFederate", "ResolutionTransitionFederate"]
