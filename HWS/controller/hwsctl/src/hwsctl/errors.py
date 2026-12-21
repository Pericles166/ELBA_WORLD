from __future__ import annotations

class HwsCtlError(RuntimeError):
    """Base controller error."""

class ConfigError(HwsCtlError):
    pass

class IntegrityError(HwsCtlError):
    pass

class PolicyError(HwsCtlError):
    pass

class ExecutionLockedError(PolicyError):
    pass

class AuthorityError(PolicyError):
    pass

class OneShotLatchError(PolicyError):
    pass

class QualificationError(HwsCtlError):
    pass
