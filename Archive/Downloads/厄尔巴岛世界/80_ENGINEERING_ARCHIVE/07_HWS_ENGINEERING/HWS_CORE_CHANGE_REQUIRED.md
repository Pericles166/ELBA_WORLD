# HWS CORE CHANGE REQUIRED

EP-7 cannot faithfully qualify the author-locked GER_CONF procedure graph against HWS 3.4.1. The author requires conjunctive weighted-vote and member-state-count thresholds, action-dependent affected-member consent, and a temporary emergency order that expires unless separately ratified.

HWS 3.4.1 evaluates only weighted quorum, weighted approval among participating offices and a static veto list. A month-zero static probe demonstrates a false authorization: two of four members carrying 70% of vote weight pass HWS's two-thirds weighted rule while failing the required two-thirds member-count rule. Adding a member_count_threshold field has no effect because the evaluator never reads it.

The specialist adapter boundary cannot solve this: it accepts only structural/actors inputs, emits only structural outputs, and protects agency. No HWS Core file was modified, no approximation was qualified, no 1891+ simulation ran, and the Canonical Freeze Gate remains disabled.

The minimal change contract is recorded in HWS_CORE_COMPATIBILITY_AUDIT.json. Program execution must resume only against an author/governance-approved HWS Core version implementing and testing those semantics.
