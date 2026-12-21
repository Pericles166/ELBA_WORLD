# HWS 3.4 Historical Agency contract

## Qualification boundary

HWS 3.4 qualifies a generic software mechanism for institution-bound historical agency. It does not qualify any historical country's ontology, any Europe-1890 data, or any Canonical campaign. Default three-role actors remain synthetic smoke fixtures.

## Ontology

The agency state separates persons, offices, institutions, factions, and social organizations. Every record has a stable identifier, country, lifecycle status, and explicit references. Office holding and authority are graph edges rather than attributes silently attached to a person. Appointment, veto, agenda, budget, foreign-policy, force, legislation, and administration authority are distinct scopes.

## Action pipeline

An action may affect true structural state only after four hash-auditable stages:

1. `proposed`: an actor produces a proposal from its perceived state and names a registered action contract and procedure;
2. `authorized` or `rejected`: the named institution applies its explicit procedure, quorum, threshold, vote weights, and veto rules;
3. `executed`: an authorized action is dispatched to its registered executor or specialist adapter;
4. `effect_applied` or `failed`: the actual patch, event provenance, and failure reason are recorded.

No proposal or rejected proposal may change structural state. Each ballot binds the voter's perceived-state hash; true state is never inserted into the actor view.

## Lifecycle

The engine supports entity creation and exit, office transfer, faction split and merge, and authority transfer. Lifecycle events must preserve referential closure and retain prior identities and history. A person leaving office loses office-derived authority without being deleted or rewritten.

## Fail-closed rules

- Unknown entity kinds, authority scopes, procedure types, action types, references, or lifecycle transitions fail validation.
- A procedure may authorize only its declared scopes.
- A veto is evaluated independently of aggregate approval.
- Direct legacy `authority × intensity` state mutation is excluded from the HWS 3.4 default pipeline.
- Capability packs must declare their own ontology and evidence; `SYNTHETIC_SMOKE_ONLY` profiles cannot support Canonical freezing.

