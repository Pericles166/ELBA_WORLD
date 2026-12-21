# HWS 3.5 Temporal Substrate and Deadline Semantics

## Existing substrate

HWS 3.4.1 advances structural dynamics at month boundaries.  Its state and
transition log already carry absolute calendar labels, and every transition is
an executable, hash-chained patch.  Checkpoints store the complete state and
event log.

## Additive exact-deadline layer

HWS 3.5 retains monthly structural integration.  It adds absolute deadline
records to agency state.  Before a Core tick commits the next month boundary,
all pending deadlines in the crossed interval are processed in chronological
order as separate Core transitions at their exact timestamps.  A 30-day term
is calculated by calendar-day addition; it is never converted into a nominal
month.

The historical `T24:00:00` month-end label is normalized internally to the
following day's `T00:00:00` for arithmetic.  New deadlines use canonical
`YYYY-MM-DDTHH:MM:SS` labels.

## Deterministic order

Deadline ordering is `(effective timestamp, deadline_id)`.  At an identical
timestamp, temporary authorization expiry is processed before any procedure
federate in the newly opened month.  The legal rule is therefore
`EXPIRY_BEFORE_RATIFICATION_AT_EQUAL_INSTANT`; ratification must occur strictly
before the deadline.

## Replay and checkpoints

Pending deadlines, temporary authorization state, causal dependencies and
lifecycle history are ordinary state.  They are therefore covered by state
hashes, executable event patches, replay, checkpoint payload hashes and direct
restore validation.  No hidden wall-clock scheduler participates.

## Architecture conclusion

Exact day deadlines can be layered on the present event/calendar substrate.
No daily conversion of economic, demographic, military or political
federates, and no global time-architecture rewrite, is required.

