# EUROPE_1890_ROADMAP_v2.0

**Project:** 厄尔巴岛世界  
**Program:** Europe-1890 Capability Pack  
**Version:** 2.0  
**Status:** `ACTIVE PROGRAM ROADMAP`  
**Date:** 2026-08-13  
**Supersedes:** legacy `EUROPE_1890_ROADMAP` planning baseline  
**Upstream authority:** `FOUNDATIONAL_CANON_1890_BOUNDARY_STATE_v1.0`  
**HWS target:** `HWS 3.4.1`

---

# 0. Program Purpose

Europe-1890 Capability Pack的目标不是制作一份静态`1890.json`，而是为HWS 3.4.1提供一套：

- 历史证据可追溯；
- Canon边界不可被静默改写；
- UNKNOWN与不确定性可保持；
- actor / office / institution / authority可执行；
- 外交承诺与perceived state可表示；
- 财政、工业、军力、铁路、港口和补给可约束；
- 可回放、可审计、可版本化；
- 可在HWS中运行而不制造伪精确性的

正式历史能力release package。

Pack只有在EP-10通过以后才具有campaign qualification。

---

# 1. Roadmap v2的核心修正

旧roadmap使用`German Empire 1890`作为首选vertical slice，并以现实Kaiser / Reichskanzler / Reichstag / Bundesrat / Prussian dominance结构为默认压力测试对象；它还使用`German–Austro-Hungarian`作为跨国关系示例。

这些模板与已冻结Foundational Canon不兼容。

Roadmap v2正式采用：

- `PRU` — 普鲁士王国；
- `AUT` — 奥地利帝国；
- `GER_CONF` — 1867后奥地利主导的重组德意志邦联体系；
- `RHE_SYS` — 法国强烈影响下、脱离普鲁士的莱茵—鲁尔政治体系；
- `BAV / SAX / WUR / HAN`等继续存在的德意志成员国家。

`German Empire 1890`与现实`Austria-Hungary 1890`仅作为INVALID_TEMPLATE测试样本，用于确保schema和import pipeline会fail closed。

---

# 2. Scope Model

## 2.1 Tier A — Full Europe Capability Scope

EP-10正式release要求对欧洲核心政治—军事体系具备完整capability，至少覆盖：

- ELB
- FRA_2E
- GBR
- RUS
- AUT
- PRU
- GER_CONF
- RHE_SYS
- BAV / SAX / WUR / HAN及最终证据确认的德意志成员国
- ITA_CONF
- SAV_ITA
- MUR_SOUTH
- PAP
- ESP
- OTT
- Belgium / Netherlands / Switzerland / Portugal
- Scandinavian states
- Serbia / Romania / Bulgaria及其他经1890 evidence确认的巴尔干actor

最终名单由EP-1/EP-2通过claim-ledger与territorial validation冻结。

## 2.2 Tier B — Mandatory External Boundary Actors

由于Foundational Canon已经改变大西洋与地中海环境，下列actor即使不在Europe full-capability scope，也必须拥有足够的external-boundary representation：

- USA
- CSA
- MEX_EMP
- BRA_TRANS
- EGY
- MAH_SDN
- GBR_CAN

它们至少需要：
- sovereign/status identity；
- 主要外交关系；
- 贸易/金融接口；
- 军事与海运影响的最低可信能力；
- uncertainty；
- prohibition against using post-1890 legacy trajectories.

Tier B不得被误称为“完整全球Capability Pack”。

---

# 3. Vertical-Slice Strategy

Roadmap v2采用“双vertical-slice”而非单一现实德国模板。

## VS-1 — Elba 1890 End-to-End Reference Slice

目的：建立一条从Canon → Evidence → Ontology → Quantitative → Military/Spatial → HWS Adapter → Audit的完整、可控、规模较小的reference chain。

