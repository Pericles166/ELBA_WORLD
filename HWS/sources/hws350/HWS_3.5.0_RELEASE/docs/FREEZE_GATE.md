# Canonical Freeze gate

Canonical Freeze is disabled for this candidate. `freeze_certificate` always
raises, including when a structurally complete manifest is supplied.

The HWS 3.5.0 freeze manifest schema and template exist only to preserve a
fail-closed interface and support future governance review. They do not open a
freeze path. A future governance action would have to accept a successor Core,
qualify a specific historical pack, approve its complete evidence set, and
explicitly change the freeze policy in a new controlled release.

Current statuses are:

- HWS 3.5.0: `TECHNICALLY_QUALIFIED_CANDIDATE / PENDING_GOVERNANCE_ACCEPTANCE`
- HWS 3.4.1: `FROZEN AUTHORITATIVE CORE`
- Europe-1890 Pack: `NOT_QUALIFIED / BLOCKED_AT_EP7`
- 1891+: `NOT STARTED`
- Canonical Freeze: `DISABLED`

No test result, release manifest, migration report, acceptance-candidate JSON,
or archive hash constitutes governance acceptance.
