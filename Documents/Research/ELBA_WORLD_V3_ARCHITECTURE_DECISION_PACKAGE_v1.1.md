# ELBA WORLD V3 Architecture Decision Package

**文件名：** `ELBA_WORLD_V3_ARCHITECTURE_DECISION_PACKAGE_v1.1.md`  
**版本：** 1.1  
**生成日期：** 2026-08-24  
**角色：** ELBA WORLD V3 Architecture Decision Package Revision Editor  
**文档性质：** Governance Decision Draft  
**状态：** `DRAFT — PROJECT AUTHOR DECISION REQUIRED`  
**权威效力：** `NONE UNTIL EXPLICITLY APPROVED BY SCOPE-CORRECT AUTHORITY`

> **权威与停止线**  
> 本文件不是 Canon，不是 Architecture Final Specification，不是 Implementation Plan、Migration Plan 或 Code Design。它不批准任何 DEC，不改变 Foundational Canon、Simulation Frontier、Actual Realization、Canon、HWS、EHS、Capability、控制平面或资格状态，也不授权任何执行、修复、迁移、重资格化或工程修改。本文中的全部方案、偏好、候选定义、候选不变量和决策顺序均无权威效力，除非由作用域正确的权威在独立、可追溯的决定中明确批准。

> **修订关系**  
> 本文件是对 `ELBA_WORLD_V3_ARCHITECTURE_DECISION_PACKAGE_v1.0.md` 的结构性后继草案，不覆盖、不撤销也不重写 v1.0。它依据 `ELBA_WORLD_V3_ARCHITECTURE_DECISION_PACKAGE_v1.1_REVIEW.md` 响应第二轮独立审查。审查意见被视为 **Review Finding**，不是批准决定。

---

# 0. Evidence and Revision Discipline

## 0.1 Five Non-interchangeable Statement Classes

| 标签 | 类别 | 本文件中的含义 | 明确禁止的推论 |
|---|---|---|---|
| **[Existing Project Evidence]** | 既有项目证据 | 上游文件中记录的 Design Intent、Governance Truth、Runtime Reality 或证据化 review finding；引用时保留其原始时间和作用域 | Design Intent 不推出批准；Runtime Reality 不推出合法性；文件存在不推出现行权威；旧快照不覆盖后续作用域正确的状态 |
| **[Academic / Methodological Foundation]** | 学术／方法论基础 | EFR 中标为 `[E]` 的学界基线、`[D]` 的争议及文献综合 | 不推出 ELBA 已采用某理论；不推出工程要求或现有能力 |
| **[Review Finding]** | 审查发现 | Baseline、Independent Architecture Review 或 v1.1 Review 对证据差距、结构缺陷、风险与决策遗漏的判断 | 不推出修复方案、批准状态、Canon 变化或实现授权 |
| **[ELBA Proposed Decision]** | ELBA 待批决策提案 | 本草案为后续适格权威审议而形成的候选架构约束 | 不得写成 Existing Evidence、Approved Decision 或已实现能力 |
| **[Open Question]** | 未决问题 | 输入证据不能关闭、必须由 Project Author 或其他作用域正确权威决定的问题 | 不得以默认值、工程便利、现有组件形状或 Revision Editor 判断替代裁决 |

Baseline 的 A/B/C/D 分类继续保留：A = Design Intent，B = Governance Truth，C = Runtime Reality，D = Review Finding。本文件的 `[Existing Project Evidence]` 不把四类压平；引用时应结合原文件中的分类理解。

EFR 的 `[P｜ELBA 提案]` 只构成方法论候选输入。本文件不会仅因某项内容出现在 EFR 中，就把它升级为 V3 architecture principle、qualification criterion 或不可豁免要求。

## 0.2 Closed Input Set and Identity

本文件只使用下列输入，不以聊天记忆补充项目事实，也不重新进行外部学术检索。

| Evidence Key | 文件 | SHA-256 | 用途 |
|---|---|---|---|
| **V10** | `ELBA_WORLD_V3_ARCHITECTURE_DECISION_PACKAGE_v1.0.md` | `9b7e62b59e966f1549b264596b449d546f6202038c897603cb99159c1370b99a` | 被修订的原始决策草案 |
| **IRB** | `ELBA_WORLD_V3_ARCHITECTURE_DECISION_PACKAGE_v1.1_REVIEW.md` | `6aca819f09f3bfa8d5cf2b2e4819141fe08da1252b819bff2d4d888adba300e2` | 第二轮独立决策覆盖、层级与一致性审查 |
| **EFR** | `ELBA_WORLD_V3_EPISTEMOLOGICAL_FOUNDATION_REVIEW_v1.0.md` | `06700d5fb93ec8425bb8403157863cb1b7002daf6bb4ea2d244afca204d20efa` | 学术／方法论基础及 ELBA 方法论提案 |
| **BC-IDX** | `BASELINE_CONSOLIDATION_INDEX.json` | `45ab1fab25309c4cb698d6e3b7a2146f2daac84243ff4173e982c87e644e074f` | Baseline 输入、输出、哈希、版本、时钟与汇总索引 |
| **BC-00** | `00_EXECUTIVE_SUMMARY.md` | `2d0ee898bff8d02170a3fb71b5f302ce222d9203a8697fcbfbb027320ca088f4` | Phase 2 总结与十层架构 |
| **BC-01** | `01_CURRENT_ARCHITECTURE_BASELINE.md` | `a242cc1879264fe988a97770d5b1b3b338136d0e5b5d1e12cdca9d3aaefaadb4` | 当前架构、组件、时钟与不变量基线 |
| **BC-02** | `02_AUTHORITY_AND_STATE_MODEL.md` | `6b7577a7bc4e03a33f92585c52f4c03eaa0a1ef59f6057425227a719f1a0738a` | 权威、状态、快照、Actual、Freeze、Canon 与生命周期 |
| **BC-03** | `03_HWS_ARCHITECTURE_ASSESSMENT.md` | `b93df0f5eb4389a51c68119474c2714d47d599322543c8708c29def401efd256` | HWS、Capability、平台、控制平面与资格漂移 |
| **BC-04** | `04_EHS_ARCHITECTURE_ASSESSMENT.md` | `2bfd5c5bc33348fdd4a86c620994120569108e504666808cd31cdf1a8ae1ed6c` | EHS 10A–10L、O/E/A/N、Source Ecology 与现有实施范围 |
| **BC-05** | `05_WORLD_MODEL_AND_RESOLUTION_ASSESSMENT.md` | `2acf53742960c1a9a98db7f4817ecf11a4efaa060f2067cc919907233a75fd38` | 当前世界范围、实体、分辨率与因果边界 |
| **BC-06** | `06_FINDINGS_REGISTER.md` | `cf4083286c961099f132941d3af7c18ebef3ba7e05055da960f30afecdd9a375` | Phase 2 正式 findings register |
| **BC-07** | `07_OPEN_ARCHITECTURE_DECISIONS.md` | `19977da37695134760f5040ea7f3d48713d7ed89943006b819fb744281da065c` | 23 项开放架构决策 docket |
| **BC-08** | `08_RECOMMENDED_REVIEW_AGENDA.md` | `4c19029ebb71f1fd6d77c3381c91802ad2522205c2d2630265e49d4b5625ca78` | 证据优先的治理审议顺序与停止条件 |
| **IAR-S** | `INDEPENDENT_REVIEW_SUMMARY.md` | `25f3a5721d370a88cac9d18ca1610b3b5a45146adcc9a4cc2b287bcaa4e8d92b` | Independent Review 总结与 readiness disposition |
| **IAR-G** | `CAPABILITY_GAP_FINDINGS.md` | `a2a0043b0888608edfef375aa9da6d562e8af3b5759a79cd79e2166cb2ba2000` | Global causal、actor、EHS、governance capability gaps |
| **IAR-R** | `ARCHITECTURE_RISKS.md` | `429e42024004cd1736fca5b24d7c4e7fc31d17adab9e7228a86e9fbea978c6c4` | 架构风险与跨边界失效路径 |
| **IAR-D** | `RECOMMENDED_DECISIONS.md` | `4077c0754b2755e9c7416cf35e6ea39ec101f46a45d4f8e2f5719515c72e62df` | 必须作出的架构／治理决策，不预选结果 |

Baseline 九份 Markdown 的哈希已经按 `BC-IDX` 逐项核对一致。Independent Review 四份文件没有由本草案重新授予权威；其文件身份仅用于固定本次修订输入。

## 0.3 Temporal and Claim Rule

**[Existing Project Evidence]** Baseline 的证据截止时点为 2026-08-21。它当时记录：Actual execution frontier 至 1891-08、local Canon frontier 至 1891-02、EHS research frontier 以 February Canon 为边界、March–August tranche 为 terminal pass 且等待治理审查。（BC-00 §§3–4；BC-01 §8；BC-02 §§4–6）

这些是该证据截止点的作用域事实。本文件不把它们更新为 2026-08-24 的“全项目当前状态”，也不据此授予或否定任何后来状态。

---

# 1. Executive Summary

## 1.1 Revision Outcome

**[Existing Project Evidence]** Phase 2 将 ELBA WORLD 记录为十层架构：Foundational Canon、Evidence/Provenance、World Capability、HWS Core、Actual Realization、Formal Execution/Trace、Qualified Execution Platform、Local Control Plane、Canon Governance、EHS/Historical Product。既有边界明确要求 HWS 与 Capability 分离、Actual output 不自动成为 Canon、控制平面不成为第二个 HWS、EHS 位于下游且不改写 HWS，以及多种状态时钟保持独立。（BC-00 §3；BC-01 §§4–5）

**[Existing Project Evidence]** Independent Architecture Review 认为当前系统是强区域性、可审计、可重放并具有良好档案／治理分层的基础；但输入证据不支持三项现有能力宣称：Global historical causal model、endogenously evolving historical-agent model、operational AI Agent historiography system。（IAR-S §§2–6；IAR-G §7）

**[Review Finding]** v1.0 正确识别 Historical World、Global Scope、Dynamic Actor 与 EHS/AI 四个问题域，但在 research objective、qualification framework、1814/1891 边界、resolution governance、跨层 pipeline 及 V3 subject/authority 尚未独立决定前，过早偏好 Option B；其多个 Option 表还混合了 coverage、boundary treatment、topology、resolution、function 与 autonomy 等不同决策轴。（IRB §§1–4, 8）

**[ELBA Proposed Decision]** v1.1 因此不做简单润色，而采用以下结构性修订：

1. 保留 DEC-V3-001 至 DEC-V3-004 的问题域，但分离其内部决策轴；
2. 新增 DEC-V3-005 Qualification Framework、DEC-V3-006 Research Objective / Historical Question Framework、DEC-V3-007 Foundational Canon / Simulation Frontier Boundary；
3. 建立 `META-V3-001` V3 Subject / Version / Trust / Authority；
4. 将 Resolution Governance 独立为 `DEC-V3-008`；
5. 将跨层 pipeline/provenance 独立为 `DEC-V3-009`；
6. 把 v1.0 的 Option B 结论全部降级为 `CONDITIONAL PREFERENCE`，并列出依赖；
7. 将 V3-P01 至 V3-P12 改为有 owner DEC 的 candidate invariants，不让 EFR `[P]` 自动变成架构法；
8. 将 qualification 的共同语义置于横切治理层，但把具体 profiles 的关闭放在其 subject/criteria 决定之后。

## 1.2 Decision Package Disposition

| Record | 本草案处理 | 当前状态 |
|---|---|---|
| `META-V3-001` | 新增：V3 subject/version/trust/authority | `PROPOSED — AUTHOR DECISION REQUIRED` |
| `DEC-V3-006` | 新增：研究目标、问题、模式与知识目标 | `PROPOSED — AUTHOR DECISION REQUIRED` |
| `DEC-V3-007` | 新增：Foundational Canon / Simulation Frontier 宪制边界 | `PROPOSED — AUTHOR DECISION REQUIRED` |
| `DEC-V3-001` | 保留并去除 qualification 自授；分开 world process 与 interpretation | `RESTRUCTURED PROPOSAL` |
| `DEC-V3-002` | 保留并分离 coverage、boundary treatment、topology；移出 resolution | `RESTRUCTURED PROPOSAL` |
| `DEC-V3-008` | 新增：八维 Resolution Governance | `PROPOSED — AUTHOR DECISION REQUIRED` |
| `DEC-V3-003` | 保留并分离 agency attribution、decomposition、evolution、identity lifecycle | `RESTRUCTURED PROPOSAL` |
| `DEC-V3-009` | 新增：Simulation–Observation–Canon–Historiography interface/provenance | `PROPOSED — AUTHOR DECISION REQUIRED` |
| `DEC-V3-004` | 保留并分离 EHS function、AI autonomy、authority、assurance | `RESTRUCTURED PROPOSAL` |
| `DEC-V3-005` | 新增：五类非传递 qualification 与 claim map | `PROPOSED — AUTHOR DECISION REQUIRED` |

不存在任何 `APPROVED` 记录。

---

# 2. Review Disposition and IRB Response Register

“响应”仅表示 v1.1 草案已在文档结构中处理审查意见；不表示 Project Author 或其他权威已经关闭该 finding。

| Finding ID | v1.1 Editorial Response | Residual Governance State |
|---|---|---|
| **IRB-V1-001** | 新增 DEC-V3-006；002/003/004 的偏好均显式依赖研究目标 | `EDITORIALLY RESPONDED — PRIMARY OBJECT OPEN` |
| **IRB-V1-002** | 新增 DEC-V3-005；定义五类 qualification、非传递性、有效期、撤销与 claim permissions | `EDITORIALLY RESPONDED — FRAMEWORK/PROFILES UNAPPROVED` |
| **IRB-V1-003** | 新增 DEC-V3-007，覆盖 exact cut、inheritance、UNKNOWN、future leakage、Actual/Canon 与 correction/branch identity | `EDITORIALLY RESPONDED — BOUNDARY CONTRACT UNAPPROVED` |
| **IRB-V1-004** | 所有可组合选择改写为 decision-axis matrix；不再伪装成 A/B/C 单选 | `EDITORIALLY RESPONDED` |
| **IRB-V1-005** | v1.0 的 Option B 均降为 `CONDITIONAL PREFERENCE` 并写明 Depends On | `EDITORIALLY RESPONDED — NO OPTION SELECTED` |
| **IRB-V1-006** | 001 只定义 world；009 管 pipeline；004 管 EHS/AI；005 管 qualification，打断互相自证 | `EDITORIALLY RESPONDED — DEPENDENT DECISIONS OPEN` |
| **IRB-V1-007** | 新增独立 DEC-V3-009 与 admissibility/provenance/clock/feedback boundaries | `EDITORIALLY RESPONDED — PIPELINE UNAPPROVED` |
| **IRB-V1-008** | GOV-V3-001 提升为 `META-V3-001` | `EDITORIALLY RESPONDED — META DECISION OPEN` |
| **IRB-V1-009** | Resolution Governance 从 002 拆为独立 DEC-V3-008 | `EDITORIALLY RESPONDED — RESOLUTION POLICY OPEN` |
| **IRB-V1-010** | EFR `[P]` 仅作为 proposal input；V3-P01–P12 改为 owner-bound candidate invariants | `EDITORIALLY RESPONDED — NO PRINCIPLE APPROVED` |
| **IRB-V1-011** | 每个 record 增加 level、axis、subject、dependencies、claims、qualification、reversibility、closure evidence 与 authority separation | `EDITORIALLY RESPONDED` |
| **IRB-V1-012** | DEC-V3-004/005 将独立性定义为 trust-domain、身份、输入、权限、provenance、dissent 与问责的组合；“human sign-off”不视为充分条件 | `EDITORIALLY RESPONDED — ASSURANCE STANDARD OPEN` |
| **IRB-V1-013** | 现有 Europe scope 只作 evidence；DEC-V3-002 禁止将其固化为永久 core，core 选择必须由 research question 与 materiality 支持 | `EDITORIALLY RESPONDED — CORE SELECTION OPEN` |

---

# 3. Decision Framework

## 3.1 Required Decision Record

本文件中的每个 DEC 和 META record 必须包含以下字段；字段存在不表示内容已获批准。

