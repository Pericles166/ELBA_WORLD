# Federate catalog

Default execution order is explicit; cadence may be accelerated by regime intensity. Every transition is still checked by the same transaction and replay contract.

| Federate | Principal state | Cadence | Canonical role |
|---|---|---:|---|
| Peace Implementation | treaty gaps, demobilization, force floor | monthly | legal/administrative state machine |
| Environment, Agriculture, Energy | weather, harvest/stock, resource availability | monthly/quarterly | material constraints |
| Health | SIR shares, capacity, mortality | monthly | population and economic shock |
| Demography, Migration | cohorts, births/deaths, conserved flows | monthly/quarterly | population stocks |
| Education, Technology, Infrastructure, Industry | human capital, knowledge/capabilities, networks, capacity | annual/quarterly | slow structural stocks |
| Economy, Labor, Trade | capital/labor production, prices, employment, bilateral flows | monthly/quarterly | real economy |
| Finance, Fiscal | banks, policy, money, credit, debt and stabilizers | monthly | nominal/financial closure |
| Social, Culture | urbanization, inequality, cohesion, ideas | quarterly | social transition |
| Perception | actor-local noisy beliefs | monthly | True/Perceived boundary |
| Actor Decisions | role-specific options and utilities | monthly | autonomous choice |
| Institution Proposal | perception-bound action proposals | monthly | actor-to-procedure bridge |
| Institution Procedure | quorum, vote weights, threshold and veto | monthly | legal authorization |
| Authorized Action Execution | registered action effects and provenance | monthly | authorized structure bridge |
| Politics, Political Transition | pressure, crisis, regime outcome, cooldown | monthly | domestic institutional closure |
| Multilateral Diplomacy | authorized diplomatic actions, trust/threat, treaty state | monthly | international legal closure |
| Multilateral Conflict | obligations, multi-party crises, intervention and conflict | monthly | international force closure |
| International Order | concentration, institutions, systemic stress | quarterly | system diagnostics |
| Military | personnel, mobilization, readiness, exhaustion | monthly | force consistency and response |
| Contingency | declared exogenous hazards | monthly | explicitly exogenous events only |

The legacy Action Resolution, Diplomacy and Conflict classes are excluded from
the default pipeline. Enterprise and Household Distribution remain optional
meso layers. Any specialist kernel requires its complete HWS 3.4 adapter
contract and independent validation artifact.
