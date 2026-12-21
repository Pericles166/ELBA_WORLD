# HWS 3.4 professional adapter contract

Every specialist kernel declares an adapter identifier, domain, version, input paths, output paths, permitted semantic event types, conservation rules, input and output schema hashes, validation-artifact hash, and qualification status.

The host projects only the declared input subtrees into the adapter call; the
adapter never receives the complete host state. It then validates availability,
contract hashes, output-path containment, event types, causal sources, finite
JSON values, and declared conservation diagnostics before accepting a result.
Wildcards match one concrete path segment and cannot cross subtree levels.
Adapters cannot patch the canonical anchor, realization identity,
institutional authority, or undeclared domains. A specialist result is
evidence-bearing input to the unified state machine; it is not an independent
Canonical decision.

Campaign qualification must separately establish that each required adapter version and validation artifact matches the capability pack and execution manifest.