| Field | Required Meaning |
|---|---|
| **Decision ID** | 稳定标识；数字不代表逻辑顺序 |
| **Decision Level** | Mission/constitutional、world-model、interface、historiography 或 qualification/governance 层 |
| **Question** | 必须由治理关闭的问题，不得偷换为实现方式 |
| **Subject Identity** | 决策实际约束的 architecture/world/model/system/product subject |
| **Decision Axis** | 每个 options set 比较的同一维度；可组合时使用 matrix |
| **Depends On** | 逻辑前置；未关闭时 recommendation 只能是 conditional |
| **Blocks** | 本 DEC 未关闭时不能最终关闭的下游事项 |
| **Existing Evidence** | 作用域正确的上游事实及引用 |
| **Academic / Methodological Foundation** | EFR `[E]/[D]` 与 `[P]` 的明确区分 |
| **Options / Option Matrix** | 同轴、互斥或明确可组合的候选方向 |
| **Conditional Recommendation** | Revision Editor 的条件性偏好；不得写成选择或批准 |
| **Consequences** | 收益、成本、被禁止的推论及残余风险 |
| **Claim Impact** | 该决定会允许、限制或仍禁止哪些主张 |
| **Qualification Impact** | 需要或产生何种 qualification profile；不自授 PASS |
| **Reversibility / Supersession** | 改变决定时的下游影响、重新审查与身份后果 |
| **Evidence Needed to Close** | 作者／治理决定前需要的证据与明确选择 |
| **Authority Separation** | criteria、decision、assessment、status、revocation 与 Canon 权限的分离 |
| **Open Questions** | 仍未关闭的事项 |
| **Status** | 本草案中不高于 `PROPOSED` / `AUTHOR_DECISION_REQUIRED` |

## 3.2 Status Vocabulary

| Status | Meaning |
|---|---|
| `PROPOSED` | 已形成可审议文本，无权威效力 |
| `CONDITIONAL PREFERENCE` | 仅在明确 dependencies 与条件成立时的编辑性偏好；不是 option selection |
| `AUTHOR DECISION REQUIRED` | 必须由 Project Author 或其他 scope-correct authority 关闭 |
| `DEFERRED PENDING EVIDENCE` | 证据不足，不能以默认值关闭 |
| `NOT ASSESSED` | 未执行相应 qualification 或 review |
| `APPROVED` / `REJECTED` / `SUPERSEDED` | 仅可由独立的作用域正确权威记录；本文件不授予这些状态 |

## 3.3 Decision Hierarchy and Dependency Map

Numeric DEC ID 不表示逻辑顺序。建议审议依赖如下；它不是实现流程。

```mermaid
flowchart TD
    M["META-V3-001: V3 subject / authority"]
    R["DEC-V3-006: Research objective"]
    B["DEC-V3-007: Canon / frontier"]
    W["DEC-V3-001: Historical world"]
    S["DEC-V3-002: Scope / closure"]
    G["DEC-V3-008: Resolution"]
    A["DEC-V3-003: Actor architecture"]
    X["DEC-V3-009: Cross-layer pipeline"]
    E["DEC-V3-004: EHS / AI"]
    Q["DEC-V3-005: Qualification profiles"]

    M --> R
    M --> B
    R --> W
    B --> W
    W --> S
    R --> S
    W --> G
    R --> G
    S --> A
    G --> A
    B --> A
    A --> X
    W --> X
    B --> X
    X --> E
    R --> E
    S --> Q
    G --> Q
    A --> Q
    E --> Q
```

**[ELBA Proposed Decision]** DEC-V3-005 的 common semantics 可在早期审议，因为 subject identity、non-transitivity、status、validity、revocation 与 claim discipline 是横切治理问题；但 Simulation、Historical World、Causal Model、EHS 与 Product 的具体 qualification profiles 只能在其 owner DEC、criteria 与 subject identity 被决定后关闭。

## 3.4 Architecture Decision Register

| Logical Stage | Record | Primary Owner Domain | Final Closure Currently Blocked By |
|---:|---|---|---|
| 1 | `META-V3-001` | System identity / trust / authority | Authoritative subject and authority constitution |
| 2 | `DEC-V3-006` | Research mission | Project Author primary-object decision |
| 2 | `DEC-V3-007` | Temporal / Canon constitution | Exact boundary and correction authority |
| 3 | `DEC-V3-001` | Historical-world ontology | 006, 007 and placement of interpretation |
| 4 | `DEC-V3-002` | Scope / causal closure | 006, 001, 008 and materiality authority |
| 4 | `DEC-V3-008` | Resolution governance | 006, 001 and evidence/causal limits |
| 5 | `DEC-V3-003` | Actor / institution architecture | 006, 007, 002, 008 |
| 6 | `DEC-V3-009` | Cross-layer interface / provenance | 007, 001, 003 and authority semantics |
| 7 | `DEC-V3-004` | EHS function / AI authority | 006, 009 and META trust model |
| 8 | `DEC-V3-005` | Qualification / claims | Common semantics may precede; profiles depend on all relevant owners |

---

# 4. META-V3-001 — V3 System Subject / Version / Trust / Authority

| Field | Content |
|---|---|
| **Decision ID** | `META-V3-001` |
| **Decision Level** | Constitutional Meta-Decision / System Identity and Authority |
| **Question** | “ELBA WORLD V3”究竟指什么受治理 subject；各组件版本如何组成它；谁有权批准 architecture、定义／评估 qualification、授予 Canon、记录／撤销 status？ |
| **Subject Identity** | 候选 integrated ELBA WORLD V3 architecture baseline 及其 component/version/trust manifest；不是任一单独文件、HWS 版本或工作流编号 |
| **Decision Axis** | Subject composition、version namespace、trust boundary、authority role、status lifecycle 五个正交轴 |
| **Depends On** | 无其他 V3 DEC；但必须服从既有 scope-correct authority constitution，且不得由本草案推定该 constitution 的未提供内容 |
| **Blocks** | DEC-V3-001 至 009 的最终批准、任何 `V3 approved/qualified/operational` claim、Final Specification authorization |
| **Status** | `PROPOSED — PROJECT AUTHOR / SCOPE-CORRECT AUTHORITY DECISION REQUIRED` |

## 4.1 Existing Evidence

### Existing Project Evidence

**[Existing Project Evidence]** Baseline 记录了独立版本域：System Architecture、HWS 3.5.0、Capability 1.3.1、Day-1 Launch 1.0.2、hwsctl 1.1.0、tranchectl 1.0.0、Control Center 1.2.0、EHS 1.0.0、Source Ecology 1.0.0、EHRP 1.0.0；十层架构并非单一软件包。（BC-01 §§3–6；BC-IDX `active_versions_and_bindings`）

### Review Findings

**[Review Finding]** Independent Review 发现 “v3.x”可能指文档、workflow、HWS generation、Capability generation 或 combined baseline；同名 qualification 也可能与当前执行 subject 分离。现有 controller 41-file qualification 与 40-file runtime 的差异证明“版本标签／状态词”不能单独识别 live subject。（IAR-S §§3.6, 5；IAR-G GOV-01/GOV-05；IAR-R R-07/R-10）

**[Review Finding]** Canon delivery importer 的静态路径可使下游 delivery package 影响上游 authority/qualification roots；该风险是否实际成立取决于未在输入中定义的 trust model。（IAR-S §3.7；IAR-G GOV-02；IAR-R R-01）

## 4.2 Academic / Methodological Foundation

**[Academic / Methodological Foundation]** EFR 的来源、模拟与分布式认知讨论支持 subject、来源与责任必须可追溯；但它不规定 ELBA 的法定 authority chart，也不证明人类签字本身足以产生独立性。（EFR §§6–7；其中具体 ELBA 权限安排属于 `[P]`）

## 4.3 Options / Option Matrix

下列轴可组合，不能被压成一个 A/B/C 单选。

| Axis | Option 1 | Option 2 | Option 3 | Decision Risk |
|---|---|---|---|---|
| **Subject Composition** | Loose label over unrelated components | Integrated baseline manifest with component-specific identities | Monolithic single-version release | Loose label导致错对象批准；monolith 可能抹平独立生命周期 |
| **Version Namespace** | One global number overwrites all domains | Coordinated architecture version + independent component versions | Capability milestone label only | 单号会制造假兼容；里程碑标签不能识别 bytes/contracts |
| **Trust Model** | Single trusted principal | Separated trust domains | Hybrid by action risk | 未声明模型使 independence 与 package trust 无法判断 |
| **Authority Roles** | Project Author 一体承担全部 | Criteria/decision/assessor/status/Canon 分离 | 部分角色合并并声明冲突控制 | 全部分离未必可行；全部合并导致自证 |
| **Status Lifecycle** | Mutable current label | Append-only decisions + explicit supersession/revocation | Registry plus detached authority | 单一可变标签不能解释历史、rollback 与 branch |

## 4.4 Conditional Recommendation

**[ELBA Proposed Decision — CONDITIONAL PREFERENCE]** 若 Project Author 希望“V3”成为可批准、可资格化、可演进的系统级架构 subject，则条件性偏好为：

- 将 V3 定义为一个 **integrated architecture baseline identity**，其 manifest 明确列出 component/version/schema/trust domains，而不是把所有组件强制改成同一版本号；
- 为 architecture commitment、qualification criteria、independent assessment、status recording/revocation 与 Canon commitment 分配明确且可审计的角色；允许某些角色在项目规模下合并，但必须记录冲突、独立性限制和禁止的 claims；
- 使用 append-only decision/supersession semantics，避免以“CURRENT”标签覆盖历史 subject；
- 明确 delivery、control plane、qualification evidence 与 Canon authority 的信任方向。

该偏好不判断现有外部签名、host trust 或 authority controls 是否存在，也不改变其效力。

## 4.5 Consequences

- **收益：** 每项 DEC、qualification、Canon action 与 public claim 可绑定同一 exact subject；组件可独立演进而不冒充整体 V3 升级。
- **成本：** 需要维护跨组件身份、兼容性、supersession 与角色边界；小项目中完全组织分离可能不可行。
- **禁止推论：** architecture baseline 被命名不等于其组件已实现；Project Author acceptance 不等于 independent qualification；qualification 不等于 Canon；status registry 不创造 authority。

## 4.6 Claim Impact

在本 DEC 未批准前，允许的最强表述仅是“V3 architecture decision draft / candidate subject”。不得声称 `ELBA WORLD V3 approved`、`V3 qualified`、`V3 operational` 或某单一组件版本代表整体 V3。

## 4.7 Qualification Impact

所有 qualification record 必须绑定 META 所定义的 exact subject/version/environment/scope。改变 included component、trust root 或 subject boundary 应触发 profile-specific reassessment；不能沿用同名 `PASS`。

## 4.8 Reversibility / Supersession

本 META 原则上可由后续 scope-correct authority supersede；但 subject 或 authority model 改变会要求重新解释所有下游 DEC、资格、claims 与可能的 Final Specification。它不得静默追溯重命名既有 Canon 或运行工件。

## 4.9 Evidence Needed to Close

- Project Author 对 V3 subject、included/excluded domains 与 version namespace 的明确选择；
- 现行 architecture、qualification、Canon、archive/status 权威的 scope-correct basis；
- package delivery、host、external signer、clone/restore/revocation 的实际 trust assumptions；
- component compatibility 与 supersession 的适用范围。

## 4.10 Authority Separation

| Function | Candidate Authority Position | Must Not Be Inferred |
|---|---|---|
| Architecture mission/subject commitment | Project Author / scope-correct architecture authority | 不自动决定 qualification verdict 或 Canon |
| Criteria ownership | Architecture governance + relevant domain authority | 不自动成为 assessor |
| Independent assessment | Scope-correct qualification/review body | 不自动批准 architecture mission |
| Status recording/suspension/revocation | Designated governance registrar under explicit authority | Registry write access不等于决定权 |
| Canon commitment | Existing scope-correct Canon authority | 不由 qualifier、EHS 或 implementation owner替代 |
| Engineering conformance | Future implementation/verification function | 本文件不授权其建立或修改 |

## 4.11 Open Questions

1. **[Open Question]** V3 是 combined architecture baseline、release train、capability milestone，还是三者的受控组合？
2. **[Open Question]** 哪些现行组件必须列入 V3 subject，哪些只作为 external dependency？
3. **[Open Question]** Project Author、Main Governance、qualification assessor、Canon authority 与 status registrar 的现有法定关系是什么？
4. **[Open Question]** 哪些 trust-domain 分离是实质独立，哪些只能声明为同一主体内的 procedural separation？
5. **[Open Question]** clone、restore、branch、revocation 与 external authority reconciliation 的共同规则由何种后续决策承担？

---

# 5. DEC-V3-006 — Research Objective / Historical Question Framework

| Field | Content |
|---|---|
| **Decision ID** | `DEC-V3-006` |
| **Decision Level** | Mission / Research Constitution |
| **Question** | ELBA WORLD 的 project-level primary research object、research modes、historical questions、time horizon 与 explanatory/predictive goals是什么；Actual continuation、prediction、explanation、counterfactual exploration 与 historiography如何分工？ |
| **Subject Identity** | ELBA WORLD V3 research program 与每个 question-specific research charter；不是某一次 run 或 narrative |
| **Decision Axis** | Primary object、mode、question type、time horizon、knowledge goal、evaluation semantics 六个正交轴 |
| **Depends On** | `META-V3-001`；time/frontier 条款还依赖 `DEC-V3-007` |
| **Blocks** | DEC-V3-001/002/003/004 的最终方向、DEC-V3-008 resolution、DEC-V3-005 domain profiles |
| **Status** | `PROPOSED — PROJECT AUTHOR DECISION REQUIRED` |

## 5.1 Existing Evidence

### Existing Project Evidence

**[Existing Project Evidence]** 既有架构区分 Actual Realization、ensemble/benchmark、Canon、EHS research 与 historiographical product，并禁止 seed shopping、future peek 及以集合多数票改写 Actual。（BC-01 §§4–5, 9；EFR §6.3 对既有约束的核对）

### Review Findings

**[Review Finding]** 上游材料没有给出可由本 Revision Editor 采用的 project-level primary research objective。IRB 因此认定，在“研究什么”未决定前，scope、materiality、actor resolution、EHS function 与 qualification intended use 缺乏共同判准。（IRB §§1, 4, 6, 8；IRB-V1-001）

## 5.2 Academic / Methodological Foundation

**[Academic / Methodological Foundation]** EFR `[E]` 认为历史解释可组合机制、行动理由、结构、概率、反事实与叙事；cliodynamics 的强预测雄心仍有实质争议。模拟首先支持“在这些假设下会发生什么”，生成充分性不等于真实因果唯一性。（EFR §§3.5, 6.1–6.2）

**[Academic / Methodological Foundation]** EFR 关于 Actual、ensemble、counterfactual、benchmark 的分工属于 `[P]` ELBA 适配，可作为候选研究模式，但不是已批准的项目 mission。（EFR §6.3）

## 5.3 Research Object / Mode Matrix

下列对象可共存，但 Project Author 必须指定 project-level primary、secondary 与冲突优先级；“全部同等重要”不能替代 mission decision。

| Candidate Object / Mode | Primary Question | Primary Output | Typical Failure If Unbounded | Required Lane Identity |
|---|---|---|---|---|
| **Actual World Continuation** | 在已承诺 frontier 后，这一人工世界实际发生什么？ | 一条受治理的 Actual history | 退化为无研究问题的高约束 world-building；把 Actual 当最可能路径 | `ACTUAL` |
| **Explanatory Mechanism Research** | 哪些 actors/institutions/structures/contingencies产生差异？ | mechanism/contrast/process claims | 事后故事化；单模型自证 | `ANALYTICAL` + declared comparisons |
| **Conditional Prediction** | 在预承诺信息与假设下，人工世界未来范围／事件如何？ | forecast/risk/ensemble statement | 把自身生成 future 当预测真值；把频率当概率 | `FORECAST` / `ENSEMBLE` |
| **Counterfactual Exploration** | 改变合格前件后，哪些机制和结果不同？ | difference-making analysis | 任意改写、future knowledge、分支污染 | `COUNTERFACTUAL` |
| **Benchmark / Calibration** | 机制／参数与已知模式是否兼容？ | fit/diagnostic/sensitivity evidence | 同一资料重复构造与验证；挑选悦目路径 | `BENCHMARK` |
| **Historiography** | 在声明 evidence horizon 下，什么可以负责地被主张和解释？ | EHS analysis / historiographical product | 将 internal truth、Canon 或 AI 流畅性当证据 | `EHS` / `PRODUCT` |

## 5.4 Historical Question Charter

**[ELBA Proposed Decision]** 每个候选 research question 至少应声明：

