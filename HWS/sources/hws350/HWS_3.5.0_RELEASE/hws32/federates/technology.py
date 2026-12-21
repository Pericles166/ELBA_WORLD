from __future__ import annotations
from ..core import Federate
from .common import clip, epistemic_multiplier
from ..state import iter_countries

class TechnologyFederate(Federate):
    name = "TECHNOLOGY"; domain = "technology"; cadence_months = 3
    def step(self, state, rng, context):
        world = state.get("structural",{}).get("world",{})
        tech_catalog = world.get("technology_catalog", {})
        for name, c in iter_countries(state):
            t = c.setdefault("technology", {})
            knowledge = max(0.01, float(t.get("knowledge_stock",1.0)))
            rd = max(0.0, float(t.get("rd_intensity", .006)))
            hc = clip(c.get("education",{}).get("human_capital",.55))
            cap = clip(c.get("politics",{}).get("state_capacity",.6))
            openness = clip(c.get("trade",{}).get("openness",.3))
            model_form=state.get("epistemic",{}).get("model_forms",{}).get("technology","hybrid_capability_knowledge")
            # Intentional R&D + absorptive capacity + cross-border spillovers.
            spill = float(t.get("knowledge_spillover", .002)) * openness
            knowledge_weight={"capability_diffusion":.55,"knowledge_push":1.45,"hybrid_capability_knowledge":1.0}.get(model_form,1.0)
            innovation_mult=epistemic_multiplier(state,"technology.innovation_multiplier")
            growth_q = innovation_mult*knowledge_weight*(0.22*rd*(0.35+hc)*(0.4+cap) + spill) / 4.0
            growth_q += rng.for_entity(name,"knowledge").normal(0, max(1e-5, 0.12*abs(growth_q)))
            knowledge *= max(0.98, 1.0 + growth_q)
            t["knowledge_stock"] = knowledge
            adoption = t.setdefault("adoption", {})
            capabilities = t.setdefault("capabilities", {})
            max_move = 0.0
            for tech in sorted(tech_catalog):
                spec=tech_catalog[tech]
                x = clip(adoption.get(tech, spec.get("initial",0.0)))
                prereq = spec.get("prerequisites", {})
                prereq_score = 1.0
                for p, need in prereq.items():
                    prereq_score = min(prereq_score, clip(capabilities.get(p,0.0) / max(1e-9,float(need))))
                p = float(spec.get("innovation", .01)) * (0.4+0.6*hc) * (0.4+0.6*openness)
                q = float(spec.get("imitation", .12)) * prereq_score
                if model_form=="knowledge_push":
                    p*=1.35*(knowledge/(1+knowledge)); q*=.65
                elif model_form=="capability_diffusion":
                    p*=.70; q*=1.25
                # Bass-style adoption increment, quarterly.
                dx = (p + q*x) * (1-x) / 4.0
                dx *= max(0.0, 1.0 + rng.for_entity(f"{name}:{tech}","adoption").normal(0, .10))
                nx = clip(x + dx)
                adoption[tech] = nx
                max_move = max(max_move, nx-x)
                cap_name = spec.get("capability_output")
                if cap_name:
                    capabilities[cap_name] = max(clip(capabilities.get(cap_name,0.0)), nx)
            t["transition_pressure"] = clip(max_move*12)
            t["active_model_form"] = model_form
        return state, []
