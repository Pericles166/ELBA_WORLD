from __future__ import annotations

class ResolutionManager:
    """Maps process intensity to domain resolution. It changes effort, not causal rules."""
    def choose(self, regimes: dict[str, dict[str, float]]) -> dict[str, str]:
        mx = {k: max((r.get(k, 0.0) for r in regimes.values()), default=0.0)
              for k in ("war","security_crisis","peace_implementation","political_crisis","financial_crisis","epidemic","structural_transition")}
        return {
            "military": "micro" if mx["war"] > 0.72 else ("meso" if max(mx["war"],mx["security_crisis"]) > 0.30 else "macro"),
            "diplomacy": "meso" if max(mx["war"], mx["peace_implementation"]) > 0.25 else "macro",
            "politics": "micro" if mx["political_crisis"] > 0.75 else ("meso" if mx["political_crisis"] > 0.35 else "macro"),
            "finance": "meso" if mx["financial_crisis"] > 0.30 else "macro",
            "health": "micro" if mx["epidemic"] > 0.70 else ("meso" if mx["epidemic"] > 0.25 else "macro"),
            "technology": "meso" if mx["structural_transition"] > 0.30 else "macro",
            "economy": "meso" if max(mx["financial_crisis"], mx["structural_transition"]) > 0.35 else "macro",
        }