| Dimension | Required Decision Content |
|---|---|
| **Research object** | 实际轨迹、机制、预测、可能空间或史学产品中的哪一个是主要对象 |
| **Question / contrast** | 要解释、预测、比较或理解什么；相对于何种对照 |
| **Unit and scope** | 时间、空间、actor、institution、network 与 mechanism scope |
| **Time horizon** | frontier、forecast/analysis start、near/medium/long horizon 与停止点 |
| **Information set** | 何时可用哪些 Foundational、Actual、Canon、evidence 或 external material |
| **Explanatory goal** | mechanism、difference-making、process tracing、structural、actor-interpretive 或组合 |
| **Prediction semantics** | conditional forecast、range、scenario、ensemble 或其他；不得省略 evaluation rule |
| **Mode/lane** | Actual、ensemble、counterfactual、benchmark、EHS；不得跨 lane 改写身份 |
| **Success/failure** | 何时可回答、何时降低 claim、缩小 scope、保留 unknown 或停止 |

## 5.5 Conditional Recommendation

**[ELBA Proposed Decision — CONDITIONAL PREFERENCE]** 条件性偏好是采用 **prioritized plural research framework**：

- 由 Project Author 明确选择一个 project-level primary research object，并排列 secondary objectives；本文件不替作者选择；
- 每个具体研究使用 question charter 选择 mode、scope、horizon 与 evaluation；
- Actual continuity、explanatory adequacy、predictive performance、counterfactual usefulness 与 historiographical responsibility 使用不同 claim labels；
- 当目标冲突时，以作者预先声明的优先级处理，而不让现有组件、计算便利或叙事吸引力决定。

这只是框架偏好，不暗示 plural program 已被接受，也不决定 primary objective。

## 5.6 Prediction / Explanation Boundary

**[ELBA Proposed Decision]** 候选 guardrails：

1. Actual Realization 是 world commitment，不自动是最大概率、最佳预测或经验最真路径；
2. ensemble frequency 只有在 sampling/probability semantics 获得独立资格时才可称为 probability；
3. prediction 应声明信息截止、horizon、scoring/evaluation 与允许的更新规则；是否要求 precommit 由 Project Author 决定；
4. 同一 architecture 不能仅以“成功预测自身产生的 future”验证其 historical causal truth；
5. explanation 可以在预测力有限时仍有价值，但必须说明 mechanism、contrast、evidence 与替代解释；
6. 对 artificial world future 的 conditional prediction 不自动推广为对现实世界的预测能力。

## 5.7 Consequences

- **收益：** scope、resolution、actor decomposition、EHS 与 qualification 可按用途裁决；不同 lanes 不再互相冒充。
- **成本：** 需要明确优先级；有些研究目标可能需要不同模型或不可同时优化。
- **禁止推论：** 研究模式存在不等于模式已资格化；单一 Actual 不等于预测；漂亮叙事不等于解释；机制可生成不等于机制真实。

## 5.8 Claim Impact

在 primary object 未决定前，不得用 `ELBA WORLD researches/predicts/explains X` 作为统一项目 claim。question-specific claims 必须同时给出 mode、scope、horizon、information set 与 qualification status。

## 5.9 Qualification Impact

DEC-V3-006 为所有 qualification profiles 提供 intended use 和 question binding。缺少 research question 的 causal、world 或 product qualification 只能是 infrastructure-level assessment，不能自动支持历史主张。

## 5.10 Reversibility / Supersession

研究 mission 可由 Project Author 前瞻性 supersede；改变 primary object 不应追溯重写既有 Actual/Canon。它会触发 scope、resolution、model、EHS product 与 qualification profiles 的重新审查，并要求旧 claims 保留原 intended use。

## 5.11 Evidence Needed to Close

- Project Author 明确 primary/secondary research objects 与冲突优先级；
- 候选 historical question families、time horizons 与受众；
- prediction 的对象、信息集、外部参照与评价规则；
- explanation、counterfactual 与 historiography 的成功／失败标准；
- 哪些 lanes 属于 project commitment，哪些只是研究工具。

## 5.12 Authority Separation

Research mission 由 Project Author／scope-correct research authority决定；question design 可由研究负责人提出；causal/forecast criteria 由对应方法权威定义；qualification assessor 不得自行改变问题以制造 PASS；EHS publication authority 不得反向重写 research mission 或 Actual。

## 5.13 Open Questions

1. **[Open Question]** primary object 是 Actual continuation、mechanism explanation、conditional prediction、possibility space 还是 historiography？
2. **[Open Question]** 多目标冲突时优先保护 continuity、explanatory validity、predictive performance 还是 historiographical restraint？
3. **[Open Question]** prediction 的对象仅为 artificial world future，还是包括现实历史类比？
4. **[Open Question]** 1891+ 缺少现实地面真值时，预测与因果评价的外部参照是什么？
5. **[Open Question]** project-level horizon 与 question-specific near/medium/long horizons 如何配准？
6. **[Open Question]** 不同 questions 能否使用不同 scope/resolution 而共享同一 Canonical World？

---

# 6. DEC-V3-007 — Foundational Canon / Simulation Frontier Boundary

| Field | Content |
|---|---|
| **Decision ID** | `DEC-V3-007` |
| **Decision Level** | Constitutional Temporal / Authority / Evidence-Regime Boundary |
| **Question** | 1814–1890 Foundational Canon 与 1891-01-01 Simulation Frontier 如何精确衔接；哪些 state、process、actor cognition、UNKNOWN 与 authority 跨越边界，哪些不得越界或被追溯改写？ |
| **Subject Identity** | Foundational Canon interval、Day-0/frontier handoff、post-frontier branch/Actual/Canon/evidence identities |
| **Decision Axis** | Boundary explicitness、correction model、inheritance authority、evidence-regime transition 四个轴 |
| **Depends On** | `META-V3-001`；time horizon interpretation 与 `DEC-V3-006` 协调 |
| **Blocks** | DEC-V3-001 inheritance、DEC-V3-002 time scope、DEC-V3-003 identity/memory、DEC-V3-009 provenance、DEC-V3-004 horizon、DEC-V3-005 profiles |
| **Status** | `PROPOSED — PROJECT AUTHOR / CANON-BOUNDARY AUTHORITY DECISION REQUIRED` |

## 6.1 Existing Evidence

### Existing Project Evidence

**[Existing Project Evidence]** Baseline 将 1814–1890 Foundational Canon 记录为冻结的第一层；Day-0 Actual Realization、HWS output、Freeze/Canon 与 EHS 位于不同层。Actual output 不自动成为 Canon，历史快照与 later authority 按时间和作用域组成。（BC-00 §3；BC-01 §§4–5, 9；BC-02 §§1–7）

**[Existing Project Evidence]** 输入明确以 1891-01-01 为 Simulation Frontier；EFR 将 1890/1891 视为 evidence-regime transition，并强调 Day-0 state、认知差、制度能力、关系和未决过程的连续性。（EFR §8.5；该解释为 `[P]`）

### Review Findings

**[Review Finding]** v1.0 没有独立规定 exact cut、inheritance surface、UNKNOWN、ongoing processes、future leakage、post-frontier authority、Actual/Canon 与 correction/branch identity，导致每个下游层可能自行解释 frontier。（IRB §§4, 7；IRB-V1-003）

## 6.2 Academic / Methodological Foundation

**[Academic / Methodological Foundation]** EFR `[E]` 的历史时间与反事实讨论支持路径依赖、多重时间、知识守恒和对 Foundational Counterfactual 的后续因果责任；EFR 对 ELBA 边界的具体 handoff 方案属于 `[P]`，不能自行成为 Canon law。（EFR §§2.6, 3.6, 6.3, 8.5）

## 6.3 Boundary Options

| Option | Same-axis Boundary Model | Benefit | Risk | Current Disposition |
|---|---|---|---|---|
| **A — Implicit Distributed Invariant** | 继续由多个 Canon、HWS、EHS 与治理文件分别解释 frontier | 文档成本低 | 继承、future leakage 与 correction 语义漂移 | `NOT PREFERRED`，但未被本文件否决 |
| **B — Explicit Constitutional Boundary Contract** | 由独立 DEC 绑定 exact cut、authority、inheritance、unknowns、no-leakage、correction 与 post-frontier status | 为所有层提供共同宪制输入 | 需要作者明确保留权与内生变化边界 | `CONDITIONAL PREFERENCE` |
| **C — Soft / Retrospectively Revisable Frontier** | 为校准、叙事或便利持续修改 pre-frontier state | 灵活 | branch ambiguity、future leakage、retroactive authoring、qualification collapse | `HIGH GOVERNANCE RISK`，未被正式拒绝 |

## 6.4 Conditional Recommendation and Candidate Boundary Contract

**[ELBA Proposed Decision — CONDITIONAL PREFERENCE]** 条件性偏好为 Option B。以下仅是待作者逐项接受、修改、延期或拒绝的候选 boundary clauses：

| Clause | Candidate Decision Text | Status |
|---|---|---|
| **Exact Boundary** | 候选精确语义：Foundational Canon authority 覆盖至 `1890-12-31T23:59:59`；Simulation Frontier 自 `1891-01-01T00:00:00` 开始。inclusive/exclusive 与其他 clocks 的配准须由权威确认 | `PROPOSED` |
| **Foundational Authority** | 1814–1890 的事实／宪制世界结构由既有 Foundational Canon authority 控制；HWS、EHS、Revision Editor 与 qualifier 不得自行改写 | `PROPOSED` |
| **Inheritance Surface** | Day-0 必须作用域正确地继承 world state、relationships、institutions、actor identities/capacities、material stocks/flows、commitments、liabilities 与 ongoing processes；不存在的证据不得由默认值伪装 | `PROPOSED` |
| **Actor Epistemic Inheritance** | actor memory、belief、perception、secret、rumor 与误判独立于 True State 继承；full world state 不得自动复制给 actor | `PROPOSED` |
| **UNKNOWN Inheritance** | `UNKNOWN`、证据冲突与不确定性跨越 frontier；model prior 必须保留 model-only 身份，不能成为历史证据 | `PROPOSED` |
| **Ongoing Processes** | frontier 前已经开始但未完成的财政、人口、制度、外交、军事、生态、信息与组织过程须被继承、显式标 unknown，或缩小 claim；不得在日期切换时无说明消失 | `PROPOSED` |
| **No Future Leakage** | 1891+ 现实结果、后来制度、后见史学、future Canon 与 nonactual branches 不得进入 Day-0 world process 或 actor knowledge，除非作为明确隔离的 external research comparison | `PROPOSED` |
| **Post-frontier Authority** | 只有在获准 world/capability scope 与资格内的变化，才可作为 endogenous simulation result；哪些 structural changes 保留给 authorial/governance authority 仍需逐类决定 | `OPEN` |
| **Actual vs Canon** | Simulation Frontier 允许产生候选 Actual；Actual/valid output 不自动成为 Canon；Freeze 与 Canon 始终需要独立作用域权威 | `PROPOSED` |
| **Correction / Branch Identity** | provenance/clerical addendum、factual correction、constitutional correction 分开；改变 causally material pre-frontier state 的修订可能触发 Day-0/branch supersession 与 requalification，不得静默追溯重写 | `PROPOSED — THRESHOLD OPEN` |
| **Evidence-Regime Transition** | pre-frontier external historical sources、Foundational Canon propositions、post-frontier generated observations/traces、Canon commitments 与 EHS claims 使用不同 identity/admissibility，不得互相洗白 | `PROPOSED` |

## 6.5 Consequences

- **收益：** Temporal inheritance、actor memory、world scope、EHS horizon 与 qualification 使用同一 handoff；future leakage 与 retroactive authoring 可被审查。
- **成本：** 纠错可能影响 Day-0、branches、Actual、Canon-adjacent products 与 qualification；需要严格区分事实纠错和解释修订。
- **禁止推论：** Foundational Canon 冻结不等于其外部证据永远不可补充；Simulation Frontier 不自动授权一切 post-frontier structural change；Actual 不等于 Canon；Canon 不等于 empirical truth。

## 6.6 Claim Impact

本 DEC 未批准前，v1.1 只能重复输入中已证明的 1814–1890 / 1891-01-01 边界陈述，不能声称 V3 已拥有统一 frontier contract。任何关于 inheritance completeness、no-leakage 或 branch continuity 的新 claim 必须等待对应资格。

## 6.7 Qualification Impact

Historical World、Causal Model、Simulation 和 EHS qualification 均须绑定 exact frontier version、inheritance package、unknown policy 与 correction state。pre-frontier material correction 可能触发 invalidation/requalification；具体规则由 DEC-V3-005 profile 与本 DEC 的最终文本共同决定。

## 6.8 Reversibility / Supersession

Boundary contract 可被 scope-correct authority 前瞻性 supersede，但不能由文档编辑静默改变。若 exact cut、Foundational authority 或 material inheritance 被修改，应明确新 branch/Day-0 identity、旧 Actual/Canon disposition、下游 product status 与 requalification trigger。

## 6.9 Evidence Needed to Close

- Foundational Canon 的 exact temporal semantics、冻结与纠错权威；
- Day-0 inheritance inventory 与 ongoing-process/UNKNOWN disposition；
- actor perception/memory 与 True State 的 boundary evidence；
- future leakage 的适用信息集合；
- structural change 的 endogenous/governed 分类；
- branch/correction/supersession 与 EHS admissibility 的权威规则。

## 6.10 Authority Separation

Foundational Canon authority 决定 pre-frontier commitment；architecture authority 定义 handoff contract；world/simulation qualifier 评估继承和 no-leakage conformance；Canon authority决定 post-frontier Canon admission；EHS authority决定 evidence/product admissibility。任何一方不得凭自身输出替代其他权威。

## 6.11 Open Questions

1. **[Open Question]** Foundational Canon 冻结允许 factual correction、provenance addendum、interpretive revision 各到什么程度？
2. **[Open Question]** frontier 是单一瞬时切点，还是多 clocks 的配准集合？
3. **[Open Question]** ongoing process evidence 不足时，应保留 unknown、使用宽 model prior，还是缩小问题？
4. **[Open Question]** 哪些 post-frontier polity/territory/institution transitions 可内生发生，哪些保留给治理？
5. **[Open Question]** pre-frontier correction 何时改变 branch identity，何时只形成 addendum？
6. **[Open Question]** EHS 何时可访问 internal world state，何时只能访问 generated traces / Canon / admitted evidence？

---

# 7. DEC-V3-001 — Historical World Definition

| Field | Content |
|---|---|
| **Decision ID** | `DEC-V3-001` |
| **Decision Level** | Historical-World Ontology / Conceptual Constitution |
| **Question** | ELBA 的“实验性历史世界”在概念上必须包含什么；World State、Temporal Inheritance、Actors、Institutions、Constraints、Causality、Observation 与 Interpretation 各自位于何层？ |
| **Subject Identity** | 声明 scope/time/question 下的 artificial historical world definition；不等同于某个 HWS build、Capability、Actual、Canon 或 EHS product |
| **Decision Axis** | Worldhood definition breadth 与 Interpretation placement 两个独立轴；qualification procedure 移交 DEC-V3-005 |
| **Depends On** | `META-V3-001`、`DEC-V3-006`、`DEC-V3-007` |
| **Blocks** | DEC-V3-002 scope/closure、DEC-V3-008 resolution、DEC-V3-003 actor、DEC-V3-009 pipeline、Historical World Qualification profile |
| **Status** | `RESTRUCTURED PROPOSAL — AUTHOR DECISION REQUIRED` |

## 7.1 Existing Evidence

### Existing Project Evidence

**[Existing Project Evidence]** 既有十层架构已把 Foundational Canon、Evidence、World Capability、HWS、Actual、Execution/Trace、Canon Governance 与 EHS 分开；保留 `UNKNOWN`、Actor Perception ≠ True State、Authorial Decision ≠ Historical Evidence、Actual Output ≠ Canon 等边界。（BC-01 §§4–5, 9；BC-02 §§1–2）

**[Existing Project Evidence]** HWS 3.5.0 具有 deterministic RNG addressing、event sourcing、hash chains、checkpoint、replay、procedure semantics 与 fail-closed behavior；这些是强技术基础，但不构成 historical/causal/world qualification。（BC-03 §§2–4；IAR-S §§3.1, 4.1；IAR-R R-12）

**[Existing Project Evidence]** 当前 world model 存在 actors、institutions、country domains、relationships 与 actual state，但 evidence/institution/spatial resolution 显著不对称，输入中大量字段为 `QUALIFIED_UNKNOWN`。（BC-05 §§2, 5, 7）

### Review Findings

**[Review Finding]** v1.0 把 world definition、joint qualification gate 和 Interpretation maturity 合并，导致 DEC-V3-001 与 EHS/qualification 循环依赖。（IRB §§3.1, 8.3；IRB-V1-006）

## 7.2 Academic / Methodological Foundation

**[Academic / Methodological Foundation]** EFR `[E]` 支持历史解释需要机制、行动、结构、反事实、叙事与来源批判的复合视角；不支持“变量越多越真实”。（EFR §§1.4, 2.4, 3.5, 6）