必须覆盖：
- Napoleon II；
- 1890 Crown / government / representative institutions；
- permanent armed neutrality；
- 1868 guarantee；
- territory / ports / forts；
- population；
- mining / ports / shipping；
- army / reserve / coast defense / maritime patrol；
- 1889—1890 mobilization；
- neutrality enforcement authority；
- France / Italian-system diplomatic interfaces。

VS-1的价值在于可精确检验“不把UNKNOWN补齐”“不把1892制度倒灌1890”“不把1918装备倒灌1890”。

## VS-2 — Central European Sovereignty Complex

目的：压力测试HWS 3.4.1 Historical Agency在多层主权、confederal authority、foreign influence和跨境军经系统下的表现。

核心actor：
- AUT
- PRU
- GER_CONF
- RHE_SYS
- FRA_2E influence edge
- BAV / SAX / WUR / HAN

必须压力测试：
- sovereign actor ≠ confederal institution；
- office与institution分离；
- federal/confederal authority；
- military command权与国家主权不自动重合；
- fiscal/rail/customs权限；
- treaty/guarantee provenance；
- French influence ≠ French sovereignty；
- Austrian leadership ≠ automatic direct control；
- Prussian revisionism不得从1891 legacy倒推；
- perceived state与actual state分离。

VS-2通过后，才允许把同一schema扩展至完整欧洲。

---

# 4. Program Work Packages

## EP-0 — Architecture & Qualification Specification
冻结scope、evidence semantics、schemas、qualification matrix、release gates、Canon interface、HWS interface和vertical-slice strategy。

**Deliverable:** `EUROPE_1890_EP0_ARCHITECTURE_QUALIFICATION_v1.0`

## EP-1 — Historical Evidence Base
建立source registry、claim ledger、provenance graph、evidence strength、conflict resolution、uncertainty、reality-inheritance validation。

**核心原则：**
`source → claim → evidence strength → conflict → uncertainty → model field`

禁止从“现实1890一般知识”直接跳到model state。

## EP-2 — Political / Institutional Ontology
建立actor、person、office、institution、faction、organization、authority edge、succession、appointment、legislative/fiscal/military/diplomatic competencies。

优先解决Boundary State的OPEN_EVIDENCE：
- Elba 1890 institutions；
- German confederal structure；
- Austrian-Hungarian authority allocation；
- Italian Confederation；
- Spain post-war settlement。

## EP-3 — Diplomatic System
建立treaty、guarantee、commitment、visibility、credibility、ratification、duration、termination、crisis、perceived state。

必须区分：
- legal treaty；
- political understanding；
- guarantee；
- influence；
- protectorate；
- suzerainty；
- alliance；
- neutrality obligation。

## EP-4 — Economic / Fiscal / Industrial
人口、税收、预算、债务、贸易、货币、银行、工业、资源、船运、国家财政能力。

所有精确值必须带source与uncertainty。旧HWS重建值只能以candidate身份进入。

## EP-5 — Military Capability
军队、海军、动员、编制、装备、训练、储备、指挥、补充、后勤、军事预算、战备状态。

严格使用“战区”作为theater/theatre军事译名。

## EP-6 — Spatial / Operational
GIS/topology、边界、铁路、道路、港口、海峡、距离、capacity、supply、deployment、mobilization time、战区与作战空间。

地图状态必须满足Boundary State hard territorial constraints。

## EP-7 — HWS 3.4.1 Integration
将pack映射至HWS 3.4.1 actor/institution/authority/action/treaty/crisis/federate/adapters。

所有adapter必须fail closed：
- UNKNOWN不能变默认零；
- interval不能变无标签scalar；
- source provenance不能由adapter自报；
- Canon hard state不能由simulation initialization改写。

## EP-8 — Historical Calibration / Day-0 Consistency
跨域守恒：
- 人口↔兵员；
- 财政↔军费/债务；
- 工业↔装备/铁路；
- 港口↔海军/贸易；
- 铁路↔动员；
- territory↔population/resources；
- institution authority↔actual executable actions。

