# EP-1 Phase 1 Hardening Status

**Project:** 厄尔巴岛世界  
**Current EP:** EP-1 — Historical Evidence Base  
**Phase:** Phase 1 Hardening  
**Status:** PASS  
**Date:** 2026-08-13

## Completed artifacts

- six mandatory JSON Schemas;
- six formal empty instances: source registry, claim ledger, uncertainty registry, entity-identity registry, provenance registry and reality-inheritance review ledger;
- VS-1 Elba 1890 evidence-acquisition plan;
- VS-2 Central European Sovereignty Complex evidence-acquisition plan;
- deterministic validation harness;
- manifest, validation and checksum inventory.

## Checkpoint metrics

| Metric | Value |
|---|---:|
| Source count | 0 |
| Claim count | 0 |
| Entity identity count | 0 |
| Provenance record count | 0 |
| Unresolved conflict count | 0 |
| UNKNOWN record count | 0 |
| Provisional record count | 0 |
| Reality inheritance KEEP / MODIFY / REJECT / UNKNOWN / PENDING | 0 / 0 / 0 / 0 / 0 |
| Canon conflicts | 0 |
| Mandatory schemas | 6 |
| Empty baselines | 6 |
| Acquisition plans | 2 |
| Static content checks | 115 / 115 PASS |
| Final sealed-package checks | 162 / 162 PASS |

Boundary State中既存的OPEN_EVIDENCE和PROVISIONAL_QUANTITATIVE仍保留在上游authority；本表的0表示Phase 1没有把它们复制成新的claim记录。

## Qualification change

EP-1 Historical Evidence Base由SCHEMA_DEFINED进入HARDENED_SCHEMA_AND_EMPTY_BASELINES。该变化只表示六个schema均有正式空实例且静态纪律已强化，不表示已经EVIDENCE_INGESTED、PILOT_QUALIFIED或CAMPAIGN_QUALIFIED。

- VS-1: PLAN_DEFINED / NOT_YET_RUN
- VS-2: PLAN_DEFINED / NOT_YET_RUN
- Europe-1890 Capability Pack: NOT_QUALIFIED
- Canonical Freeze Gate: DISABLED_PENDING_EUROPE_1890_CAPABILITY_PACK

## Static validation

最终检查结果记录于EP1_PHASE1_VALIDATION.json。检查覆盖：

- JSON Schema draft 2020-12；
- baseline instance conformance；
- stable ID contracts；
- six-registry/ledger cross-reference closure；
- source qualification restrictions；
- claim evidence/conflict/uncertainty/provenance requirements；
- model-field mapping默认NOT_MAPPED、上限CANDIDATE、non-binding、EP-7 qualification gate及禁止HWS反向改写historical claim；
- precise source locators及WHOLE_ITEM fail-closed exception；
- UNKNOWN fail-closed semantics；
- eight-question reality-inheritance protocol；
- VS-1/VS-2 scope and anti-contamination controls；
- cross-reference readiness；
- zero-ingestion guard；
- manifest hashes and package checksums。

## Blockers

Phase 1 blocker：无。

以下为后续阶段非阻断设计问题：

1. EP-4/5/6分别冻结exact scalar最低evidence门槛；
2. 小批量pilot后冻结predicate、unit、jurisdiction和archive-locator受控词表；
3. EP-4冻结定量correlation与sampling规则；
4. EP-7冻结CANDIDATE hint到QUALIFIED HWS 3.4.1 mapping的最终contract；EP-1不得提前qualification。

## Governance state

- No bulk evidence ingestion.
- No real source, claim or inheritance review created.
- Phase-2 pilot not started.
- No 1891+ simulation.
- Foundational Canon unchanged.
- HWS 3.4.1 Core unchanged.
- No hard-Canon conflict; CANON ESCALATION REQUIRED not triggered.

## Next gate

EP1 Phase 2 — Small Auditable Pilot Ingestion for VS-1 and VS-2. It remains not started and requires explicit approval after this Hardening PASS. It must retain the source → claim → evidence strength → conflict → uncertainty → provenance → non-binding model-field CANDIDATE hint chain; QUALIFIED mapping remains reserved for EP-7.