**[Academic / Methodological Foundation]** EFR 的 MSC-1 至 MSC-8、四层分离及“历史世界”定义均标为 `[P]` ELBA 提案。它们是重要候选 foundation，但必须经本 DEC、DEC-V3-009 与 DEC-V3-005 分别决定，不能直接升级为 approved architecture。（EFR §§1.1–1.3, 2.2, 8.2–8.4）

## 7.3 Options / Option Matrix

### Axis A — Worldhood Definition Breadth

| Option | Definition | Strength | Failure Risk |
|---|---|---|---|
| **A1 — Computational World** | 有 state、time step、actors 与 events 即称 world | 最低技术门槛 | 无法排除静态沙盘、事件生成器、全知 actor、无后果 action |
| **A2 — Historical Process World** | state、inheritance、situated actors、institutions、constraints、causal lineage、multi-temporal consequences 联合成立 | 把“发生历史”与“生成事件”区分 | 若没有 observation boundary，world truth 仍可能直接泄漏 |
| **A3 — Historical Process + Observation-Producing World** | A2 加上 actor cognition、trace/record production、loss/silence 与 observation boundary | 支持世界内认知和后续史学 | 仍不应把 retrospective interpretation 当作 world 本体自身的 PASS |

### Axis B — Interpretation Placement

| Option | Placement | Consequence |
|---|---|---|
| **B1 — Constitutive of Worldhood** | 没有成熟 interpretation 就没有 historical world | 容易使 world 与 EHS/product qualification 相互自证 |
| **B2 — External but Required Research Partner** | world 可存在而 interpretation 属于独立 EHS/pipeline；完整 ELBA research architecture 需要二者 | 打断循环，同时保留史学责任 |
| **B3 — Optional Output** | interpretation 只是可有可无的表现层 | 可能使“历史世界”退化为不受史学批判的 simulator |

## 7.4 Conditional Recommendation

**[ELBA Proposed Decision — CONDITIONAL PREFERENCE]** 在 `DEC-V3-006` 明确 ELBA 仍以历史研究而非纯技术沙盘为目标、且 `DEC-V3-007` 提供 inheritance contract 的条件下，偏好 **A3 + B2**：

- world 本体必须能产生有继承、有约束、有因果谱系、有限认知并留下不完整痕迹的历史过程；
- retrospective Interpretation 不作为“世界是否存在”的自证条件，而由 DEC-V3-009、DEC-V3-004 和 DEC-V3-005 分别治理 interface、EHS function 与 product qualification；
- 因此缺少 mature historiographical product 不必使一个 otherwise qualified world 自动失败，但会限制 ELBA 对其提出的史学／研究完整性 claim。

## 7.5 Eight Required Domains and Ownership

| Domain | Candidate Minimum Meaning | Primary Owner | Not Automatically Established By |
|---|---|---|---|
| **World State** | 作用域内影响机制的实体、关系、流、空间、环境、权限、不确定性与状态身份 | DEC-V3-001；resolution 由 008 | 统一 country schema、变量数量、精确小数 |
| **Temporal Inheritance** | 此前状态限制后续可达状态；承诺、损耗、记忆、关系、制度和未决过程持续 | DEC-V3-007 + 001 | 时间戳递增或 checkpoint 存在 |
| **Actors** | 在有限信息、能力、制度位置和关系中行动；agency 有条件且可失去 | DEC-V3-003 | actor record 数量或 role label |
| **Institutions** | 资格、程序、权限、权利、义务、制裁、代表与合法性约束行动并可变化 | DEC-V3-003 + 001 | 静态系数或 institution 名称 |
| **Constraints** | 财政、人口、物质、技术、军力、基础设施、生态、疾病、地理与资源后果得到结算 | DEC-V3-001/002/008 | schema 字段或无来源 default |
| **Causality** | 重大变化有此前状态、action、institution、constraint、random process 或 declared boundary input 的谱系，后果不消失 | DEC-V3-002 | deterministic replay 或连贯叙事 |
| **Observation** | actor perception、trace production、record preservation/access/loss 与 True State 分离 | World-side 由 001；跨层由 009 | HWS raw state 或 EHS 文本 |
| **Interpretation** | 事实、推断、机制、反事实、争议与叙事强度受证据和问责约束 | DEC-V3-004/005/009 | world 内部精确值、Canon 或 AI confidence |

## 7.6 Consequences

- **收益：** 001 不再自带 qualification PASS；world existence、observation production 与 historiographical maturity 可分别审查。
- **成本：** 完整 ELBA research claim 需要多个独立 profiles，不能用单一“历史世界”称号概括全部成熟度。
- **禁止推论：** `replayable ⇒ historical`；`Canon ⇒ empirical truth`；`precise state ⇒ historian evidence`；`mature prose absent ⇒ world nonexistent`。

## 7.7 Claim Impact

本 DEC 只定义 candidate worldhood。即使获批，也只允许产生 Historical World Qualification 的 criteria basis；未通过 DEC-V3-005 profile 前不得声称某现有或未来 subject “historical-world qualified”。

## 7.8 Qualification Impact

Historical World Qualification 应评估 A3 的 world-process/observation requirements，但不得把 EHS product maturity直接作为同一 gate。Interpretation 通过 EHS/Product profiles评估，并在 package-level claim map 中说明组合状态；资格仍非传递。

## 7.9 Reversibility / Supersession

改变 world definition 会影响 scope、resolution、actor、pipeline 和 qualification criteria，应触发下游 architecture/claim review；不得追溯宣布既有运行“从未发生”或自动撤销 Canon，除非相应权威另行决定。

## 7.10 Evidence Needed to Close

- DEC-V3-006 的 primary object 与 intended uses；
- DEC-V3-007 的 inheritance/frontier contract；
- Project Author 对 Observation/Interpretation placement 的选择；
- worldhood 最低必要域与 question-specific variation 的允许范围；
- relevant domain historians 对“重大变化”和多重时间的 criteria input。

## 7.11 Authority Separation

Architecture authority 定义 worldhood；domain experts 提供 criteria/evidence；independent qualifier评估具体 subject；EHS authority评估 interpretation；Canon authority不因 world qualification 而被替代。

## 7.12 Open Questions

1. **[Open Question]** A3 是否应是所有 V3 use cases 的最低定义，还是允许 A2 的限定研究模型？
2. **[Open Question]** Observation 的最低世界侧要求是 actor perception、trace expectation，还是必须包含记录制度与 preservation？
3. **[Open Question]** 多重时间最低需要哪些节律，如何避免以单月 tick 标签冒充？
4. **[Open Question]** natural environment、disease、technology diffusion 与 cultural identity 何时成为 world 必需域？
5. **[Open Question]** question-specific world qualification 与 project-level world claim 如何并存而不误导？

---

# 8. DEC-V3-002 — Global Historical Scope / Causal Closure

| Field | Content |
|---|---|
| **Decision ID** | `DEC-V3-002` |
| **Decision Level** | World Scope / Causal Boundary Constitution |
| **Question** | 对一个明确 historical question 与 claim scope，ELBA 应如何识别 material actors、systems、networks、relationships，声明内生／外部／排除边界，并承担重大原因、后果与反馈责任？ |
| **Subject Identity** | Question-bound world scope 与 causal-boundary contract；不是国家数量、地图面积或既有 Europe roster 的永久升级 |
| **Decision Axis** | Coverage responsibility、boundary treatment、composition topology、core selection 四个正交轴；resolution 移交 DEC-V3-008 |
| **Depends On** | `META-V3-001`、`DEC-V3-006`、`DEC-V3-007`、`DEC-V3-001`；具体关闭还依赖 `DEC-V3-008` |
| **Blocks** | DEC-V3-003 external agency、DEC-V3-009 scope provenance、Causal Model/Historical World Qualification profiles |
| **Status** | `RESTRUCTURED PROPOSAL — AUTHOR DECISION REQUIRED` |

## 8.1 Existing Evidence

### Existing Project Evidence

**[Existing Project Evidence]** 当前 Capability 的声明范围是 Europe-1890 plus mandatory external-boundary actors，而非 complete global Capability。其 68-actor ontology 包含 64 structural countries、两个 procedure composites 与两个 registry-only adjacent actors。（BC-05 §§1–3；BC-06 A-06/P2-WM-001）

**[Existing Project Evidence]** 当前 runtime graph 对 64-country roster 具有内部引用闭合，但没有一般 rest-of-world、world price、cross-border capital/currency、migration、general territorial ownership、global environmental propagation 等完整链；缺席 actor 不能通过 first-class path 产生反馈。（BC-05 §§4, 8–9；IAR-G HWS-GCM-01/02）

### Review Findings

**[Review Finding]** 这支持 bounded Europe-1890 mechanistic exploration，不支持 literal Global causal-closure claim。把 omission 当作中性会产生 False Global causal interpretation 风险。（IAR-S §§2, 4.1, 6；IAR-R R-02）

**[Review Finding]** v1.0 的 Full Global、Core+Interface、Federated Mesh 分别混合 coverage、boundary treatment 与 topology；它们可以组合，不能作为一组选项。现有 Europe lineage 也不能在 research objective 未决定时固化为永久 core。（IRB §§3.2, 8.5；IRB-V1-004/005/013）

## 8.2 Academic / Methodological Foundation

**[Academic / Methodological Foundation]** EFR `[E]` 对 global history 的综合强调 connection、flow、entanglement、common transformation、comparison 以及 connection/disconnection，不把国家当自足容器；world-systems 的 core/periphery 分析有解释价值但存在总体化、结构决定与尺度争议。（EFR §2.5）

**[Academic / Methodological Foundation]** “没有未声明的重大原因，也没有未结算的重大后果”及 scope/interface closure 是 EFR `[P]`，不是已经批准的 ELBA rule；因果语法本身仍有机制、理由、结构、概率、反事实与叙事等学术争议。（EFR §§3.1–3.5）

## 8.3 Orthogonal Option Matrix

| Axis | Candidate Options | Combination Rule | Primary Risk |
|---|---|---|---|
| **Coverage Responsibility** | bounded question scope；multi-region relational scope；full material-global endogenous scope | 由 DEC-V3-006 的 question/claim 选择 | 用地图或国家数替代因果责任 |
| **Boundary Treatment** | explicit exclusion + claim limit；uncertain exogenous input；governed causal interface；endogenous actor/system/network | 可按因果对象混合 | 将反复决定结果的外部因素压成无结构 shock |
| **Composition Topology** | monolithic；core/interface；federated multi-resolution mesh；hybrid | 与 coverage 不互斥 | 把 topology 名称当 closure 证明 |
| **Core Selection** | permanent geographic core；question-defined temporary core；multi-core/rotating core；no privileged core | 必须记录选择依据与 bias review | 固化 Europe-core lineage或不断移动责任边界 |

## 8.4 Materiality Object Matrix

| Object Class | Candidate Materiality Test | When Aggregate/External Treatment Becomes Insufficient |
|---|---|---|
| **Actors** | 能否独立形成决定、动员资源、改变关系或对核心域反馈？ | 其选择／误判导致结果分类变化，或携带不可恢复 identity/memory/authority |
| **Systems** | commodity/price、finance/monetary、migration/demography、disease/environment、technology/information、imperial/security process 是否有内部状态、lag 与反馈？ | 单次 shock 无法保留机制差异或反向作用 |
| **Networks** | trade/transport、capital/credit、migration/diaspora、communication、diplomacy/security、territory/empire、ecology 的路径与断联是否重要？ | path、centrality、substitution、bottleneck 改变传播／分配结果 |
| **Relationships** | sovereignty、dependency、control、recognition、obligation、exchange terms、coercion、access、information asymmetry 是否改变权限和反事实？ | 关系本身塑造可达行动、资源、观察或 claim scope |

## 8.5 Conditional Recommendation

**[ELBA Proposed Decision — CONDITIONAL PREFERENCE]** 当前只提出两层条件性偏好，不选择总体 Option B：

1. **Conceptual preference：** 若项目需要 causal claim，则偏好采用 question/scope-relative closure：对达到声明 materiality threshold 的原因、后果和 feedback 负责；外部世界可存在，但不得以未声明的 omission 或作者临时 shock 进入。
2. **Pattern preference：** 对于明确的 bounded question，在 DEC-V3-008 证明 interface resolution 足够、且 external agency/feedback 可被保留时，`core + governed causal interfaces` 可作为 boundary-treatment pattern；它不是永久 Europe core，不排除 full endogenous coverage 或 federated topology，也不构成 V3 baseline selection。

是否采用 full global simulation、federated mesh、question-defined core 或其他组合，保持开放。

## 8.6 Candidate Causal-Interface Responsibilities

这些责任是待批 criteria，不是现有接口能力：

1. source domain、identity、uncertainty 与 excluded content；
2. entry channel、time/lag/duration/termination；
3. affected actors/institutions/constraints/networks；
4. reverse feedback 与 unresolved external consequences；
5. preserved/aggregated differences 与 conservation/settlement；
6. observation traces、visibility 与 historiographical limits；
7. resolution justification、materiality review 与 escalation trigger；
8. provenance、version、branch、question 与 qualification binding。

## 8.7 Consequences

- **收益：** “Global”不再等同国家数；可以在有限范围内明确承担跨边界因果责任；world-system labels 保留为可争论分析。
- **成本：** materiality、interfaces、feedback 与 core bias 需要持续治理；不同问题可能产生不同 scope。
- **禁止推论：** `many actors ⇒ Global`；`internal roster closure ⇒ global closure`；`core/interface ⇒ incomplete by definition`；`federated ⇒ causally closed`；`core/periphery label ⇒ ontology fact`。

## 8.8 Claim Impact

在 scope/profile 未批准前，不得新增 `Global simulation` 或 `Global causal model` claim。采用 bounded/interface pattern 后，候选表述只能是“causally accountable within the declared scope”并公开边界、omissions、interfaces 与 unresolved feedback；是否允许该表述由 DEC-V3-005 决定。

## 8.9 Qualification Impact

Causal Model Qualification 必须绑定 question、materiality threshold、mechanism set、boundary interfaces、dependency/timing、resolution 与 claim strength。Historical World Qualification 可引用其 scope coverage，但不得由 Causal Model PASS 自动推出。

## 8.10 Reversibility / Supersession

Scope 与 boundary contract 可按新 question 前瞻性改变；新 scope 不追溯改变旧 Actual/Canon 的身份，但会限制或 supersede 旧 claims。将 external aggregate 升级为 explicit actor/system/network 或改变 core/topology，应触发 causal/world profile reassessment。

## 8.11 Evidence Needed to Close

- DEC-V3-006 的 priority questions/time horizons；
- materiality authority 与 domain-specific thresholds；
- external actors/systems/networks/relationships inventory及 feedback paths；
- DEC-V3-008 的 resolution/evidence ceiling judgement；
- topology/dependency/timing evidence，包括 IAR-G HWS-GCM-03/04 所揭示的 order/read-write contract gaps；
- full/global claim 的允许词汇与失败条件。

## 8.12 Authority Separation

Project Author/research authority 选择 scope intent；domain historians/model governance 提出 materiality 与 boundary criteria；causal-model assessor独立评估 closure/robustness；architecture authority选择 topology；EHS只解释获准 evidence，不得以叙事重要性单方扩张 world scope。

## 8.13 Open Questions

1. **[Open Question]** 默认 scope 是否存在，还是所有 scope 均由 question charter产生？
2. **[Open Question]** 哪些跨边界 systems 在 1891 起点 presumptively material？
3. **[Open Question]** 何时必须结算 reverse feedback，何时可记录 unresolved consequence并降低 claim？
4. **[Open Question]** core 是临时研究中心、现有 lineage，还是不应存在的特权概念？
5. **[Open Question]** 何种 evidence/failure 触发 external interface 升级为 explicit actor/system/network？
6. **[Open Question]** 同一 Canonical World 能否支持不同 question scopes，而不重复定义 world fact？
7. **[Open Question]** federate timing/dependency semantics 是否应形成独立后续 DEC，而不是留在 causal profile criteria？

---

# 9. DEC-V3-008 — Resolution Governance

| Field | Content |
|---|---|
| **Decision ID** | `DEC-V3-008` |
| **Decision Level** | Cross-cutting World / Model / Observation Resolution Governance |
| **Question** | ELBA 如何按研究问题在 temporal、spatial、actor、institutional、material、information、causal、observation 八个维度选择最低因果充分且不超过证据上限的分辨率？ |
| **Subject Identity** | Question-bound resolution vector、cross-scale interfaces 与 claim/qualification ceiling；不是单一 `full resolution` 等级 |
| **Decision Axis** | Resolution representation、selection rule、heterogeneity、conflict disposition、review authority 五个轴 |
| **Depends On** | `META-V3-001`、`DEC-V3-006`、`DEC-V3-007`、`DEC-V3-001`；scope-specific use 与 `DEC-V3-002` 协调 |
| **Blocks** | DEC-V3-002 final scope treatment、DEC-V3-003 decomposition、DEC-V3-009 observation contract、World/Causal/EHS qualification profiles |
| **Status** | `PROPOSED — AUTHOR / RESOLUTION GOVERNANCE DECISION REQUIRED` |