进行historical plausibility与internal-consistency calibration，不以“拟合现实1891—1914”为目标。

## EP-9 — Red-Team & Independent Audit
攻击：
- provenance injection；
- reality-inheritance contamination；
- post-1890 leakage；
- UNKNOWN bypass；
- interval collapse；
- actor identity confusion；
- influence→sovereignty upgrade；
- institution→actor conflation；
- adapter conservation；
- treaty/crisis authorization；
- checkpoint/replay；
- cross-environment reproducibility。

Replit只作为secondary red-team node，不具有release authority。

## EP-10 — Release Gate
只有全部mandatory qualification满足后，发布Europe-1890 Capability Pack正式release。

Release成功以前：
`Canonical Freeze Gate = DISABLED`

---

# 5. Qualification Sequence

每个domain都必须经历：

```text
NOT_BUILT
→ SCHEMA_DEFINED
→ EVIDENCE_INGESTED
→ PROVENANCE_VALIDATED
→ UNCERTAINTY_VALIDATED
→ CANON_CONSISTENT
→ HWS_INTEGRATED
→ TESTED
→ AUDITED
→ QUALIFIED
```

不得跳级。

整体Pack qualification采用fail-closed：
任何mandatory domain未到`QUALIFIED`，Pack整体=`NOT_QUALIFIED`。

---

# 6. Evidence Priority

优先级不是“越精确越好”，而是“越可证明越好”。

推荐source hierarchy：

1. contemporaneous primary official sources；
2. contemporary statistical/administrative publications；
3. archival/critical primary editions；
4. high-quality modern scholarly monographs/articles；
5. specialist reference works；
6. legacy Elba project files（只作为Canon/provenance或candidate reconstruction，不代替现实史证据）；
7. unsourced web summaries / model memory：不得直接写入qualified dataset。

对于alternate-history diverged institutions，现实史source用于：
- physical/geographic anchors；
- pre-divergence institutional inheritance；
- feasible administrative/military/economic ranges；
- counterfactual constraint analysis。

它不能自动证明架空制度的具体结果。

---

# 7. Release Artifacts Target

最终Europe-1890 release至少包含：

```text
VERSION
MANIFEST
CHANGELOG
QUALIFICATION.json

schemas/
registries/
  sources/
  claims/
  actors/
  persons/
  offices/
  institutions/
  authority/
  treaties/
  relations/
  territory/
datasets/
  demographic/
  fiscal/
  economic/
  industrial/
  military/
  rail/
  ports/
  supply/
uncertainty/
provenance/
mappings/
adapters/
tests/
audit/
docs/
```

所有文件必须进入manifest并可重建/校验。

---

# 8. Program Gates

## Gate A — EP-0 Architecture Gate
必须通过：
- scope冻结；
- source/claim/evidence schema；
- uncertainty semantics；
- Canon precedence；
- reality-inheritance protocol；
- qualification matrix；
- VS-1 / VS-2定义；
- prohibited-template tests。

## Gate B — Evidence / Ontology Gate
EP-1—EP-3通过，关键actor和authority图具备证据链。

## Gate C — Capability Data Gate
EP-4—EP-6通过，经济/军事/空间数据满足守恒与不确定性规则。

## Gate D — Integration Gate
EP-7通过，不允许adapter静默改变Canon/uncertainty。

## Gate E — Calibration Gate
EP-8通过Day-0跨域一致性与合理性。

## Gate F — Independent Audit Gate
EP-9通过。

## Gate G — Release Gate
EP-10发布，才允许准备1891 Day-1 Canonical campaign。

---

# 9. Immediate Next Step

Roadmap v2生效后，执行：

> `EP-0 — Architecture & Qualification Specification`

EP-0完成并验证之前，不进行EP-1批量数据建设，也不进行1891+ simulation。
