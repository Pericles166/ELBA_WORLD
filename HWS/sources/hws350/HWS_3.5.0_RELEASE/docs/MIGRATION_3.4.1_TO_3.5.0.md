# Migration from HWS 3.4.1 to 3.5.0

`hws32 migrate341` performs a deterministic state-document migration. It
requires `schema_version = HWS-STATE-3.4` and `model_version = 3.4.1`.

The migration:

- changes the state and agency schema identities to HWS 3.5;
- marks every unambiguous existing procedure `HWS34-LEGACY-1`;
- rejects pre-3.5 procedures containing ambiguous compound-extension fields;
- creates member, protected-target, temporary-authorization, deadline, and
  lifecycle containers;
- adds the ratification action contract;
- records the source hash and compatibility boundary;
- assigns a new migration-derived realization ID;
- validates the resulting 3.5 state.

The migration does not import or claim binary checkpoint compatibility, event
trace compatibility, Canonical status, governance acceptance, or a valid 3.5
realization manifest. Start a new identified 3.5 execution after migration.

```bash
hws32 migrate341 \
  --state hws341-state.json \
  --output hws350-state.json \
  --report migration-report.json
```