## 9.1 Existing Evidence

### Existing Project Evidence

**[Existing Project Evidence]** 当前 64 structural countries 共享 18-domain top-level state shape，但 institution、actor、spatial、evidence 与 Source Ecology resolution不均；55 actor profiles generic-only，13 explicit-partial。统一 schema 不等于统一历史分辨率。（BC-05 §§5–7, 10；BC-06 P2-WM-002）

**[Existing Project Evidence]** 输入经济、军事、空间资格中存在大量 `QUALIFIED_UNKNOWN`；trade/diplomacy edge counts 也不是完整 historical flow datasets。任何提高精度的提案都必须面对 evidence ceiling。（BC-05 §§7–9；BC-06 P2-WM-006）

### Review Findings

**[Review Finding]** Resolution 影响 001/002/003/004/005，不应埋在 Global Scope DEC 中；`full-resolution actor` 目前没有统一定义。（IRB §§3–4, 8.5；BC-07 AD-020）

## 9.2 Academic / Methodological Foundation

**[Academic / Methodological Foundation]** EFR `[E]` 记录 KISS/KIDS、pattern-oriented modeling、ODD、MAUP、ecological fallacy 与 aggregation risk；没有“最简单”或“最写实”普遍最优的共识。（EFR §§4.1, 4.3–4.4）

**[Academic / Methodological Foundation]** 八维 resolution vector、最低因果充分分辨率与 evidence ceiling 的夹逼关系是 EFR `[P]`；本 DEC 只把它转化为候选 decision text，不把它当现行法。（EFR §§4.1–4.6）

## 9.3 Resolution Dimensions

| Dimension | Governing Question | Too Coarse | Too Fine |
|---|---|---|---|
| **Temporal** | decision、propagation、settlement、slow variables 以何节律变化？ | 丢失顺序、lag、window、累积 | 伪造日／小时精确度 |
| **Spatial** | distance、boundary、route、center/hinterland、ecology 如何作用？ | 抹平地方异质、扩散、边界 | 任意分区、MAUP 放大 |
| **Actor** | 哪些 person/office/org/group 做出不可聚合的不同选择？ | 丢失 veto、elite conflict、heterogeneity | 无证据个性和主体膨胀 |
| **Institutional** | 哪些 qualification、procedure、authority、informal rule 中介行动？ | “国家决定”掩盖程序与失败 | 未知程序被伪精密化 |
| **Material** | 哪些 stocks、flows、technology、bottlenecks 约束可行性？ | 代价、物流、分配冲突消失 | 不可识别部门细分 |
| **Information** | 谁何时知道什么，延迟和可靠度如何？ | 误判、秘密、learning 消失 | 无来源主观概率 |
| **Causal** | 哪些中介步骤改变结果？ | 宏观标签直接跳到结果 | 机制堆砌与重复因果 |
| **Observation** | 哪些变化留下什么痕迹，EHS 可在何尺度断言？ | 档案沉默、测量误差消失 | internal state 泄漏为史实 |

## 9.4 Options / Option Matrix

| Axis | Option 1 | Option 2 | Option 3 | Compatibility |
|---|---|---|---|---|
| **Representation** | Single global grade | Eight-dimensional vector | Separate uncoordinated component resolutions | Vector 可与异质/adaptive policy组合 |
| **Selection Rule** | Maximum detail | Existing schema convenience | Minimum causally sufficient + evidence ceiling | 第三项为 conditional preference |
| **Heterogeneity** | Uniform everywhere | Question/region/time-specific | Adaptive escalation/de-escalation | 后两者可组合，但需 cross-scale settlement |
| **Causal/Evidence Conflict** | Fill with defaults | Preserve unknown/lower claim | Change question/defer qualification | 后两者可按领域组合；默认填充风险最高 |
| **Review** | Implementer decides | Project Author decides alone | Question owner + domain evidence + independent qualification roles | 角色分离程度由 META 决定 |

## 9.5 Conditional Recommendation

**[ELBA Proposed Decision — CONDITIONAL PREFERENCE]** 若 DEC-V3-006 建立 question/contrast、DEC-V3-001 定义 world functions、DEC-V3-007 规定 inherited unknowns，则偏好：

1. 用八维向量而非单一等级声明 resolution；
2. 选择再粗化即改变 mechanism、permission、information difference、cross-scale feedback 或 result class 的最低细度；
3. 以 direct evidence、qualified estimate、analogy 与 explicit prior 能支持的最高细度封顶；
4. 若 causal lower bound 高于 evidence ceiling，则保留 unknown、降低 claim、改变问题或 defer qualification，不以 generic default、literary fill 或随机精确度补洞；
5. 允许 heterogeneous/adaptive resolution，但每次展开／聚合必须说明 identity、quantity、uncertainty、causal interface 与 observation consequence。

## 9.6 Consequences

- **收益：** 控制 over-modeling 与 under-modeling；使 actor、scope、EHS claim 与 evidence depth相称。
- **成本：** 需要 question-specific review、cross-scale consistency 与 aggregation robustness；不同研究可能不可共享同一 resolution profile。
- **禁止推论：** `same schema ⇒ same resolution`；`more detail ⇒ more historical`；`unknown ⇒ zero`；`adaptive focus ⇒ causal justification`。

## 9.7 Claim Impact

每个 world/causal/product claim 必须附 resolution vector 或足以识别其八维范围的 profile。不得使用未定义的 `full-resolution actor/world`；精确数值不得超越证据／观察分辨率进入史学 claim。

## 9.8 Qualification Impact

Resolution profile 是 Historical World、Causal Model、EHS 与 Product qualification 的共同 dependency，但四者使用不同 evidence ceiling：world/model 的参数／机制证据不自动等于 EHS 可观察证据，EHS product 的叙述精度也不能反向资格化模型。

## 9.9 Reversibility / Supersession

Resolution 可按新问题前瞻性变化。升／降 resolution 不改写旧 Actual/Canon；它形成新 subject/profile或新分析 lane。若改变 causally material distinctions、actor identity 或 observation admissibility，必须重新评估依赖 claims/products。

## 9.10 Evidence Needed to Close

- priority question/contrast 与 material mechanisms；
- 每维 evidence inventory、uncertainty 与 unknown distribution；
- aggregation/partition/sensitivity 与 multi-scale pattern evidence；
- cross-scale identity/conservation/settlement规则；
- 谁可批准 local resolution escalation 及其 claim ceiling。

## 9.11 Authority Separation

Research owner 声明问题；domain historian/evidence authority评估证据上限；model governance评估 causal lower bound；independent qualifier裁决 profile conformance；EHS authority决定 observation/product resolution；implementer不得凭 schema便利单方设定历史分辨率。

## 9.12 Open Questions

1. **[Open Question]** 八维是否足够，还是需要单列 social/category/linguistic resolution？
2. **[Open Question]** causal/evidence conflict 的最终 stop authority是谁？
3. **[Open Question]** 哪些 aggregation robustness tests 是不同 claim classes 的最低要求？
4. **[Open Question]** local adaptive resolution 是否会改变 shared Actual identity，还是只产生 analytical view？
5. **[Open Question]** observation resolution 属于 world、pipeline、EHS 或三者的联合作用域？

---

# 10. DEC-V3-003 — Dynamic Historical Actor Architecture

| Field | Content |
|---|---|
| **Decision ID** | `DEC-V3-003` |
| **Decision Level** | Actor / Institution / Identity World-Model Architecture |
| **Question** | 哪些 entities 在何种行动域取得 historical agency；`Country = state vector` 是否以及如何升级为条件性、可演化的 polity actor；identity、lifecycle 与 evolution 由谁控制？ |
| **Subject Identity** | Person、office、organization、institution、polity、population/identity field、territory 及其跨时关系；不等同于 current 233 technical actor records |
| **Decision Axis** | Agency attribution、decomposition/resolution、evolution authority、identity continuity/lifecycle 四个正交轴 |
| **Depends On** | `META-V3-001`、`DEC-V3-006`、`DEC-V3-007`、`DEC-V3-001`、`DEC-V3-002`、`DEC-V3-008` |
| **Blocks** | `DEC-V3-009` actor/observation provenance、actor-related Historical World/Causal Model profiles、部分 EHS claim semantics |
| **Status** | `RESTRUCTURED PROPOSAL — AUTHOR DECISION REQUIRED` |

## 10.1 Existing Evidence

### Existing Project Evidence

**[Existing Project Evidence]** HWS agency types区分 person、office、institution、faction、organization，并具有 authority、perception、procedure 与 lifecycle mutation primitives；因此现有基础不只是单纯 country 数值向量。（BC-03 §2；IAR-S §§3.1, 3.4）

### Review Findings

**[Review Finding]** production evidence 未证明 endogenous actor evolution：polity/territory 不是 lifecycle kinds；reviewed federates 未调用 lifecycle path；succession beyond Day-0 fail-closed；February–August common actors 未见 identity、authority、goal、bias、risk tolerance 或 repertoire 变化。（IAR-G ACT-01/02/04；IAR-S §3.4）

**[Review Finding]** office transfer 与 fixed actor person/office binding 可能分裂；political transition 未统一更新 agency graph；Broad Prior content 可在 timestamp 前进时保持不变；technical composites 可产生类似 actor decision 的 traces。（IAR-G ACT-03/05/07；IAR-R R-04/R-05/R-13）

**[Review Finding]** v1.0 把“谁是 actor”“如何分解”“是否学习”“如何保持 identity”合并为一个 Option B；fully decomposed ecology 也可在 hybrid architecture 内局部使用，因此不是全局三选一。（IRB §§3.1–3.2, 9.2）

## 10.2 Academic / Methodological Foundation

**[Academic / Methodological Foundation]** EFR `[E]` 区分制度作为规则与组织作为行动者，并记录国家能力、集体 agency 与制度变化的多种理论；国家／群体 agency 是否及如何成立仍有争议。（EFR §§5.1–5.4）

**[Academic / Methodological Foundation]** 条件性 agency、动态 polity、institution non-personification、lifecycle 与 actor–structure 双向因果是 EFR `[P]`；本 DEC 把它们保持为候选，不当作现有能力。（EFR §§5.1–5.6, 8.2）

## 10.3 Orthogonal Option Matrix

| Axis | Candidate Options | Combination Rule | Key Risk |
|---|---|---|---|
| **Agency Attribution** | country state acts directly；conditional/domain-relative polity agency；only persons/organizations act | 可按 action domain 选择，但必须有统一 attribution rule | 国家人格化或过度个人还原 |
| **Decomposition** | aggregate polity；hybrid polity + internal organizations；fully decomposed organizational ecology | 由 DEC-V3-008 按 question 局部选择 | 全局过细或内部冲突被抹平 |
| **Evolution Authority** | fixed properties；endogenous evidence-bounded change；governed external transition；hybrid by event class | 可按 identity/institution/interest/perception 等变化类别组合 | 任意 learning 或作者暗手 |
| **Identity Continuity** | name/legal continuity；organizational continuity；territorial continuity；causal/relational continuity；multi-criteria | 必须声明 precedence/ambiguity，不可默认单一名称 | succession/annexation 后 identity fracture |

## 10.4 Candidate Actor Composition

| Component | Candidate Meaning | Must Remain Distinct From |
|---|---|---|
| **Identity** | membership/representation boundary、predecessor/successor、formation/split/merge/incapacity/death | display name 或 country ID |
| **Institutions** | eligibility、procedure、authority、representation、sanction、legitimacy、informal practice | actor intention |
| **Capacity** | extraction、administration、credit、coercion、mobilization、communication、execution | desire/interest |
| **Interests** | position、survival、coalition、material/identity/normative commitments及其受限变化 | plot need 或无证据 utility rewrite |
| **Perception** | available information、delay、rumor、secret、misperception、reliability | True State 或 advancing timestamp |
| **Memory** | commitments、reputation、trauma、experience、archives、institutional sediment | event log 本身 |
| **Relationships** | recognition、dependency、alliance、command、credit、representation、transnational ties | 无方向 edge count |
| **Decision Mechanisms** | debate、veto、authorization、delay、failure、faction conflict、execution | generic role menu 或 global optimizer |

## 10.5 Conditional Recommendation

**[ELBA Proposed Decision — CONDITIONAL PREFERENCE]** 在研究目标需要解释 polity/institutional agency、DEC-V3-008 证明相应区分因果必要、且 DEC-V3-007 规定 identity/memory inheritance 的条件下，偏好 **hybrid、domain-relative actor architecture**：

- country state vector 保留为人口、财政、经济、军力、基础设施、环境等 world conditions；它本身不“想要”或“决定”；
- polity 只有在某行动域形成可识别代表、decision procedure、information channel、resource control、execution capacity 与跨成员 continuity 时，才取得条件性 agency；
- diplomacy 可以较统一而 fiscal/military/regional governance 可以碎片化；
- persons/offices/organizations/factions 按 research/resolution need 局部展开；fully decomposed ecology 是局部分辨率模式，不是默认全局 topology；
- evolution 按 identity/lifecycle、institution/authority、capacity/resource、interest/coalition、perception/memory、relationship/repertoire 分别治理，不以单一“learning”概念替代；
- succession、revolution、union、secession、annexation、occupation 等需要 cross-layer identity/authority invariants，但其 endogenous/governed ownership 保持待决。

## 10.6 Consequences

- **收益：** 避免 country vector 人格化；允许国家统一行动本身成为历史成就；支持 succession、coalition、misperception、institutional change 与 transnational agency。
- **成本：** identity、territory、office、institution、state 与 evidence 的一致性治理复杂；具体人物／派系受 evidence ceiling限制。
- **禁止推论：** actor primitive存在不等于 evolving agent；更多 autonomy 不等于更历史；role menu不等于 institution；memory field不等于被 choice mechanism 使用。

## 10.7 Claim Impact

在 actor profile 未通过前，不得声称现有 `country` 或 `technical actor` 是 evolving historical agent。未来 claim 必须说明 agency domain、decomposition、mutable dimensions、identity continuity 与 evidence limits。

## 10.8 Qualification Impact

Historical World Qualification 检查 situated agency 与 inheritance；Causal Model Qualification 检查 actor mechanism 对 question 的适用性；Simulation Qualification 检查 lifecycle/transaction semantics是否按声明执行。三者互不替代。

## 10.9 Reversibility / Supersession

actor decomposition可在新的 analytical/question profile中改变而不追溯重写旧 Actual；但修改 identity continuity、succession、polity/territory ownership 或 endogenous transition semantics 会改变 world subject，应触发 branch/causal/world/product review。

## 10.10 Evidence Needed to Close

- priority questions对 polity/person/organization差异的需要；
- actor/institution/territory identity ontology 与 predecessor/successor policy；
- action-domain agency criteria；
- historically permissible evolution/learning classes 与 evidence ceilings；
- cross-layer succession/political transition invariants；
- transnational/non-state actor materiality evidence。

## 10.11 Authority Separation

Architecture/world-model authority定义 actor categories 与 identity invariants；domain historians提供历史 evidence；simulation model owner提出 mechanisms；independent qualifier评估 claim；Project Author/Canon authority保留需 authorial resolution 的 constitutional transition；EHS不得从 prose attribution 反向创造 world actor。

## 10.12 Open Questions

1. **[Open Question]** polity agency 是否按 diplomacy、fiscal、military、judicial、colonial、regional domains 分别资格化？
2. **[Open Question]** person/office/organization 的默认 abstraction level 如何确定？
3. **[Open Question]** interests/values 的哪些部分可内生变化，哪些必须 evidence-bound 或 governed？
4. **[Open Question]** name、law、organization、territory、recognition 与 causal continuity冲突时如何判定 identity？
5. **[Open Question]** memory 在 actor state、institutional record 与 EHS evidence 中如何保持不同 identity？
6. **[Open Question]** 哪些 lifecycle events 可由 HWS endogenous process产生，哪些必须通过治理 transaction？
7. **[Open Question]** diaspora、firm、church、press public、secret society 何时取得 first-class agency？

---

# 11. DEC-V3-009 — Simulation–Observation–Canon–Historiography Interface and Provenance

