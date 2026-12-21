# HWS 3.3 realization-integrity qualification

## Closure of the 3.2.1 gap

| Dimension | 3.2.1 partial plan | HWS 3.3 manifest |
|---|---:|---:|
| Registered parameter values bound | 6/77 | 77/77 |
| Model-form domains bound | 1/10 | 10/10 |
| Detailed stochastic processes inventoried | 10 reported, incomplete | 12/12 executable routes |
| ROM-shared process mappings | 2 | 2 |
| Automatic RNG access trace | absent | ROM and Detailed |
| Shared primitive comparison | asserted/absent | address and value hash |
| Scenario identity | source hash only | complete ScenarioID |
| Execution identity | absent | distinct ROM/Detailed ExecutionIDs |
| Actual-row proof | selected index only | deterministic reconstruction |
| Qualification | `NOT_QUALIFIED` | `QUALIFIED` for identity layer |

The process count rose from the earlier inventory because audit found two
additional executable stochastic routes: political-transition outcome choice
and configured contingency hazard. Both now fail closed through the same
registry and gateway.

## Evidence

Release validation constructs a 5,000-sample, 120-month ROM campaign. Its
selected row is rebuilt independently before Detailed execution. ROM and
Detailed preserve the same ScenarioID and RealizationID, all parameter values,
and all model forms while producing different ExecutionIDs. The coupling check
finds 960 shared accesses, no missing or extra addresses, and no primitive-value
mismatches. Detailed event replay passes.

Negative tests delete parameters, invent forms, alter actor identity, tamper
hashes and primitive values, duplicate semantic addresses, substitute initial
state or federates, forge a terminal ROM row, and fail a monthly transaction.
All fail closed; failed transactions leave no RNG trace residue.

## Non-implication

Realization integrity means the same declared world inputs and stochastic
primitives were carried across fidelities. It does not mean their equations are
equivalent. The release's configured 120-month trajectory tolerance fails and
is an open surrogate-accuracy limitation. It does not invalidate the identity
claim and must not be concealed by it.
