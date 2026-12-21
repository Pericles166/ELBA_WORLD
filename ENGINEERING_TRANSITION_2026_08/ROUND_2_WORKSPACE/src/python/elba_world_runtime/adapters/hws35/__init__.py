"""HWS 3.5 compatibility boundary. No qualification is inherited."""

from .kernel import Hws35KernelAdapter, LegacyKernelIdentity
from .state_projection import LegacyStateProjection

__all__ = ["Hws35KernelAdapter", "LegacyKernelIdentity", "LegacyStateProjection"]