| Field | Content |
|---|---|
| **Decision ID** | `DEC-V3-009` |
| **Decision Level** | Cross-layer Interface / Provenance / Admissibility Constitution |
| **Question** | Simulation、Actual Realization、Canon、Observation、Evidence、EHS Analysis 与 Historiographical Product 如何保持身份、provenance、clocks、actual/nonactual lanes、admissibility 与 feedback boundaries？ |
| **Subject Identity** | 跨 Foundational/World/HWS/Actual/Canon/EHS/Product 的 typed interface contracts；不是 EHS 内部 workflow 的一个子步骤 |
| **Decision Axis** | Lane identity、Canon admission、observation production、evidence admissibility、feedback/rewrite、clock coordination 六个轴 |
| **Depends On** | `META-V3-001`、`DEC-V3-006`、`DEC-V3-007`、`DEC-V3-001`、`DEC-V3-003`；scope semantics 与 `DEC-V3-002` 协调 |
| **Blocks** | DEC-V3-004 EHS/AI target、EHS/Product qualification profiles、package-level claim map |
| **Status** | `PROPOSED — CROSS-LAYER GOVERNANCE DECISION REQUIRED` |

## 11.1 Existing Evidence

### Existing Project Evidence

**[Existing Project Evidence]** 既有数据／权威流明确区分 Foundational Canon、Capability/HWS、Actual output、Freeze/Canon、Canonical Timeline、EHS Source Ecology/Evidence Horizon、analysis、Writer Firewall 与 publication；Control Center 不折叠这些层。（BC-01 §5；BC-04 §§1–3）

**[Existing Project Evidence]** EHS 现有设计区分 O-domain → E-domain → A-domain → N-domain，禁止 O 直接进 prose、N 修改 Canon、model-only truth 充当 historian evidence、Writer 接收 raw state/RNG/robustness branches。（BC-04 §2）

### Review Findings

**[Review Finding]** 现有材料没有独立的跨层 owner/admissibility contract；source/claim references不是 content-bound，revision缺少 dependency propagation，EHS current state需生命周期组合。Canon delivery trust path与 controller live qualification也说明跨层 provenance不能只靠文件名/状态词。（IAR-G EHS-04/06, GOV-01/02；IAR-R R-01/R-07/R-11；IRB-V1-007）

## 11.2 Academic / Methodological Foundation

**[Academic / Methodological Foundation]** EFR `[E]` 将模型视为理论与世界之间的中介，数字人文要求来源可追溯；记录不是透明窗口，观察和档案保存有偏差、缺失与沉默。（EFR §§2.1–2.2, 6.1, 6.5）

**[Academic / Methodological Foundation]** Simulation–Observation–Explanation critical loop、Actual/ensemble/counterfactual/benchmark 分工及四层分离是 EFR `[P]`；本 DEC 只提出候选 interface semantics。（EFR §§6.3–6.6, 8.2）

## 11.3 Concept Boundary

| Concept | Candidate Definition | Explicit Non-equivalence |
|---|---|---|
| **Simulation** | exact model/capability/runtime subject 在声明 inputs、rules、environment 与 random identity 下产生 state/trace 的过程 | 不等于 Actual、Canon、evidence 或 empirical truth |
| **Actual Realization** | 从 precommitted Day-0/branch/execution identity产生并由治理指定为该人工世界实际 lane 的轨迹 | 不等于 highest-probability、best-fit、benchmark 或 Canon |
| **Canon** | scope-correct authority 对特定 Actual material作出的世界承诺／接纳 | 不等于 qualification、外部经验真理、史学解释 |
| **Observation** | world process 经 actor senses、institutions、measurement、media、trace production、preservation/access/loss形成的显现 | 不等于 True State；timestamp不等于 fresh content |
| **Evidence** | 在声明 evidence regime/horizon 中，具有 source identity、provenance、admissibility、uncertainty 与 access basis 的痕迹／来源 | 不等于所有 trace、raw state、Canon proposition 或 model output |
| **EHS Analysis** | 对问题、evidence、claims、mechanisms、alternatives、counterfactuals与uncertainty的受控解释活动 | 不等于 Canon、world mutation 或 publication |
| **Historiographical Product** | 在声明 horizon、perspective、claim/evidence packet、review 与 edition 下形成的可发布解释 | 不等于唯一官方意义、simulation validation 或 Canon |

## 11.4 Options / Option Matrix

| Axis | Unsafe / Minimal Option | Governed Option | Further Option | Relationship |
|---|---|---|---|---|
| **Lane Identity** | labels only | content/branch/purpose-bound Actual, ensemble, counterfactual, benchmark identities | multiple Actual branches under explicit authority | 与 Canon admission 独立 |
| **Canon Admission** | automatic after valid run | explicit Freeze/Canon authority over exact subject | no post-frontier Canon | 由 existing Canon governance约束 |
| **Observation** | raw world state exposed | world-generated perception/trace/record with provenance/loss | EHS-only synthetic reconstruction | synthetic reconstruction不能替代 evidence |
| **Evidence Admissibility** | every trace is evidence | type/source/horizon/content-bound admission | product-specific stricter rules | 与 world truth和Canon分开 |
| **Feedback** | EHS writes world/Canon | EHS may propose model/source/correction review only | no feedback at all | proposal不得改 committed history |
| **Clock Model** | one `current month` | explicit independent clocks + coordination record | product-specific horizons | 不同 clocks 可前后不一致而不构成 defect |

## 11.5 Conditional Recommendation

**[ELBA Proposed Decision — CONDITIONAL PREFERENCE]** 在 META 权威、frontier、world/actor definitions 已明确的条件下，偏好：

- actual/nonactual lanes 使用 immutable purpose/branch/run identities；ensemble、counterfactual、benchmark/robustness不得回写或以多数票替代 Actual；
- valid simulation output 经独立 Freeze/Canon authority 才可成为 Canon；
- Observation 在 world 与记录制度中产生，Evidence 还需通过来源、horizon、admissibility 与 uncertainty 约束；
- EHS 可提出 source correction、model review、architecture review 或 Canon-governance consideration，但不能直接回写 state、Actual 或 Canon；
- 纠错通过 append-only correction/supersession path处理，不 retroactively rewrite raw output；
- Simulation、Actual、Canon、Observation/Evidence、EHS research、Historiographical Product 与 author-interaction clocks显式分离并以 coordination record 配准。

## 11.6 Admissibility and Feedback Matrix

| Upstream Item | Candidate Downstream Use | Required Boundary | Prohibited Upgrade |
|---|---|---|---|
| Foundational Canon proposition | Day-0/world constraint；EHS factual boundary | authority/version/scope binding | 自动成为 actor knowledge或外部 empirical proof |
| Pre-frontier historical source | Foundational/evidence review；EHS evidence | source/provenance/interpretive status | 与 Canon proposition混为同一类型 |
| Actual raw state/event | replay、audit、Freeze/Canon review | run/branch/version/hash/qualification identity | 自动成为 historian evidence/prose |
| Actual observation/record trace | EHS candidate evidence | producer/time/content/preservation/access/admission | trace expectation当作 document；record当透明真值 |
| Canonical Timeline | O-domain factual commitment | Canon decision/scope/version | 证明 causal mechanism或允许公开 secret state |
| Ensemble output | uncertainty/sensitivity analysis | sampling/model identity + nonactual label | frequency当 empirical probability；多数票改 Actual |
| Counterfactual output | causal comparison | antecedent/neighborliness/branch isolation | 当作发生事实或 future knowledge |
| Benchmark/calibration output | model comparison | dataset-use/provenance + lane isolation | 当作独立验证或挑选悦目 future |
| Hidden/internal world state | restricted audit/model analysis | least-privilege access + non-evidence label | 直接进入 EHS evidence或 prose |
| EHS analysis/product | research/correction proposal | dependency/provenance/review/authority routing | 回写 raw output、Actual、Canon或 actor memory |

## 11.7 Minimum Provenance Semantics

**[ELBA Proposed Decision]** 每个跨层转换至少应可回答：source artifact/content identity、producer/principal、subject version、branch/lane、world time、observation/content time、historiographical present、transformation/activity、inputs/outputs、scope/question、authority basis、qualification status/limits、uncertainty、dependencies、supersession 与 prohibited uses。具体 schema/implementation不在本文件中决定。

## 11.8 Consequences

- **收益：** 防止 claim laundering、lane pollution、future leakage、raw truth leak与 retroactive rewrite；多 clocks 可被组合而不被压成单一 current month。
- **成本：** provenance、dependency、access与revision治理负担增加；某些 internal truth永久不能成为 public historiographical fact。
- **禁止推论：** `Actual ⇒ Canon`；`Canon ⇒ evidence of every internal fact`；`trace ⇒ admitted evidence`；`EHS product ⇒ Canon`；`feedback proposal ⇒ world correction`。

## 11.9 Claim Impact

所有跨层 claim 必须保留 origin type 与 lane。不能将 nonactual output叙述为 Actual，将 Canon叙述为 empirical truth，将 model output叙述为 historical source，或将 EHS synthesis叙述为 world state。

## 11.10 Qualification Impact

DEC-V3-009 为五类 qualification 提供 provenance/admissibility dependency。Simulation PASS不传递到 Canon/EHS；EHS PASS不使产品自动 PASS；Product PASS不反向验证 simulation。profile详情由 DEC-V3-005决定。

## 11.11 Reversibility / Supersession

interface policy可前瞻性 supersede；已生成 raw output与历史 provenance不得重写。规则变化应产生新 admission/review版本，并对 downstream artifacts做 invalidation、re-review或明确 grandfathering；不得静默洗白旧跨层升级。

## 11.12 Evidence Needed to Close

- authoritative definitions of Actual/Canon/observation/evidence/product；
- lane/branch/clock identity与 allowed transitions；
- observation/source ecology 的 layer ownership；
- raw state与 nonactual lane的 access/admissibility policy；
- correction proposal、Canon review与 no-retroactive-rewrite authority；
- content-bound provenance、dependency与revision要求。

## 11.13 Authority Separation

Simulation authority产生 output；Actual-designation authority管理受治理 lane；Canon authority决定 commitment；source/evidence authority决定 admissibility；EHS authority管理 analysis；product authority决定 publication；qualification assessor评估各 subject。任何单一 AI/process 不得跨这些角色自生成、自审、自授 status。

## 11.14 Open Questions

1. **[Open Question]** Source Ecology/observation model 属于 world、EHS 还是独立 interface layer？
2. **[Open Question]** Canonical Timeline 与 qualified trace 各能进入 EHS 的哪些 domain？
3. **[Open Question]** raw hidden state、robustness、ensemble 与 counterfactual 对 EHS 的最小／最大 access 是什么？
4. **[Open Question]** EHS feedback 是否只可提出 research/model revision，还是存在受治理 correction proposal path？
5. **[Open Question]** 哪些 upstream changes触发 automatic invalidation，哪些只触发 human review？
6. **[Open Question]** 多 Actual branches是否允许；若允许，其 Canon与产品命名如何避免混淆？

---

# 12. DEC-V3-004 — EHS / AI Historiography Architecture

| Field | Content |
|---|---|
| **Decision ID** | `DEC-V3-004` |
| **Decision Level** | Historiographical Function / AI Operating Model / Trust and Assurance |
| **Question** | EHS 应承担何种 historical cognition / historiography function；AI 在其中可有何 autonomy、authority、permissions 与 reviewer role；如何建立实质独立性？ |
| **Subject Identity** | Future EHS architecture/operating subject 与 AI/human roles；不等同于当前 EHS 1.0 `ACTIVE` package status |
| **Decision Axis** | EHS functional scope、AI autonomy、AI authority、review independence、publication responsibility 五个轴 |
| **Depends On** | `META-V3-001`、`DEC-V3-006`、`DEC-V3-007`、`DEC-V3-009`；world/actor semantics参考 001/003 |
| **Blocks** | EHS Qualification、Historiographical Product Qualification、AI historiography claims、Final Specification的 EHS scope |
| **Status** | `RESTRUCTURED PROPOSAL — AUTHOR / EHS GOVERNANCE DECISION REQUIRED` |

## 12.1 Existing Evidence

### Existing Project Evidence

**[Existing Project Evidence]** EHS 1.0 现有 Design Intent 包含 10A–10L、O/E/A/N、Source Ecology、Evidence Horizon、Research Agenda、Red-Team、Synthesis Adjudication、Writer Firewall、composition/revision；禁止 raw state/evidence bypass 与 synthetic self-confirmation。（BC-04 §§1–3）

**[Existing Project Evidence]** `ACTIVE EHS` 当前表示 versioned methods、schemas、reference validators、artifacts与 pointers；未发现 resident end-to-end 10A–10L engine。EHRP evidence frontier狭窄且无 mature General History，这不是自动 defect。（BC-04 §§4–7, 10；BC-06 P2-EHS-002/008）

### Review Findings

**[Review Finding]** Red-Team/Writer Firewall machine contracts可 self-assert；reviewer identity/input hash/artifact binding、claim/evidence content binding、agent/model/tool/permission provenance 与 dependency-aware revision未建立；maturity vocabulary也不一致。（IAR-G EHS-01–06；IAR-R R-06/R-11）

**[Review Finding]** 不同 AI agent 名称、prompt 或 conversation 不能证明 independence；“最终由人承担”也不足以解决同源 bias、shared incentive 或形式签字。（IRB §§8.2, 8.5；IRB-V1-012）

## 12.2 Academic / Methodological Foundation

**[Academic / Methodological Foundation]** EFR `[E]` 记录 situated/socially accountable knowledge、distributed cognition、AI-assisted historical practice 与生成式 AI 的 hallucination/bias风险；是否把 AI 视为知识／责任主体存在实质争议。（EFR §§7.2–7.5）

**[Academic / Methodological Foundation]** EHS 八项认识义务、AI 作为受审计参与者、human/project accountability 与 non-omniscience 属于 EFR `[P]`；其临时 `ELBA Historiographical Subject` 展开未获权威接受。Baseline 中现有正式用法是 `Elba Historiographical System`。（EFR §§7.1, 7.6–7.8；BC-04 title/§1）

## 12.3 Orthogonal Option Matrix

| Axis | Candidate Options | Combination Rule | Core Risk |
|---|---|---|---|
| **EHS Functional Scope** | controlled writing workflow；evidence/analysis coordination；full historical cognition/historiography lifecycle | 可分阶段，但不得以 package ACTIVE冒充 higher function | procedural artifacts无实质 cognition |
| **AI Autonomy** | tool assistance；human-supervised task agents；bounded multi-agent workflow；autonomous historian | 与 function/authority分开决定 | autonomy laundering |
| **AI Authority** | proposal only；bounded analytical disposition；review recommendation；publication approval；Canon authority | 高风险权限可明确禁止；不能从 autonomy推出 | self-validation / responsibility loss |
| **Reviewer Independence** | self-attested；identity-separated；permission-separated；trust-domain/organizationally separated | independence是多维 profile，不是单一布尔值 | 同一过程自写自审 |
| **Publication Responsibility** | named human/project authority；collective board；autonomous publication | 与 drafting agent分开 | human rubber stamp或无人负责 |

## 12.4 Conditional Recommendation

**[ELBA Proposed Decision — CONDITIONAL PREFERENCE]** 若 DEC-V3-006 选择需要系统性 historiography 的 mission、DEC-V3-009 建立可执行的 provenance/admissibility boundary、META 定义 trust domains，则条件性偏好是：

- EHS 的目标 function 可定义为 **human-accountable historical cognition / historiography architecture**，覆盖 inquiry、evidence、claims、alternatives、review、synthesis、composition、publication与revision；
- AI 作为受权限、来源、模型／工具 provenance与审查约束的认知参与者；具体 autonomy level保持待作者决定；
- AI 默认只产生 proposals、candidate claims、analysis、review recommendations与drafts，不拥有 Canon authority；publication authority是否以及如何授予任何 AI 保持开放，但不得由本文件默认为允许；
- reviewer independence使用 identity、reviewed-input binding、non-overlapping authority、execution provenance、conflict/incentive disclosure、dissent preservation与不可自修改 review outcome 的组合标准；human label单独不充分；
- `Elba Historiographical System` 暂作为现有证据中的系统名称；本文件不采用 EFR 临时展开改名。

## 12.5 Candidate Functional Chain

1. 声明 historiographical present、question、scope、perspective与 evidence horizon；
2. 只读接收 DEC-V3-009 允许的 Canon/trace/evidence；
3. 执行 source criticism、silence/bias review、claim/evidence binding；
4. 区分 fact、inference、mechanism、causal strength、counterfactual与 dispute；
5. 生成 rival interpretations、negative evidence与 robustness questions；
6. 由实质独立 reviewer 执行 adversarial review；
7. 进行 synthesis adjudication，允许 `NO SYNTHESIS`；
8. 只有获准 narrative packet通过 Writer Firewall；
9. publication保留 edition、dependencies、dissent、supersession与 correction responsibility。

