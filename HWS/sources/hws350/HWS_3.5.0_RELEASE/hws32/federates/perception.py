from __future__ import annotations

from ..actors import update_actor_perceptions
from ..core import Federate, FederateContract


class PerceptionFederate(Federate):
    name = "PERCEPTION"
    domain = "actors"
    cadence_months = 1
    contract = FederateContract(
        reads=("structural.countries", "actors.*.information_quality", "actors.*.biases"),
        writes=("actors.*.perceptions",),
        stochastic_entities="actor_id",
    )

    def step(self, state, rng, context):
        update_actor_perceptions(state, rng, int(context.get("month_index", 0)))
        return state, []
