"""ELBA WORLD V3 local control plane.

The package is deliberately transport- and authority-boundary focused.  It does
not embed a simulation runtime and it never treats local configuration as
authority.
"""

from .protocol.errors import ControlError

__all__ = ["ControlError"]
__version__ = "3.0.0"