## 12.6 AI Authority Boundary

| Activity | Candidate AI Role | Required Independent/Human Governance | AI Must Not Self-grant |
|---|---|---|---|
| Retrieval/transcription/translation/entity linking | 执行并保留 source/tool/model provenance | source scope、error disposition、rights/privacy | source authenticity final verdict |
| Evidence organization / claim drafting | 候选 links、contradictions、gaps、claims | entailment、admissibility、uncertainty | historical fact status |
| Mechanism/counterfactual analysis | alternatives、sensitivity、consistency checks | causal strength、neighborliness、lane boundary | causal truth或probability |
| Red-Team assistance | 反例、bias、omission、inconsistency | independence、review acceptance、dissent | 审批自身 output |
| Synthesis/prose drafting | 依据批准 packet 起草 | maturity、publication、accountability | 修改 Canon、绕过 Firewall |
| Canon/Actual/world mutation | 无默认权限 | scope-correct Canon/world authority | 任何 Canon、reroll、branch replacement |

## 12.7 Consequences

- **收益：** EHS 可从 writing-only endpoint扩展为认识治理，而不把 AI 变成全知史家；现有 O/E/A/N 与 Firewall资产得到保留。
- **成本：** provenance、permissions、independence、dependency与 dissent治理显著增加；速度可能下降；`NO SYNTHESIS`需被接受。
- **禁止推论：** `multiple agents ⇒ independent review`；`human sign-off ⇒ substantive independence`；`schema-valid ⇒ epistemically qualified`；`EHS ACTIVE ⇒ operational AI historiography`。

## 12.8 Claim Impact

在 EHS function/autonomy/authority profiles 未获批并资格化前，只能称现有 EHS 为其证据所支持的 active methodology/artifact/validator system。不得声称 operational AI Agent historiography、autonomous historian或 independent AI Red-Team 已成立。

## 12.9 Qualification Impact

EHS Qualification 评估 exact operating subject、roles、permissions、provenance、O/E/A/N separation、review independence、maturity transitions与 revision propagation；Product Qualification另行评估具体产品。EHS PASS不自动传递给产品，human approval也不替代 EHS assurance evidence。

## 12.10 Reversibility / Supersession

EHS operating model可前瞻性改变，但旧 analyses/products保留其原 model/agent/horizon/dependency identity。autonomy或authority扩大属于 material subject change，应触发 EHS/profile/product re-review；不得静默把旧 batch artifacts重标为 agent outputs。

## 12.11 Evidence Needed to Close

- Project Author 对 EHS functional scope与正式名称的决定；
- intended AI autonomy、roles、permissions与 threat model；
- reviewer independence、human accountability与 conflict/dissent criteria；
- maturity vocabulary、review artifact binding、Writer Firewall与 publication authority；
- source/claim content identity、agent/model/tool provenance与 revision propagation；
- privacy、license与 reproducibility constraints。

## 12.12 Authority Separation

EHS mission由 Project Author/EHS governance决定；AI role/permission由 trust authority限定；source/evidence authority决定 admissibility；independent reviewer与authoring principal按批准 profile分离；publication authority承担公开责任；Canon authority完全独立。一个人类或 AI 可以承担多个低风险角色，但合并必须记录并限制相应 claims。

## 12.13 Open Questions

1. **[Open Question]** EHS 最终是 writing workflow、human-accountable cognition system，还是包含受限 autonomous agents 的组合？
2. **[Open Question]** historiographical present是固定、随 Canon frontier，还是每个产品声明？
3. **[Open Question]** AI reviewer independence需跨 model、permission principal、organization还是必须含 human dissent？
4. **[Open Question]** 谁是最终 historiographical approver、dissent owner 与 publication authority？
5. **[Open Question]** 多个相互竞争 EHS perspectives如何共存而不合并成唯一官方解释？
6. **[Open Question]** 哪些 agent/model/tool/prompt/retrieval provenance必须永久保存？
7. **[Open Question]** 上游 evidence/claim/Canon变化后，哪些 artifacts自动失效、重审或仅标 superseded？

---

# 13. DEC-V3-005 — Qualification Framework

| Field | Content |
|---|---|
| **Decision ID** | `DEC-V3-005` |
| **Decision Level** | Cross-cutting Qualification / Claim / Status Governance |
| **Question** | ELBA 如何分别定义、授予、限制、复核、暂停、撤销 Simulation、Historical World、Causal Model、EHS 与 Historiographical Product qualification，并防止 qualification、Canon 与 empirical truth相互冒充？ |
| **Subject Identity** | Exact qualification record/profile bound to subject、scope、question、version/environment、evidence、assessor与 validity；不存在无对象的总体 `V3 QUALIFIED` |
| **Decision Axis** | Framework structure、profile granularity、status vocabulary、assessor independence、validity/requalification、claim permissions 六个轴 |
| **Depends On** | Common semantics依赖 `META-V3-001`；具体 profiles分别依赖 DEC-V3-006/007/001/002/008/003/009/004 |
| **Blocks** | 所有 `qualified`、`historically sufficient`、`causally valid`、`EHS operational`、`product admissible` 与 package-level capability claims；不控制 Canon authority本身 |
| **Status** | `PROPOSED — QUALIFICATION GOVERNANCE / PROJECT AUTHOR DECISION REQUIRED` |

## 13.1 Existing Evidence

### Existing Project Evidence

**[Existing Project Evidence]** 既有项目正确区分 HWS/Capability/platform qualification、valid actual output、Freeze/Canon、EHS/package status与 historical product；technical PASS不自授 Canon。（BC-01 §§4, 9；BC-02 §2；BC-03 §3；BC-04 §3）

### Review Findings

**[Review Finding]** controller 41-file qualified subject 与 current 40-file runtime 的差异、doctor 对 drift失明及 cached `ALREADY_QUALIFIED` 语义表明 qualification label可与 live subject脱离。（BC-03 §5；BC-06 P2-CTRL-001/003；IAR-G GOV-01；IAR-R R-07）

**[Review Finding]** HWS evidence强覆盖 replay/integrity但不资格化 Global historical/causal validity；EHS package qualification不证明 end-to-end agent operation或每个 product合格。（IAR-G HWS-GCM-05, EHS-01/02；IAR-R R-06/R-12）

**[Review Finding]** v1.0 多处使用 qualification语言却缺少 subject、scope、assessor、validity、revocation、non-transitivity与 claim permissions；IRB将此判为 critical omission。（IRB §§4–5, 8.5；IRB-V1-002）

## 13.2 Academic / Methodological Foundation

**[Academic / Methodological Foundation]** EFR `[E]` 的 simulation epistemology与 ABM validation文献综合不支持单一统计量确认复杂社会模拟；生成充分性、determinism、historical fit、causal validity与 narrative quality是不同主张。（EFR §§6.1–6.2, 6.7）

**[Academic / Methodological Foundation]** EFR 的最低资格矩阵和 MSC 联合 gate属于 `[P]`，不能直接成为 qualification law；本 DEC 对其重新分层并保留 owner authority。（EFR §§1.2, 8.3–8.4）

## 13.3 Framework Options

| Option | Same-axis Framework Structure | Strength | Risk | Disposition |
|---|---|---|---|---|
| **A — Single Umbrella Qualification** | 一个 `V3 QUALIFIED` 覆盖所有层 | 简单 | category error、transitive PASS、subject ambiguity | `NOT PREFERRED`；未由本文件正式拒绝 |
| **B — Layered Non-transitive Profiles** | 五类 profile分别绑定 exact subject/scope/question/evidence/assessor/claims，通过 dependencies连接但不替代 | 可精确控制 claims与失效 | 治理成本高 | `CONDITIONAL PREFERENCE` |
| **C — Entirely Question-specific Without Common Semantics** | 每个问题自建 qualification | 灵活 | status/claim不可比较，同名 PASS漂移 | 可作为 B 的 profile层，不能替代 common semantics |

## 13.4 Conditional Recommendation

**[ELBA Proposed Decision — CONDITIONAL PREFERENCE]** 偏好 Option B，并允许 question-specific criteria 作为 profile实例。共同语义可以先决定，但任何具体 PASS必须等待其 subject/criteria owner DEC关闭并完成独立 assessment。

候选核心规则：

1. qualification是 **subject-、scope-、question-、version-、environment-、time- 与 evidence-bound** 的治理判断；
2. qualification **非传递**；dependency满足只允许进入下一审查，不自动产生下一 PASS；
3. qualification **不等于 Canon**；Canon可要求 qualifications作为前置，但必须由独立 Canon authority决定；
4. qualification **不等于 empirical truth**；对反事实 post-frontier trajectory尤其不得宣称地面真值；
5. qualification记录必须声明 allowed/prohibited claims、limitations、failed/not-assessed dimensions；
6. subject、criteria、evidence、environment、authority、trust root或material dependency变化可触发 suspension/requalification/revocation；
7. status recorder不能凭写入能力创造 verdict；Project Author acceptance、independent assessment与 Canon commitment各自保持作用域。

## 13.5 Common Qualification Record

| Required Field | Candidate Semantics |
|---|---|
| **Qualification subject** | exact named subject、component composition、versions/bytes/schemas/environment/branch/lane |
| **Scope / intended use** | research question、world/time/resolution、mechanisms、users、excluded uses |
| **Criteria** | controlling criteria set、version、owner与 authority basis |
| **Evidence** | content identities、methods、coverage、independence、unknowns、conflicts与 evidence cut-off |
| **Assessor / reviewer** | identity、role、permissions、independence profile、conflicts、dissent |
| **Verdict / status** | approved vocabulary、limitations、failed/not-assessed dimensions；避免单一裸 `PASS` |
| **Claim permissions** | exact allowed wording、required qualifiers、explicit prohibited inferences |
| **Validity** | start/end或 event-triggered validity；subject/evidence/criteria horizon |
| **Requalification** | triggers、scope、required evidence、dependency propagation |
| **Revocation / suspension** | authority、grounds、effective time、restore/clone/rollback semantics |
| **Supersession** | predecessor/successor identity、old claims/products disposition |
| **Dependencies** | upstream profiles与 downstream artifacts needing review |

## 13.6 Five Qualification Profiles

| Qualification Class | Exact Candidate Subject | Governing Question | Evidence Families | Permitted Claim Type | Explicit Non-inference |
|---|---|---|---|---|---|
| **Simulation Qualification** | engine + capability + execution/control/runtime environment in declared scope | 是否按声明 semantics、contracts、failure behavior、determinism/replay、trace integrity执行？ | subject identity、runtime/environment、contracts、replay、errors、trace/checkpoint、live conformance | “在 envelope内技术执行符合声明” | 不推出 historical plausibility、world sufficiency、causal validity、Canon或 product admissibility |
| **Historical World Qualification** | declared world baseline/campaign across state、inheritance、actors、institutions、constraints、observation boundary与time scope | 是否达到 DEC-V3-001/007/008 的 world minimum？ | inheritance、ontology、resolution、dynamic consequences、unknown、observation separation、scope | “在声明用途／范围达到 historical-world criteria” | 不推出某一 causal mechanism真实、某一 Actual最可能或 product成熟 |
| **Causal Model Qualification** | specified mechanisms、dependency/timing、interfaces、resolution、questions | 对哪些问题、以何种强度支持 causal/counterfactual claim？ | mechanism basis、alternatives、counterfactuals、sensitivity、order/lag、boundary closure、identification limits | “对指定 question支持限定 causal claim” | 不由 replay、Actual或 model-conditioned frequency自证；不推出 world/product PASS |
| **EHS Qualification** | exact EHS operating subject、roles、permissions、workflow与authority scope | 是否真实执行 epistemic duties、O/E/A/N boundaries、review independence与revision responsibility？ | source/claim lineage、permissions、agent provenance、review artifacts、maturity、dissent、dependency invalidation | “EHS subject在声明 scope按批准 operating model运行” | 不推出每个 product合格，不授 Canon，不证明 simulation |
| **Historiographical Product Qualification** | specific product/edition/horizon/question/claims/evidence/review packet | 产品是否在声明 evidence horizon和 interpretation scope内可发布？ | claim-evidence entailment、labels、uncertainty、alternatives、silence/perspective、review、edition/dependency | “具体产品在限定 scope可发布／使用” | 不反向验证 model，不把 narrative变 Canon，不使 competing interpretation失效 |

## 13.7 Non-transitivity and Claim Map

| Source Status | Does Not Automatically Produce | Reason |
|---|---|---|
| Simulation Qualified | Historical World Qualified | execution correctness不证明 ontology/inheritance/observation充分 |
| Historical World Qualified | Causal Model Qualified | worldhood不证明指定 mechanism或 identification |
| Causal Model Qualified | Actual/Canon | causal support不选择 world commitment |
| Any Qualification | Canon | qualification authority与 Canon authority不同 |
| Canon | Empirical Truth | Canon是项目治理承诺，不是现实世界验证 |
| Canon | EHS/Product Qualified | factual commitment不证明 evidence admissibility、review或 narrative quality |
| EHS Qualified | Product Qualified | operating system合格不保证每个产品 |
| Product Qualified | Simulation/Causal Qualified | narrative/product不能反向自证上游模型 |
| Multiple Partial PASS | Overall `V3 QUALIFIED` | qualification不可由投票或聚合自动传递 |

## 13.8 Candidate Status Vocabulary

**[ELBA Proposed Decision]** 候选共同状态为：`NOT_ASSESSED`、`ASSESSMENT_IN_PROGRESS`、`PASS_WITH_SCOPE`、`CONDITIONAL`、`PARTIAL`、`FAILED`、`SUSPENDED`、`REVOKED`、`SUPERSEDED`、`EXPIRED`。是否所有 profiles均允许所有状态仍需决定；状态必须伴随 scope/claims，而不是裸标签。

## 13.9 Requalification / Revocation Triggers

候选 triggers包括：subject bytes/version/schema/environment改变；META trust/authority改变；frontier/Day-0/correction改变；world scope/resolution/actor/causal semantics改变；criteria/evidence更新；assessor independence失效；EHS source/claim dependency改变；clone/restore/branch mismatch；新 evidence揭示原 verdict不再成立。触发不一定自动等于 FAIL，但至少要求明确 disposition。

## 13.10 Consequences

- **收益：** 防止 technical PASS、Canon、historical plausibility、causal support与 historiographical admissibility混为一体；可精确限制 public claims。
- **成本：** profiles、validity、dependency、revocation与 reassessment治理复杂；同一 subject可能同时有不同状态。
- **禁止推论：** 任何资格的传递式升级；`qualified once ⇒ qualified forever`；`Project Author accepted ⇒ independently qualified`；`qualified ⇒ empirically true`。

## 13.11 Claim Impact

每个 claim必须同时绑定 qualification class、subject、scope、question、resolution、validity与 limitations。不得使用无修饰的 `V3 QUALIFIED`。对外词汇至少区分 technical conformance、historical-world sufficiency、causal support、Canon commitment、EHS conformance与 product admissibility。

## 13.12 Qualification Impact

本 DEC定义 qualification common semantics与 profile候选；它不执行 assessment、不生成 verdict、不改变已有 qualification、Freeze或 Canon。任何旧 status是否与新框架兼容，只能由 scope-correct reconciliation/requalification决定，不能追溯自动重标。

## 13.13 Reversibility / Supersession

Framework可由 qualification governance前瞻性 supersede；旧 records保留原 criteria/version与 claims。新规则不得自动撤销或洗白旧 status；需逐 profile说明 grandfathering、reassessment或 supersession。

## 13.14 Evidence Needed to Close

- META 的 subject/authority/trust roles；
- 五类 profile的 criteria owners与 intended uses；
- assessor independence标准、status vocabulary与 dissent policy；
- validity、requalification、revocation、restore/clone/branch rules；
- claim taxonomy与公开表述；
- current existing qualification如何被 scope-correct reconciliation，而非由本草案重判。

## 13.15 Authority Separation

| Function | Candidate Separation Rule |
|---|---|
| Criteria definition | 由 architecture/domain/qualification governance明确拥有；不得由被评 subject单方定义 |
| Evidence production | 可由 implementation/run/research主体产生，但须保留 provenance与 conflict |
| Independent assessment | 与 subject producer在 identity、permissions、review input与 outcome control上达到批准的 independence profile |
| Project acceptance | 表示 project commitment，不替代 independent verdict |
| Status recording | 只能记录有权 verdict；不能自行提升、恢复或撤销 |
| Suspension/revocation | 由明确 authority按 grounds/effective scope执行，并保留 appeal/dissent（如获批准） |
| Canon decision | 独立作用域权威；qualification既不是充分也不是替代 |

