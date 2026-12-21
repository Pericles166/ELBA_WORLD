from __future__ import annotations

class AdaptiveScheduler:
    """Multi-rate scheduler. Each federate declares cadence_months and optional regime triggers."""
    def should_run(self, federate, month_index: int, regimes: dict, resolution: dict) -> bool:
        cadence = max(1, int(getattr(federate, "cadence_months", 1)))
        domain = getattr(federate, "domain", getattr(federate, "name", "").lower())
        # Crisis can accelerate selected domains to monthly resolution.
        max_regime = 0.0
        trigger_keys = getattr(federate, "accelerate_on", ())
        if trigger_keys:
            for r in regimes.values():
                max_regime = max(max_regime, *(float(r.get(k, 0.0)) for k in trigger_keys))
        if max_regime >= float(getattr(federate, "acceleration_threshold", 0.65)):
            cadence = 1
        return month_index % cadence == 0
