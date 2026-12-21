# EHS SOURCE ECOLOGY CONCEPTUAL MODEL v1.0

## 1. Three domains

### O-domain — Ontic occurrence
What actually happened in Canon. EHS may reference the occurrence identity but may not treat the Canon object as historian evidence.

### T-domain — Trace ecology
What kinds of observers, institutions, record-making routines, public channels or material consequences could leave traces. This domain contains `TRACE_EXPECTATION`, not automatically records.

### E-domain — Historical evidence
Actual surviving/reconstructible traces available under a declared Evidence Horizon. Only E-domain objects may support historian claims.

The firewall is:
`O != T != E`.

## 2. Twelve-stage chain
1. occurrence/state;
2. observability;
3. record or material-trace production;
4. contemporary distortion/classification;
5. transmission/copying;
6. custody and archival bond;
7. preservation/destruction;
8. restriction/secrecy;
9. opening/access;
10. discovery/cataloguing;
11. corroboration and source criticism;
12. evidential/narrative precision ceiling.

A break anywhere may keep a true occurrence historically unavailable.

## 3. Trace expectations are not documents
A baseline rule may state that an army payroll process normally creates administrative traces. It may not invent a “Royal Army Payroll, March 1891” and then cite it.

Permitted transitions from T to E:
- `EXISTING_SOURCE`: an actual source object with provenance exists;
- `INSTITUTIONALLY_ENTAILED_RECORD`: the historical act itself requires a record/publication as part of its qualified procedure, and that entailment is supported;
- `MATERIAL_OR_PUBLIC_TRACE`: an event necessarily leaves externally observable consequences and the reconstruction route is documented;
- `RETROSPECTIVE_RECONSTRUCTION`: later independent traces jointly support an inference.

## 4. Independence is genealogical, not numerical
Ten newspapers copying one government communiqué remain one origin route for the underlying proposition. A later handbook copying the same communiqué is also derivative.

Corroboration therefore counts `origin_route_ids`, not raw document count.

## 5. Dual visibility
Every source may have:
- contemporaneous visibility: who in the historical world could know it then;
- retrospective accessibility: when/how a later historian could access it.

A secret diplomatic dispatch can be institutionally known in 1891, publicly unknown in 1891, and historically accessible decades later.

## 6. Silence
`No record found` is not equivalent to `did not happen`.

Negative evidence is admissible only when the historian can justify:
- the source/record system was expected to observe the event class;
- recording was required or strongly routine;
- the relevant record set survives sufficiently;
- the relevant horizon permits access;
- the search/catalogue coverage is adequate;
- the event would have been salient/in-scope for that record system;
- no known alternative path explains the silence.

Even then the conclusion is presumptive, not metaphysical certainty.

## 7. Precision
A source can be exact about its own text and still be imprecise about social reality. EHS therefore stores:
- record precision;
- referent precision;
- inference precision;
- narrative precision.