## 13.16 Open Questions

1. **[Open Question]** 五类 qualification是否都允许 `PARTIAL/CONDITIONAL`，还是某些只能 pass/fail/not-assessed？
2. **[Open Question]** validity由 subject change、固定期限、question horizon还是 continuous monitoring控制？
3. **[Open Question]** Historical World与 Causal Model qualification如何避免重复而又不互相替代？
4. **[Open Question]** 独立 assessor需跨组织／人员／模型／permission principal到何种程度？
5. **[Open Question]** Project Author acceptance与 independent verdict冲突时，各自影响哪些 claims/status？
6. **[Open Question]** 人工外部史家使用同一 evidence生成产品时，是否需要 qualified EHS，还是可走独立 product path？
7. **[Open Question]** 现有 qualification labels如何迁移或保持 legacy scope，而不重写历史？

---

# 14. Candidate V3 Invariants and Owner Rebinding

以下条目保留 v1.0 的 V3-P01 至 V3-P12 标识，全部降格并重绑定为 **candidate invariants**。它们既不是 Canon，也不是批准 principle。Owner DEC 未获批时，条目不生效；即便 owner DEC 获批，也须由批准文本明确接受该 invariant。

| ID | Candidate Invariant | Primary Owner DEC | Supporting / Affected DEC | Foundation Type | Claim / Qualification Consequence | Status |
|---|---|---|---|---|---|---|
| **V3-P01** | World / Actor Cognition / Evidence / Explanation Separation | `DEC-V3-009` | 001, 004, 005, 007 | Existing layer boundary + EFR `[P]` | 禁止跨层 claim laundering；影响 World/EHS/Product profiles | `CANDIDATE` |
| **V3-P02** | Historical Inheritance | `DEC-V3-007` | 001, 003 | Existing Reality Inheritance + EFR `[P]` | 绑定 Day-0/frontier/branch；影响 Simulation/World profiles | `CANDIDATE` |
| **V3-P03** | Scope-and-Interface Causal Closure | `DEC-V3-002` | 006, 008 | EFR `[P]` + current closure gaps | 限制 Global/causal claims；影响 Causal profile | `CANDIDATE` |
| **V3-P04** | Resolution Governance | `DEC-V3-008` | 001, 002, 003, 004, 005 | EFR `[P]` + resolution asymmetry | 要求 resolution/evidence ceiling；影响四类 profiles | `CANDIDATE` |
| **V3-P05** | Conditional and Evolving Agency | `DEC-V3-003` | 001, 002, 007 | EFR `[P]` + actor gaps | 禁止把 current actor records称 evolving agents | `CANDIDATE` |
| **V3-P06** | Institutions as Historical Mediators | `DEC-V3-003` | 001 | EFR `[E]/[P]` distinction | institution不自动人格化；影响 Actor/World profiles | `CANDIDATE` |
| **V3-P07** | Multiple Historical Temporalities | `DEC-V3-001` | 006, 007, 008 | EFR `[E]` baseline + `[P]` adaptation | 限制 single-tick历史 claim | `CANDIDATE` |
| **V3-P08** | Evidence Ceiling and UNKNOWN Discipline | `DEC-V3-008` | 005, 007, 009 | Existing UNKNOWN/fail-closed + EFR `[P]` | 精度/claims不得超过 evidence；影响全部 profiles | `CANDIDATE` |
| **V3-P09** | Observation Is Historical | `DEC-V3-009` | 001, 004 | EFR `[E]/[P]` + EHS Source Ecology intent | trace/record/admissibility分离；影响 World/EHS/Product | `CANDIDATE` |
| **V3-P10** | No Self-Promotion / No Self-Validation | `DEC-V3-009` | 004, 005, META | Existing Actual≠Canon + IAR risks | simulation/AI/product不自授 status；影响全部 claims | `CANDIDATE` |
| **V3-P11** | Authority and Reviewer Independence | `META-V3-001` | 004, 005, 009 | Existing authority separation + review finding | identity/permission/provenance/dissent约束 | `CANDIDATE` |
| **V3-P12** | Claim–Scope Proportionality | `DEC-V3-005` | all DEC | Review finding + EFR `[P]` | claim绑定 profile/scope/validity；禁止裸 PASS | `CANDIDATE` |

---

# 15. Architecture Coherence, Risks and Trade-offs

## 15.1 Coherence Findings

**[Review Finding]** 重构后的候选架构具有以下非批准的逻辑关系：

- Research Objective 提供 materiality、horizon、mode 与 intended use，避免 scope/actor/EHS自我定义用途；
- Foundational Boundary 提供 inheritance、UNKNOWN、knowledge与 authority handoff，避免下游各自重造 Day-0；
- Historical World Definition 规定 world process，不再以 EHS product给自己资格；
- Scope/Causal Closure 与 Resolution 分开：前者决定责任边界，后者决定各维细度；
- Actor Architecture在 scope/resolution内决定谁行动及如何跨时保持 identity；
- Pipeline独立控制 Actual/Canon/Observation/Evidence/EHS/Product；
- EHS/AI只消费获准 interface，不反向定义 world truth或 Canon；
- Qualification对上述 subjects分别评估，不从依赖关系产生传递 PASS。

残余相互作用仍需治理，而非被假装消除：actor agency会改变 materiality，scope/resolution也决定 actor显式程度；research charter应允许有界迭代，但每次改变必须生成新 decision/profile identity。

## 15.2 Risk Register

| Risk | Upstream Evidence | Candidate Owner Response | Trade-off / Residual Question |
|---|---|---|---|
| **Over-modeling** | 大量 qualified unknown、resolution asymmetry（BC-05）；Global-scale envelope未证明（IAR-G HWS-GCM-06） | DEC-V3-006/008：question-first、causal lower bound、evidence ceiling、stop disposition | 谁能认定细化不再增加解释力？ |
| **False certainty** | replay/integrity强但 historical/causal qualification有限；R-12 | DEC-V3-005/009：非传递 qualification与 typed claims | 对外词汇如何简明而不误导？ |
| **Game-like simulation** | fixed role menus、static preferences、generic composite behavior（ACT-04/07） | DEC-V3-003：conditional agency、institutional mediation、cost/path dependence | 哪些简化仍保留历史机制？ |
| **Uncontrolled complexity** | global actors/networks/multiple clocks/adaptive resolution/AI dependencies | DEC-V3-006/002/008：question scope、interfaces、heterogeneous resolution；不预选 topology | 何时扩大 scope，何时缩小 question？ |
| **AI self-validation** | EHS contracts可 self-assert review/firewall；R-06 | DEC-V3-004/005/009：substantive independence、artifact binding、permission/provenance/dissent | AI reviewer可否拥有任何最终 disposition？ |
| **Trust-root inversion** | Canon delivery可能重绑定 control-plane roots；R-01/GOV-02 | META-V3-001：明确 trust direction与 immutable roots | 实际 external signing/host threat model未知 |
| **Qualification drift** | 41-file qualified vs 40-file runtime；R-07/GOV-01 | META + DEC-V3-005：exact subject/live conformance/requalification | 本文件不重判当前 qualification |
| **Hidden causal order** | manifest order决定 same-month causality；HWS-GCM-03/04/R-03 | DEC-V3-002 causal profile criteria；必要时形成后续 timing/dependency DEC | 当前 order是否有独立历史依据未知 |
| **Identity fracture** | office/political transition与 actor binding可能分离；R-04 | DEC-V3-003 cross-layer lifecycle invariants | endogenous vs governed transition ownership未决 |
| **Epistemic freshness ambiguity** | Broad Prior content不变而 observation month前进；ACT-05/R-05 | DEC-V3-003/009区分 content time、observation time、belief status | 现有 consumer行为与 future contract待审 |
| **Stale historiography** | claim refs不 content-bound、revision无传播；R-11 | DEC-V3-004/009/005 dependency与 product re-review | automatic invalidation与 human review边界未决 |
| **Core bias** | 当前 Europe lineage可能被误作永久本体；IRB-V1-013 | DEC-V3-006/002：question-defined core + bias review | 是否存在 project-level persistent core未决 |

## 15.3 Explicit Trade-off Boundaries

**[ELBA Proposed Decision]** 下列不是已批准原则，而是提交作者判断的 trade-off categories：

- **不可由性能指标替代的候选边界：** identity/provenance、Actual/Canon分离、actual/nonactual lanes、UNKNOWN、claim/qualification非传递、no retroactive raw-output rewrite、review不能自授 independence。
- **可选择但必须记录的变量：** primary research object、world scope、topology、core selection、resolution vector、actor decomposition、evolution authority、EHS function、AI autonomy、review cadence与计算规模。
- **不能由本文件解决的矛盾：** causal sufficiency超过 evidence ceiling；continuation与explanation/prediction冲突；organizational independence超出项目资源；Foundational correction影响既有 branch/Canon。

---

# 16. Recommended Governance Decisions

以下是作者／适格权威需要正式决定的 docket，不是本草案替他们作出的决定。

| Governance Step | Required Decision | Minimum Disposition Needed | Stop If Unresolved |
|---:|---|---|---|
| 1 | `META-V3-001`：V3 subject、namespace、trust、authority、status lifecycle | `ACCEPT / AMEND / DEFER / REJECT` with exact scope | 不得批准任何整体 V3 architecture/qualification claim |
| 2 | `DEC-V3-006`：primary research object、secondary modes、priority、horizon | 明确作者选择，不接受“全部同等”作为替代 | 002/003/004具体 pattern保持 conditional |
| 3 | `DEC-V3-007`：exact frontier、inheritance、UNKNOWN、future leakage、correction/branch | 逐 clause disposition | 不得宣称统一 V3 boundary contract |
| 4 | `DEC-V3-001`：worldhood breadth与 Interpretation placement | 选择/修订 A-axis与 B-axis | 不得定义 Historical World profile |
| 5 | `DEC-V3-002`：scope/closure语义、materiality、core/topology treatment | 按正交轴分别决定 | 不得新增 Global/causal closure claim |
| 6 | `DEC-V3-008`：八维 resolution、causal/evidence conflict与 authority | 明确 vector/stop/escalation policy | 不得使用 `full resolution`或升级 claims |
| 7 | `DEC-V3-003`：agency/decomposition/evolution/identity axes | 按 action/event classes决定 | 不得声称 evolving historical agents |
| 8 | `DEC-V3-009`：concepts、lanes、admissibility、clocks、feedback/no rewrite | 批准或修订 interface contract | 不得让 EHS/raw/nonactual跨层升级 |
| 9 | `DEC-V3-004`：EHS function、AI autonomy/authority、review independence、publication | 每轴独立 disposition | 不得声称 operational AI historiography |
| 10 | `DEC-V3-005`：common semantics与五类 profiles/claims | common semantics可先决；profiles按 owner DEC逐项关闭 | 禁止裸 `V3 QUALIFIED` 或 qualification transitivity |
| 11 | Candidate V3-P01–P12 | 逐项 `ACCEPT / AMEND / DEFER / REJECT`并绑定 owner DEC | 未批准条目不成为 principle |
| 12 | Architecture change / compatibility / requalification policy | 决定是否形成后续独立 DEC；覆盖 schema/version/migration/dependency evolution | 在该 policy关闭前不得授权 Final Specification |

## 16.1 Required Author Disposition Form

| Field | Required Content |
|---|---|
| Decision reference | exact `META/DEC/V3-P` identifier与 version |
| Disposition | `ACCEPT / ACCEPT_WITH_AMENDMENTS / DEFER / REJECT` |
| Approved text | 被接受的精确 normative text；不能只写“同意方向” |
| Subject / scope | architecture subject、time/world/question、component domains |
| Authority basis | decision maker 与 scope-correct authority basis |
| Dependencies | 已关闭、保留或显式豁免的前置；豁免理由 |
| Claims | 允许／禁止表述与 qualification requirements |
| Consequences accepted | 成本、限制、风险与不可推论 |
| Open questions retained | owner、所需 evidence、复核点 |
| Supersession | 对 v1.0/v1.1 draft、旧 decisions、profiles/products的影响 |
| Next authorization | 是否仅允许下一决策阶段；不得默认为 specification/implementation authority |

## 16.2 Deferred Architecture Docket

**[Review Finding]** Independent Review 的 GOV-05、DEC-15/16 与 IRB §4.2 指出 cross-component compatibility、schema migration、EHS dependency propagation及 requalification policy仍缺失。用户本轮没有授权制定 Implementation/Migration Plan，因此本文件不形成该方案。

**[ELBA Proposed Decision]** 在授权 Final Architecture Specification 之前，应由另一个 scope-correct decision record决定：architecture/schema/model changes如何分类；component compatibility如何声明；哪些 changes触发 requalification、branch/supersession、EHS/product invalidation；如何保存旧 subject/claims。当前状态：`OPEN — NOT DECIDED IN v1.1`。

---

# 17. Consolidated Open Questions

以下跨 DEC 问题仍未关闭；各 DEC 内的详细问题继续有效。

## 17.1 Mission, Subject and Authority

1. V3 的 exact governed subject与 component/version composition是什么？
2. Project Author、architecture authority、qualification criteria owner、independent assessor、status registrar、Canon authority与 publication authority如何分离？
3. primary research object与冲突优先级是什么？
4. external signing、host identity、clone/restore、revocation与 package trust是否存在，适用何种 scope？

## 17.2 Frontier, World and Scope

5. 1890-12-31 / 1891-01-01 的 inclusive/exclusive 与 multi-clock semantics是什么？
6. Foundational correction何时改变 branch/Day-0，何时只形成 provenance addendum？
7. Interpretation 是 world existence的组成、full ELBA research architecture的必要伙伴，还是可选 output？
8. 哪些 external actors/systems/networks/relationships 对优先问题 material？
9. 是否存在 persistent core；若存在，如何避免 Europe-core bias？
10. causal closure的 materiality threshold由谁按何种 claim class决定？

## 17.3 Resolution and Actors

11. causal lower bound超过 evidence ceiling时谁有权缩小问题／降低 claim？
12. heterogeneous/adaptive resolution如何保持 cross-scale identity、conservation与 observation consequences？
13. polity agency是否按 domain qualification；person/office/org何时必须展开？
14. succession、revolution、union、secession、annexation与 occupation的 lifecycle ownership是什么？
15. interest/value/identity evolution的历史允许范围与证据要求是什么？

## 17.4 Pipeline, EHS and AI

16. Observation/Source Ecology的架构 owner是谁？
17. raw state、Actual trace、Canon、ensemble、counterfactual与 benchmark各能以何种身份进入 EHS？
18. EHS feedback是否只形成 proposal；任何 correction path如何保证不 retroactively rewrite Actual/Canon？
19. EHS target function与 AI autonomy/authority level是什么？
20. substantive reviewer independence最低需跨哪些 identity、permissions、models、organizations与 human dissent？
21. 谁承担 publication、dissent、correction与 retraction responsibility？

## 17.5 Qualification and Evolution

22. 五类 profiles的 exact criteria、status vocabulary、validity与 assessor是谁？
23. partial/conditional/not-assessed如何向 public claims呈现？
24. existing qualification labels如何保持历史 scope，并与新 common semantics reconciliation？
25. architecture/schema/model/EHS changes如何触发 compatibility review、requalification与 downstream invalidation？
26. qualification与 Canon/Project Author acceptance冲突时，各自影响什么而不能影响什么？

---

# 18. Package Stop Condition

本 v1.1 草案完成且仅完成：

- 基于已核验的 v1.0、v1.1 Review、EFR、Baseline Consolidation 与 Independent Architecture Review重构 decision architecture；
- 保留并拆分 DEC-V3-001 至 004；新增 DEC-V3-005 至 009 与 META-V3-001；
- 响应 IRB-V1-001 至 IRB-V1-013，但不宣称治理关闭；
- 建立 decision hierarchy、orthogonal option matrices、Depends On/Blocks、claim/qualification/reversibility/authority fields；
- 将所有旧 Option B降为 conditional preference；
- 将 V3-P01 至 P12重绑定 owner DEC并保持 candidate status；
- 保留 open questions、risks、authority separation与 deferred compatibility docket。

本文件没有：

- 批准任何 META、DEC、Option、profile、invariant或 claim；
- 修改或扩展 Foundational Canon、Simulation Frontier、Actual或 Canon；
- 判定任何现有 qualification有效、无效、撤销或继承；
- 运行 simulation、qualification、requalification、Freeze或 Canon action；
- 生成 Final Architecture Specification、Implementation Plan、Migration Plan、Code Design或代码；
- 修改任何工程文件。

**DRAFT COMPLETE — STOP FOR PROJECT AUTHOR / SCOPE-CORRECT ARCHITECTURE GOVERNANCE DECISION**
