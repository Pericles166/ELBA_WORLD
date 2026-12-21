# HWS 3.5.0 architecture

## Layers

1. **Identity and input** bind anchor, scenario, parameter, model-form,
   realization, execution, and RNG identities.
2. **Agency** separates persons, offices, institutions, members, factions, and
   organizations; proposals cannot mutate structural state directly.
3. **Procedure** evaluates an explicitly versioned legacy or compound contract
   and emits a causal decision report.
4. **Lifecycle** creates, ratifies, or expires temporary authorization records
   and binds each deadline to its source proposal and target authorization.
5. **Core** stages monthly federates transactionally and inserts crossed exact
   deadlines before the monthly boundary transition.
6. **Event sourcing** commits executable patches, hash-chain links, semantic
   events, contribution records, and RNG access traces.
7. **Audit and packaging** validate invariants, replay, schemas, complete file
   inventory, installed artifacts, and deterministic archives.

## Procedure data flow

A proposal binds its action, proposer, office, procedure, perceived state, and
causal ID. Ballots bind person and office identities. Compound evaluation first
resolves offices to stable members, rejects conflicts, calculates exact weight
and count ratios, evaluates every threshold clause, resolves affected members,
and requires their affirmative consents. Only an authorized proposal reaches
the action executor.

## Temporal data flow

Monthly ticks calculate the next structural boundary. Pending deadlines in the
open-closed interval `(current_time, next_boundary]` are sorted by exact instant
and stable deadline ID. Each is committed as an `AUTHORIZATION_DEADLINE` event
before `TICK_OPEN`. This ordering makes equal-instant expiry precede a
ratification proposal evaluated at the boundary.

## Compatibility boundary

Existing 3.4.1 procedure behavior remains available only as the explicit legacy
mode. State migration updates schema identity and adds lifecycle containers but
starts a new execution identity. Old event traces and binary checkpoints are
not imported or represented as 3.5-native evidence.
