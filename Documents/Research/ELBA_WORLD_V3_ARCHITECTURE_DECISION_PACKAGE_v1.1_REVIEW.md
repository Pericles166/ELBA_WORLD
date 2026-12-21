# ELBA WORLD V3 Architecture Decision Package v1.0 — Independent Review Report

**文件名：** `ELBA_WORLD_V3_ARCHITECTURE_DECISION_PACKAGE_v1.1_REVIEW.md`  
**审查日期：** 2026-08-24  
**审查角色：** ELBA WORLD V3 Architecture Decision Package Independent Review Board  
**被审查文件：** `ELBA_WORLD_V3_ARCHITECTURE_DECISION_PACKAGE_v1.0.md`  
**被审查文件 SHA-256：** `9b7e62b59e966f1549b264596b449d546f6202038c897603cb99159c1370b99a`  
**文档性质：** Independent Architecture Review Report  
**状态：** `REVIEW COMPLETE — MATERIAL REVISION REQUIRED`  
**权威效力：** `NON-CANON / NON-APPROVAL / NON-IMPLEMENTATION / NON-CODE`

> **审查边界**  
> 本 Board 不是 v1.0 的作者，不是 Project Author，不是批准者，也不是实现者。本报告只审查 v1.0 的决策覆盖、层级、依赖、概念一致性与治理风险；不修改 Canon，不批准任何 Proposed Decision，不制定 Implementation Plan，也不假设任何未在被审查文件中声明的能力。

> **证据边界**  
> 本轮直接证据仅为被审查文件本身。v1.0 引用了 Architecture Review、Independent Review 与 Epistemological Foundation 等上游材料；本 Board 将这些引用视为 v1.0 的内部论证结构，不在本轮重新核验那些上游文件。因此，本报告可以判断 v1.0 是否完整、一致、过早收敛或层级错误，但不重新认证其底层事实。

## Review Vocabulary

| 标签 | 含义 |
|---|---|
| **[Observed in v1.0]** | 可直接在被审查文件中定位的结构、陈述、遗漏或关系 |
| **[Review Finding]** | Board 从 v1.0 内部结构得出的独立审查判断；不是项目批准决定 |
| **[Revision Proposal]** | 建议 v1.1 草案如何重构；不是最终 v1.1 文本 |
| **[Open Question]** | 仍须由 Project Author 或 scope-correct authority 关闭的问题 |

---

# 1. Executive Review Summary

## 1.1 Overall Disposition

**[Review Finding]** v1.0 是一份高质量的概念综合与治理草案：它清楚维持了 Existing Project Evidence、Academic / Methodological Foundation、ELBA Proposed Decision 与 Open Question 的边界；没有自行授予 Canon、V3 approval 或 implementation authority；并且准确抓住了 Historical World、Global Causal Scope、Dynamic Actor 与 EHS/AI Historiography 四个核心问题域。

**[Review Finding]** 但是，v1.0 **尚不适合被 Project Author 作为一个完整决策包直接逐项批准**。主要原因不是措辞不足，而是决策层级与顺序存在结构性缺口：

1. 在尚未决定“ELBA WORLD 到底研究什么”之前，v1.0 已选择或偏好具体 world-scope、actor 和 EHS 方向；
2. 在尚未建立独立 Qualification Framework 之前，v1.0 已大量使用“资格”“qualified”“historical-world sufficiency”等语言；
3. 1814–1890 Foundational Canon 与 1891-01-01 Simulation Frontier 只作为背景不变量出现，没有成为控制 inheritance、Day-0、future leakage、post-frontier authority 与 evidence regime 的独立架构决策；
4. Simulation → Actual/Canon → Observation/Evidence → Interpretation/Product 的跨层 pipeline 只在 DEC-V3-004 内部被局部描绘，没有独立的 admissibility、provenance、clock 和 feedback boundary；
5. 多个 Option 表比较的不是同一决策维度，因此“选择 Option B”并不构成逻辑上完整的架构选择。

**Independent Review Disposition：**

> `V1.0 IS SUITABLE AS REVISION INPUT, BUT NOT DECISION-COMPLETE.`  
> `DO NOT CONVERT ITS RECOMMENDATIONS INTO APPROVED ARCHITECTURE WITHOUT A MATERIAL v1.1 REVISION.`

该 disposition 是审查意见，不是项目权威状态。

## 1.2 Direct Answers to Decision Coverage Questions

| Review Question | Board Answer |
|---|---|
| 哪些 DEC 应保留？ | **DEC-V3-001 至 DEC-V3-004 的问题域全部保留。**保留的是问题域，不是 v1.0 的全部推荐文本或 Option B 选择。 |
| 哪些 DEC 应拆分？ | **001、002、003、004 均需不同程度拆分。**其中 002 与 004 的 Option 轴混淆最严重；001 的定义与 qualification 必须分离；003 的 agency attribution 与 evolution/lifecycle 应分离。 |
| 哪些 DEC 应合并？ | **不建议合并 001–004 中任何两个完整 DEC。**应合并的是散落内容：qualification/claim taxonomy 归入 DEC-V3-005；pipeline 条款归入独立跨层 DEC；重复 principles 归回其 owner DEC。 |
| 哪些 DEC 缺失？ | 至少缺少 **DEC-V3-005 Qualification Framework、DEC-V3-006 Research Objective / Historical Question Framework、DEC-V3-007 Foundational Canon Boundary**。此外还缺少 V3 system subject/trust/authority meta-decision、Resolution Governance 独立决策以及跨层 pipeline/provenance 决策。 |

## 1.3 Severity Summary

| Severity | Count | Principal Meaning |
|---|---:|---|
| **Critical** | 2 | Research objective 与 qualification framework 缺失，使现有选择缺少用途依据和有效判准 |
| **High** | 7 | Canon/frontier boundary、Option 轴、pipeline、authority、循环依赖与过早收敛问题 |
| **Medium** | 4 | 方法论到工程原则的转换、decision record 字段、human-accountability 假设与 core bias |

---

# 2. Decisions Retained

## 2.1 Retention Does Not Mean Approval

**[Review Finding]** v1.0 的四个 DEC 都对应真实且不可由别项替代的架构问题，因此不应删除。Board 仅认可其作为 **decision subjects** 的必要性，不认可其推荐结果已具备批准条件。

| Existing DEC | Retention Decision | Retained Core Question | Required Boundary Correction |
|---|---|---|---|
| **DEC-V3-001 Historical World Definition and Sufficiency** | **RETAIN** | 什么条件使系统具有 experimental historical-world 的概念资格？ | 只保留定义与必要性质；把 qualification status、评估程序和 claim permission 移交 DEC-V3-005；重新审查 Interpretation 是否属于 world qualification 的联合门槛 |
| **DEC-V3-002 Global Historical Scope and Causal Closure Policy** | **RETAIN** | 如何对声明范围内的全球关系、外部原因与反馈承担责任？ | 不再把 coverage、closure mechanism、execution topology 和 resolution 放在同一 Option 表中；在 DEC-V3-006 关闭前不得选择具体 baseline pattern |
| **DEC-V3-003 Dynamic Historical Actor Model** | **RETAIN** | 哪些实体在何种领域取得 agency，以及 actor 如何跨时演化？ | 分离 actor ontology/agency attribution 与 evolution/lifecycle；具体分辨率受 DEC-V3-006 和 Resolution Governance 约束 |
| **DEC-V3-004 EHS and AI Historiography Architecture** | **RETAIN** | EHS 承担何种 historiographical function；AI 在其中有何权限与问责边界？ | 分离 EHS functional scope 与 AI autonomy/authority；把 simulation-to-observation cross-layer contract 移出 EHS 内部设计 |

## 2.2 Merge Review

**[Review Finding]** 不存在充分理由将 DEC-V3-001、002、003、004 中任何两个完整合并：

- world definition 不等于 global scope；
- global scope 不等于 actor ontology；
- actor architecture 不等于 historiography architecture；
- EHS 不能反向定义 HWS world ontology 或 Canon authority。

**[Revision Proposal]** 下列散落内容应合并到明确 owner：

| v1.0 中的散落内容 | 建议归属 |
|---|---|
| DEC-V3-001 的“partial qualification”、各 DEC 的 qualified claim、V3-P12、GOV-V3-013 | **DEC-V3-005 Qualification Framework** |
| GOV-V3-001 的 V3 subject/namespace/supersession | 提升为 **V3 System Subject, Version and Trust Boundary meta-decision**，不能只留在 governance checklist |
| DEC-V3-001 的 Observation/Interpretation、DEC-V3-004 的 World/Canon interface、V3-P01/P09/P10 | 合并到独立 **Simulation–Observation–Canon–Historiography Interface and Provenance Decision** |
| DEC-V3-002 内的 resolution rules、V3-P04、GOV-V3-005/006 | 合并到独立 **Resolution Governance Decision** |
| 各处重复的 no self-promotion/no self-validation | 由 DEC-V3-005 与 cross-layer pipeline 共同引用一个经批准的 invariant；不在多处各自重新定义 |

---

# 3. Decisions Requiring Split

## 3.1 Split Register

| Existing DEC | Current Conflation | Required Split | Why the Split Is Architectural, Not Editorial |
|---|---|---|---|
| **DEC-V3-001** | historical-world ontology、joint sufficiency、qualification gate、reporting tier 与 EHS interpretation maturity | **001A Historical World Definition**；qualification 移至 **005**；Observation/Interpretation cross-layer ownership移至 pipeline DEC | “世界是什么”与“谁依据什么证据授予何种资格”属于不同权威层；否则 definition 可自带 PASS 条件 |
| **DEC-V3-002** | global scope、causal closure policy、core/interface pattern、federated topology、resolution governance、reporting vocabulary | **002A Scope and Causal Boundary**；**002B Resolution Governance**；topology 作为独立 decision axis 或后续 architecture pattern | Full/global 是 coverage；core/interface 是 boundary treatment；federated 是 topology。三者可以组合，不是互斥 Option |
| **DEC-V3-003** | 谁是 actor、country 是否具有 agency、actor 由什么组成、identity continuity、interest evolution、learning、succession | **003A Actor Ontology and Agency Attribution**；**003B Actor Evolution, Lifecycle and Identity Continuity** | 一个 polity 可被认定为 actor，却不一定允许任意 preference learning；主体资格与演化机制的证据和风险不同 |
| **DEC-V3-004** | EHS 的系统职能、historical cognition scope、AI autonomy、AI authority、reviewer independence、publication responsibility、跨层 pipeline | **004A EHS Epistemic/Historiographical Function**；**004B AI Operating Model, Authority and Assurance**；跨层 pipeline 独立 | “EHS 做什么”与“AI 自主到什么程度”是两个正交维度；human-led cognition system 与 autonomous writing workflow 都概念上可能存在 |

## 3.2 Option-Set Defects

**[Review Finding]** v1.0 的 Option 表没有统一满足“同一问题、同一层级、相互可比较”的基本条件：

1. **DEC-V3-001 Option C 不是独立替代方案。** 文本自己说明 Tiered Partial Qualification 可作为 Option B 的报告机制；因此 A/B/C 不是互斥集合。
2. **DEC-V3-002 A/B/C 混合三个轴。** Full Global Simulation 是 coverage ambition；Core + Interface 是 boundary/closure treatment；Federated Mesh 是 composition topology。一个 full global system 可以 federated，一个 bounded core system也可以 federated。
3. **DEC-V3-003 Option B 可包含 Option C 的局部形式。** Hybrid model 可能在某些 domains 使用 fully decomposed organizational ecology；它们更适合作为 resolution/configuration axis，而非全局三选一。
4. **DEC-V3-004 A/B/C 混合 function 与 autonomy。** Writing vs cognition 是 functional scope；human-controlled vs autonomous 是 authority/operating mode。两轴必须分开审议。

**[Revision Proposal]** v1.1 的每个 DEC 应先声明 `Decision Axis`，确保 options 相互排斥或明确允许组合；若允许组合，应使用 option matrix，而非单选 A/B/C。

## 3.3 Decision Record Fields That Must Be Added

v1.0 已定义 Question、Evidence、Options、Recommendation、Consequences、Status，但对跨 DEC 治理仍不足。

**[Revision Proposal]** 每个 v1.1 DEC 至少增加：

| New Field | Purpose |
|---|---|
| **Decision Level** | 区分 mission/constitutional、world-model、interface、historiography 与 qualification/governance decisions |
| **Depends On / Blocks** | 明示逻辑顺序，防止数值 ID 被误当作依赖顺序 |
| **Decision Axis** | 防止 coverage、topology、authority、resolution 等不同维度混为一个 option set |
| **Subject Identity** | 明确被决定的是 architecture baseline、world scope、actor model、EHS system 还是 product |
| **Intended Use / Research Question** | 绑定 DEC-V3-006，防止无问题驱动的抽象设计 |
| **Claim Impact** | 决定后允许、禁止或仍不能提出哪些 claims |
| **Qualification Impact** | 声明该决定需要或产生哪类 qualification profile，但不自授资格 |
| **Reversibility / Supersession** | 说明修改该决定会影响哪些 downstream decisions、Canon boundaries 或 products |
| **Evidence Needed to Close** | 区分可立即决定、需补充证据与只能保留 open 的事项 |
| **Authority Separation** | 区分 criteria owner、decision authority、independent assessor、status recorder 与 revocation authority |

---

# 4. Missing Decisions

## 4.1 Blocking Missing Decisions

| Candidate Decision | Priority | Why v1.0 Is Not Sufficient Without It | Current v1.0 Location That Is Insufficient |
|---|---|---|---|
| **DEC-V3-005 Qualification Framework** | **BLOCKING** | v1.0 使用多种 qualification/claim language，却没有定义 qualification subjects、非传递性、证据、独立审查、有效期、撤销或 claim permissions | DEC-V3-001 Option C、各 DEC consequences/open questions、V3-P12、GOV-V3-013 |
| **DEC-V3-006 Research Objective / Historical Question Framework** | **BLOCKING** | scope、resolution、actors、EHS 和 qualification 都应由研究目的约束；v1.0 没有 primary research object、question classes、time horizon 或 prediction/explanation relation | Executive Summary 只列四个 architecture questions，不是历史研究问题 |
| **DEC-V3-007 Foundational Canon Boundary** | **BLOCKING** | temporal inheritance、Day-0、actor memory、ongoing processes、future leakage、post-frontier authority 与 evidence regime 都依赖 1814–1890 / 1891-01-01 边界 | Foundational Canon 只在十层背景和 DEC-V3-001 evidence 中被提及，没有独立 decision record |

## 4.2 Additional Missing Architecture Decisions

| Missing Decision Subject | Recommended Treatment | Blocking Scope |
|---|---|---|
| **V3 System Subject, Version Namespace, Trust and Authority Boundary** | 将 GOV-V3-001 提升为 meta-decision；定义“V3”所指 subject、组件关系、trust roots、决策权威与 supersession | 在任何 DEC 被批准前 blocking |
| **Resolution Governance** | 从 DEC-V3-002 拆出；治理 time/space/actor/institution/material/information/causal/observation resolution 与 evidence ceiling | 在批准具体 scope、actor granularity 和 historical-world qualification 前 blocking |
| **Simulation–Observation–Canon–Historiography Interface and Provenance** | 建立独立 cross-layer DEC；定义 actual/nonactual lanes、Canon admission、trace/evidence admissibility、clock、lineage、feedback 与 no-retroactive-rewrite | 在 EHS target 与 product qualification 前 blocking |
| **Architecture Change, Compatibility and Requalification Policy** | 可作为后续独立 DEC 或 DEC-V3-005 的扩展；处理 decision/schema/model change 如何触发 requalification、supersession 和 downstream invalidation | 在 Final Specification approval 前 blocking；不必在本 Review 中完成 |

**[Review Finding]** 数字编号不等于逻辑顺序。虽然新项编号为 005–007，DEC-V3-006 与 DEC-V3-007 在逻辑上应先于现有 001–004 的最终选择；DEC-V3-005 的通用框架应提前决定，而具体 qualification profile 只能在相关 owner DEC 关闭后完成。

---

# 5. Proposed DEC-V3-005 — Qualification Framework

**状态：** `REVIEW PROPOSAL ONLY — NOT A DECISION`  
**建议 Decision Level：** Cross-cutting Qualification and Claim Governance  
**建议 Question：** ELBA 如何分别定义、授予、限制、复核和撤销 Simulation、Historical World、Causal Model、EHS 与 Historiographical Product 的资格，并防止一种资格被误当作另一种？

## 5.1 Why This Must Be Independent

**[Observed in v1.0]** v1.0 已明确反对 `deterministic + replayable ⇒ historically sufficient`、`Canon approved ⇒ model empirically true` 和单一 `PASS` 概括全部资格；但它没有提供承载这些区分的 qualification architecture。

**[Review Finding]** Qualification 不能只是 DEC-V3-001 的一个 tier，也不能只是一张最终 checklist。它是跨越 HWS、world model、causal claims、EHS 和 products 的独立治理层。若不独立，组件可以用自身 criteria 自我证明，或由一个上游 PASS 传递出未经审查的下游 claim。

## 5.2 Qualification Classes to Be Distinguished

| Qualification Class | Candidate Subject | Candidate Question | Evidence Families to Be Decided | Explicit Non-Inference |
|---|---|---|---|---|
| **Simulation Qualification** | exact engine/capability/runtime/control/execution subject in a declared environment and scope | 系统是否按声明 semantics 正确、可重放、可审计地执行？ | subject identity、contracts、determinism/replay、runtime/environment、error/failure behavior、trace integrity | 不推出 historical plausibility、causal validity、world sufficiency、Canon 或 product admissibility |
| **Historical World Qualification** | declared world baseline/campaign across state, inheritance, actors, institutions, constraints, observation boundary and time scope | 该范围是否达到 DEC-V3-001 所定义的 historical-world 最低资格？ | Foundational boundary inheritance、scope、world ontology、resolution、dynamic consequences、unknown discipline、observation separation | 不推出任何具体 causal mechanism 为真实或某一叙事为成熟 |
| **Causal Model Qualification** | specified mechanism set, dependency/order/lag, boundary interfaces, resolution and intended questions | 对哪些问题，模型的 causal claims 获得何种强度的支持？ | mechanism basis、alternative models、counterfactuals、sensitivity/robustness、causal order、boundary closure、identification limits | 不以 Actual Realization 或 deterministic replay 自证；不把 model-conditioned frequency 当经验概率 |
| **EHS Qualification** | exact EHS operating subject/workflow/authority scope | EHS 是否真正执行其 epistemic duties 与 trust-domain separation？ | O/E/A/N separation、source/claim lineage、permissions、review independence、agent provenance、revision invalidation、dissent | 不推出每一个 EHS product 自动合格，也不授予 Canon authority |
| **Historiographical Product Qualification** | specific product, edition, horizon, question, claims and evidence packet | 该产品是否在声明 evidence horizon 与 interpretation scope 内可发布？ | claim-evidence entailment、fact/inference/causal labels、uncertainty、counterarguments、perspective/silence、review artifact、version lineage | 不反向验证 simulation/model，也不将 narrative 升级为 Canon |

**[Revision Proposal]** `Canon Decision` 必须在 DEC-V3-005 中被明确列为与 qualification 不同的 governance commitment。Canon 可以要求若干 qualifications 作为前置条件，但 Canon authority 不能把未通过的 causal、EHS 或 product qualification 自动变成 PASS；qualification 也不能自行授予 Canon。

## 5.3 Candidate Framework Options

| Option | Description | Board Assessment |
|---|---|---|
| **A — Single Umbrella Qualification** | 一个总体 `V3 QUALIFIED` 覆盖所有层 | **Reject as structurally unsafe**：会重建 v1.0 已警告的 category error |
| **B — Layered, Non-transitive Qualification Profiles** | 五类 qualification 各自绑定 exact subject、scope、question、evidence、assessor、limitations 与 claim permissions；通过 dependency links 组合但不相互替代 | **Board-preferred direction for v1.1 deliberation**；仍须作者与治理权威决定 |
| **C — Entirely Question-specific Qualification Without Common Framework** | 每个 research question 自建 criteria | 保留适应性，但难以比较、继承或防止同名 PASS 漂移；可作为 B 的 profile layer，不能替代 common semantics |

## 5.4 Minimum Decision Clauses

**[Revision Proposal]** DEC-V3-005 至少应要求每个 qualification record 决定以下内容，而不指定工程实现：

1. exact subject identity 与 version/environment；
2. intended use、research question、time/world scope 与 excluded uses；
3. controlling criteria 及其 authority basis；
4. evidence set、independence、conflicts 与 unresolved unknowns；
5. assessor/reviewer identity、review scope 与 dissent；
6. verdict、limitations、failed/not-assessed dimensions 与 permitted claims；
7. validity period、reassessment trigger、supersession、suspension/revocation 和 restore/clone semantics；
8. upstream dependencies 与 downstream artifacts that must be re-reviewed；
9. 明确禁止的 qualification transitivity。

## 5.5 Authority Questions That DEC-V3-005 Must Not Hide

- 谁定义 criteria：Project Author、architecture governance、domain historian、qualification authority，还是共同决定？
- 谁执行 assessment，谁记录 status，谁可暂停/撤销？这些角色是否必须分离？
- Project Author 的 acceptance 与 independent qualification 冲突时，哪一种只影响 project commitment，哪一种影响 public claim？
- `PARTIAL`、`CONDITIONAL`、`NOT_ASSESSED`、`FAILED`、`SUPERSEDED` 等状态是否需要统一语义？
- qualification 是一次性、时间有效、question-specific 还是持续性 claim？

---

# 6. Proposed DEC-V3-006 — Research Objective / Historical Question Framework

**状态：** `REVIEW PROPOSAL ONLY — NOT A DECISION`  
**建议 Decision Level：** Mission / Research Constitution  
**建议 Question：** ELBA WORLD 的 primary research object、historical questions、time horizon 与 knowledge goals 是什么；prediction、explanation、counterfactual exploration、world continuation 与 historiography 之间是什么关系？

## 6.1 Why This Must Precede Architecture Selection

**[Observed in v1.0]** v1.0 的 Executive Summary 直接从四个 architecture questions 进入 Option recommendations，却没有定义项目希望回答的历史问题。DEC-V3-002 自己承认 core scope 可能随“历史问题”变化，DEC-V3-001 也允许 campaign/question-specific qualification，但问题框架仍为空。

**[Review Finding]** 没有 research objective，就无法判断：

- 哪些 external actors/systems/networks 是 material；
- 哪些 actor/institution differences 必须显式化；
- time horizon 需要多长、何种 temporal resolution；
- prediction、explanation 或 narrative 哪一类错误更严重；
- simulation 与 EHS 应产生什么可检验输出；
- qualification 应对什么 intended use 作出 verdict。

因此，DEC-V3-006 在逻辑上先于 DEC-V3-002、003、004 的方案选择，并为 DEC-V3-001/005 提供 scope。

## 6.2 Required Research Dimensions

| Dimension | Decision Required | Failure If Omitted |
|---|---|---|
| **Primary Research Object** | 是研究一个 post-1890 artificial historical world 的实际轨迹、可产生该轨迹的 mechanisms、历史 possibility space、还是对该世界的 historiography？ | world generation、causal science 与 narrative production 互相冒充 |
| **Historical Questions** | 每项研究要解释、比较、预测或理解什么；其 unit、contrast 与 materiality criteria 是什么？ | scope 和 resolution 由已有组件或戏剧性决定 |
| **Time Horizon** | 研究从哪一 frontier 开始，近程/中程/长程到何处；不同 questions 是否有不同 horizon？ | monthly tick、longue durée 与 product horizon 不可配准 |
| **Explanatory Goals** | 目标是 mechanism discovery、difference-making、process tracing、structural explanation、actor interpretation，还是多种组合？ | “因果闭合”只成为口号，无法决定替代模型和证据要求 |
| **Prediction Semantics** | prediction 是对 artificial world 未发生 future 的 precommitted conditional forecast、ensemble range、risk scenario，还是现实历史预测类比？ | 单一 Actual、ensemble frequency 与真实概率混淆 |
| **Prediction–Explanation Relationship** | 预测准确是否被视为 mechanism evidence；解释是否允许无预测力；如何防止同一 model 生成又验证自身 future？ | self-validation 与 post-hoc explanation |
| **Research Modes** | Actual Realization、ensemble、counterfactual、benchmark/calibration、EHS inquiry 分别承担什么知识功能？ | 不同 lanes 互相回写、majority vote 改写 Actual 或 benchmark 变成 Canon |
| **Success / Failure Criteria** | 什么结果算回答问题，什么情况必须降低 claim、缩小 scope 或保持 unknown？ | 所有运行都可被事后叙述为成功 |

## 6.3 Candidate Program Options

| Option | Primary Orientation | Architectural Consequence | Review Concern |
|---|---|---|---|
| **A — Canonical World Continuation** | 产生一条受治理承诺的开放历史 | 强调 Actual continuity、no reroll、world sufficiency 和 governance | 可能弱化可检验 research questions，退化为高约束 world-building |
| **B — Explanatory Mechanism Research** | 解释 actors、institutions、structures 与 contingencies 如何产生轨迹 | 强调 alternatives、counterfactuals、mechanism qualification 与 trace | 可能与单一 Actual commitment 张力增大 |
| **C — Conditional Predictive Research** | 在 precommitted information frontier 下预测 artificial world 的未来范围或事件 | 强调 forecast horizon、calibration、ensemble semantics 与 scoring | 若由同一 model 生成并评价 future，易形成封闭自证；“预测”含义必须严格限定 |
| **D — Plural Research Program with Declared Primary and Question-specific Modes** | Project-level 明确 primary objective，同时允许每项研究声明 secondary mode | 可容纳 continuation、explanation、prediction 与 historiography，但要求严格 lane separation | 若不指定真正的 priority，D 会成为“什么都研究”的逃避决定 |

**[Revision Proposal]** Board 不在本 Review 中替 Project Author 选择 A–D。若采用 D，作者仍必须指定 project-level primary objective、secondary objectives 与冲突时的优先级；不能仅写“prediction and explanation both matter”。

## 6.4 Prediction and Explanation Guardrails to Be Decided

1. Actual Realization 是受治理的 world commitment，不自动是概率最高、预测最优或经验最真的路径；
2. ensemble frequency 只有在概率模型及 sampling semantics 另获资格时，才可能被称为 probability；
3. counterfactual 和 benchmark 不得回写 Actual/Canon；
4. 由同一 simulation architecture 生成的 future 不能仅通过“成功预测自身输出”验证其 historical causal truth；
5. explanatory adequacy、predictive accuracy、historical plausibility 与 narrative usefulness 必须拥有不同 claim labels 和 qualification criteria；
6. research question、forecast horizon、available information 与 evaluation rule 是否需要在观察 future output 前 precommit，必须由 DEC-V3-006 明确。

## 6.5 Open Questions for DEC-V3-006

- ELBA WORLD 的 primary object 是“这一世界发生什么”，还是“什么机制使多种历史可能”？
- Project Author 希望优先预测 artificial world 的未来，还是解释已经承诺的 Actual？
- 1891 之后不存在现实地面真值时，predictive success 的外部参照是什么？
- 真实历史、邻近案例、内部 Canon 和 synthetic traces 在 validation 中各自是什么证据地位？
- 不同研究问题能否使用不同 scope/actor resolution，而仍共享一个 Canonical World？

---

# 7. Proposed DEC-V3-007 — Foundational Canon Boundary

**状态：** `REVIEW PROPOSAL ONLY — NOT A DECISION`  
**建议 Decision Level：** Constitutional Temporal and Authority Boundary  
**建议 Question：** 1814–1890 Foundational Canon 与 1891-01-01 Simulation Frontier 的架构关系是什么；哪些状态、过程、认知、未知和权威跨越边界，哪些内容不得越界或被重新作者化？

## 7.1 Why the Boundary Must Be an Independent DEC

**[Observed in v1.0]** Foundational Canon 被列为十层架构的第一层，并被 DEC-V3-001 用作 existing evidence；Temporal Inheritance、no future leakage、Actual/Canon separation 也散见于 principles 和 risks。但 v1.0 没有一个 DEC 绑定 1814–1890 与 1891-01-01 的 precise handoff semantics。

**[Review Finding]** 该边界不是普通 input date。它同时决定：

- 什么由 authorial Foundational Canon 建立，什么必须在 post-frontier world 中内生发生；
- Day-0 state 是否继承 ongoing processes、commitments、actor memories、perceptions、institutions、relationships 与 unknowns；
- 哪些现实 1891+ 信息属于 future leakage；
- post-frontier simulation output、Actual Realization、Freeze 与 Canon 如何分离；
- pre-frontier correction 是否会改变 branch identity 或触发 requalification；
- EHS 如何区分真实历史来源、Foundational Canon authority、generated traces 与 later historiography。

将这些内容只保留为原则，会让每个 downstream component 自行解释 frontier。

## 7.2 Candidate Boundary Options

| Option | Boundary Model | Benefit | Risk | Board Assessment |
|---|---|---|---|---|
| **A — Implicit Invariant** | 继续把 Foundational Canon/frontier 分散写在原则与输入文档中 | 文档成本低 | 不同 DEC、qualifier 与 EHS 可形成不同 handoff semantics | **Insufficient for V3** |
| **B — Explicit Constitutional Boundary Contract** | 用独立 DEC 绑定时间、subject、inheritance surface、unknowns、authority、no-leakage、correction 与 post-frontier Canon rules | 为 001–006 提供统一 temporal/authority foundation | 需要明确哪些问题由作者保留、哪些交给 world dynamics | **Board-preferred direction for deliberation** |
| **C — Soft/Revisable Frontier** | 允许后续为叙事、校准或研究便利持续修改 pre-frontier state | 灵活 | 极易造成 retroactive authoring、branch ambiguity、future leakage 与 requalification collapse | **High governance risk** |

## 7.3 Minimum Boundary Clauses

**[Revision Proposal]** DEC-V3-007 至少应要求作者/治理决定以下架构内容，而不进入数据结构或代码：

| Boundary Clause | Decision Needed |
|---|---|
| **Exact Temporal Cut** | 明确 Foundational Canon 的终点与 Simulation Frontier 的起点、inclusive/exclusive semantics 及多时钟解释 |
| **Foundational Authority** | Foundational Canon 的 authorial status、冻结范围、可纠错范围与不可由 HWS/EHS 重写的部分 |
| **Inheritance Surface** | Day-0 必须继承哪些 world state、relationships、institutions、actor identities/capacities、ongoing processes、commitments、material stocks 和 liabilities |
| **Actor Epistemic Inheritance** | 谁在 frontier 知道什么、误解什么、记得什么；不得用 full world state 代替 actor perception |
| **UNKNOWN and Evidence Ceiling** | 哪些未知必须原样跨越 frontier，哪些可由 explicit model prior 表示但不得伪装为历史证据 |
| **No Future Leakage** | 哪些 1891+ 现实信息、later institutions、outcomes 或 historiographical knowledge 不得进入 Day-0/world actors |
| **Post-frontier Authority** | 哪些变化可由 simulation endogenously 产生，哪些 structural/Canon changes 仍需 authorial/governance action |
| **Actual vs Canon** | Simulation Frontier 只启动可能的 Actual production，不自动授予任何 post-frontier Canon |
| **Correction and Branch Identity** | pre-frontier correction、late evidence、error discovery 如何影响 Day-0、existing Actual、branch identity、supersession 与 requalification |
| **Observation Regime Transition** | pre-frontier external historical evidence、Foundational Canon propositions、post-frontier generated traces 与 EHS evidence 各自的身份和 admissibility |

## 7.4 Dependencies and Consequences

**[Revision Proposal]** DEC-V3-007 应成为：

- DEC-V3-001 Temporal Inheritance 的 authority basis；
- DEC-V3-002 scope/time boundary 的起点；
- DEC-V3-003 actor identity、memory 与 institutional continuity 的 handoff contract；
- DEC-V3-004/EHS evidence horizon 的 source-regime boundary；
- DEC-V3-005 Historical World/Causal/EHS qualification 的 mandatory input；
- DEC-V3-006 time horizon 与 prediction information set 的 constitutional limit。

本 DEC 只能定义边界，不得自行修改 Foundational Canon、重新生成 Day-0、替换 Actual、授予 Canon 或授权 execution。

## 7.5 Open Questions for DEC-V3-007

- 1814–1890 Foundational Canon 的“冻结”允许 factual correction、interpretive revision 或 authority clarification 到什么程度？
- frontier 是一个瞬时边界、一个 handoff interval，还是不同 clocks 的一组配准规则？
- ongoing process 没有完整 evidence 时，是保持 unknown、使用 qualified prior，还是缩小 post-frontier claim？
- pre-frontier correction 在什么条件下改变 branch identity，而不是普通 provenance addendum？
- EHS 可以在多大程度上使用 post-frontier internal world state；何时必须只使用 generated evidence traces？

---

# 8. Architecture Consistency Findings

## 8.1 Coherence That Should Be Preserved

**[Review Finding]** v1.0 有四项值得保留的 coherence assets：

1. Actual output、Canon、evidence 与 historiography 不自相等；
2. polity agency 被处理为条件性历史成就，而不是 state vector 自动人格化；
3. globality 被理解为关系和因果责任，而不是国家计数；
4. AI 被限制为受审计参与者，不能自授 Canon、review 或 publication authority。

v1.1 应在修复决策层级时保留这些边界，不能因拆分 DEC 而丢失。

## 8.2 Required Self-Critique of v1.0

| Self-Critique Question | Board Finding |
|---|---|
| **是否过早选择 Option B？** | **是。** DEC-V3-002 最明显：尚无 DEC-V3-006 research objective，也无独立 Resolution Governance，就选择 Core + Interface。DEC-V3-003/004 的 B 也应降级为 conditional preference。DEC-V3-001 的 B 可保留为概念偏好，但 qualification 结论必须移出。 |
| **是否存在隐藏假设？** | **是。** 包括：默认存在可稳定识别的“core”；materiality 可在未定义 research question 前决定；human accountability 本身足以保证独立性；一个联合 historical-world gate 可跨所有用途；evidence ceiling 在 model、causal claim 与 historiography 中语义相同。 |
| **是否把哲学方法论直接转换成工程原则？** | **部分是。** EFR 的候选方法被转成八项必要条件、九项 interface responsibility、八面 actor composition、EHS authority matrix，并把若干 principles 称为“候选不可交易”。这些可以成为 architecture requirements，但必须经过独立 DEC、traceability 和 qualification，而不能仅由 EFR 推导。 |
| **是否遗漏历史学研究目标？** | **是，且为 blocking omission。** 文件讨论“什么是历史世界”，但没有决定 ELBA 要解释、预测、比较或书写什么。 |
| **是否遗漏 qualification / authority 问题？** | **是。** v1.0 有 status vocabulary 和 governance docket，但没有资格类别、非传递性、criteria/assessor/status/revocation authority 分离，也没有 V3 trust subject 的 meta-decision。 |
| **是否遗漏 simulation → observation → historiography pipeline？** | **部分遗漏。** DEC-V3-004 §6.4 描绘了 EHS 内部 cognition chain，但没有独立规定 Simulation/Actual/Canon/nonactual outputs 如何进入 observation/evidence、谁拥有 Source Ecology、各 clocks 如何配准、哪些 feedback 只能提议而不能回写世界。 |

## 8.3 Circular and Missing Dependencies

**[Review Finding]** 当前决策图存在三个主要循环：

1. **DEC-V3-001 ↔ DEC-V3-004：** 001 把 Interpretation 作为 historical-world 联合必要条件；004 又依赖 qualified Canon/trace 与 world/observation boundary。没有 DEC-V3-005/pipeline，二者可能互相作为自身资格前提。
2. **DEC-V3-002 ↔ EHS inquiry：** 002 的 core/materiality 需要 historical questions；004 的 Inquiry stage 才声明 questions，但 EHS scope 又依赖 world scope。DEC-V3-006 应在上游打断该循环。
3. **DEC-V3-003 ↔ DEC-V3-002：** actor agency 决定哪些 external entities material，scope/resolution 又决定哪些 actors 可显式。该相互作用无法完全消除，但必须由 research question 和 resolution governance 形成迭代边界，而不是两个 DEC 互相默认。

## 8.4 Proposed Logical Decision Map

以下只是 v1.1 的依赖审查建议，不是批准顺序或 implementation flow：

```mermaid
flowchart TD
    M["Meta: V3 subject and authority"]
    R["DEC-V3-006 Research objective"]
    B["DEC-V3-007 Canon/frontier boundary"]
    W["DEC-V3-001 Historical-world definition"]
    S["DEC-V3-002 Scope and closure"]
    A["DEC-V3-003 Actor architecture"]
    X["Cross-layer pipeline decision"]
    E["DEC-V3-004 EHS and AI"]
    Q["DEC-V3-005 Qualification framework"]

    M --> R
    M --> B
    R --> W
    B --> W
    R --> S
    W --> S
    B --> A
    S --> A
    W --> X
    B --> X
    X --> E
    R --> E
    W --> Q
    S --> Q
    A --> Q
    E --> Q
```

**[Review Finding]** DEC-V3-005 是 cross-cutting framework：其 common semantics 应较早决定，但 Simulation/Historical World/Causal/EHS/Product 的具体 profiles 只能在相关 owner DEC 确定 subject 和 criteria 后关闭。因此它既不是简单的“最后一关”，也不能在一开始凭空定义所有内容。

## 8.5 Independent Finding Register

| Finding ID | Severity | Finding | Consequence for v1.1 |
|---|---|---|---|
| **IRB-V1-001** | **Critical** | Primary research object/question framework 缺失 | 在 DEC-V3-006 关闭前，002/003/004 的 architecture selection 必须保持 conditional |
| **IRB-V1-002** | **Critical** | Qualification Framework 缺失，而 qualification language 已渗透全包 | 新增 DEC-V3-005；禁止总体 `V3 QUALIFIED` 或 qualification transitivity |
| **IRB-V1-003** | **High** | 1814–1890 / 1891-01-01 boundary 未成为独立 DEC | 新增 DEC-V3-007，并使其成为 inheritance、actor、EHS 与 qualification 的前置输入 |
| **IRB-V1-004** | **High** | Option sets 混合不同 decision axes，且部分 options 可组合 | 重写 options 为正交 axes/matrices；撤销当前单选逻辑 |
| **IRB-V1-005** | **High** | v1.0 对 002/003/004 过早收敛到 Option B | 将“选择”降为 `CONDITIONAL PREFERENCE PENDING 005/006/007` |
| **IRB-V1-006** | **High** | Historical-world、EHS 与 qualification 形成循环依赖 | 分离 definition、pipeline、EHS function 与 qualification profiles |
| **IRB-V1-007** | **High** | Simulation → observation → historiography 的 cross-layer owner 与 admissibility contract 缺失 | 新增独立 pipeline/provenance DEC；不能藏在 DEC-V3-004 内部 |
| **IRB-V1-008** | **High** | V3 subject/version/trust/authority 只在 GOV-V3-001，未提升为 architecture meta-decision | 在所有 author disposition 前关闭 meta-decision |
| **IRB-V1-009** | **High** | Resolution Governance 被埋在 DEC-V3-002，却同时约束 001/003/004/005 | 拆出独立 DEC 或明示 cross-cutting constitutional status |
| **IRB-V1-010** | **Medium** | EFR 方法论提案被快速转换为“必要”“不可交易”架构语句 | 增加 proposal-to-decision trace；未批准前只标 `candidate invariant` |
| **IRB-V1-011** | **Medium** | Decision Framework 缺 Dependencies、Decision Axis、Reversibility、Claim/Qualification Impact | 扩展 decision record schema |
| **IRB-V1-012** | **Medium** | “最终责任由人承担”没有解决同源偏差、共同 incentive 或形式签字 | DEC-V3-004B/005 需定义 substantive independence，而非 human label |
| **IRB-V1-013** | **Medium** | Core + Interface recommendation 可能固化现有 Europe-core lineage，而未先证明研究问题需要永久 core | DEC-V3-002 不得把当前 core 当默认 ontology；需显式 review core-selection bias |

---

# 9. Recommended v1.1 Changes

本节只提出文档与决策结构修订，不生成最终 v1.1，也不授权 implementation。

## 9.1 Required Structural Changes

1. **保留 v1.0 原文件不覆盖。** v1.1 应作为新 governance draft，并显式引用本 Review Report；
2. 在 v1.1 开头增加 **Review Disposition and Unresolved Findings**，说明 v1.0 的 Option B 不是既得方向；
3. 增加 **Decision Hierarchy and Dependency Map**，明确 numeric ID 不代表审批顺序；
4. 新增 DEC-V3-005、006、007，状态均为 `PROPOSED / AUTHOR_DECISION_REQUIRED`；
5. 将 GOV-V3-001 提升为 V3 subject/version/trust/authority meta-decision；
6. 拆分 001–004，或至少在 v1.1 中为每个子问题建立独立 decision axis 与 disposition；
7. 从 DEC-V3-002 拆出 Resolution Governance；
8. 新增 cross-layer Simulation–Observation–Canon–Historiography Pipeline and Provenance decision；
9. 把 qualification、claim taxonomy、validity、requalification、revocation 与 non-transitivity 统一归入 DEC-V3-005；
10. 将 V3-P01 至 P12 标为从具体 DEC 派生的 candidate invariants；在 owner DEC 未批准前，不称“不可交易”；
11. 将所有“选择 Option B”改为 `CONDITIONAL PREFERENCE`，并列出必须先关闭的 dependencies；
12. 保持原 stop condition：v1.1 仍不得成为 Final Specification、Implementation Plan、Code Design 或 Canon action。

## 9.2 Required Option Reframing

| Decision Subject | v1.0 Mixed Options | v1.1 Recommended Axes |
|---|---|---|
| Historical-world sufficiency | computational / integrated / tiered reporting | **Definition scope** 与 **qualification/reporting model** 分开；qualification 交给 005 |
| Global scope | full / core-interface / federated | **Coverage ambition**、**causal boundary treatment**、**composition topology**、**resolution policy** 四轴分开 |
| Actor model | state vector / hybrid / fully decomposed | **Agency attribution**、**decomposition/resolution**、**evolution authority**、**identity lifecycle** 分开 |
| EHS/AI | writing / cognition / autonomous historian | **EHS functional scope** 与 **AI autonomy/authority/assurance** 分开 |

## 9.3 Proposed v1.1 Decision Order

建议作者以以下逻辑顺序审议，而不必重编号现有 DEC：

1. V3 System Subject / Version / Trust / Authority meta-decision；
2. DEC-V3-006 Research Objective / Historical Question Framework；
3. DEC-V3-007 Foundational Canon Boundary；
4. DEC-V3-001 Historical World Definition；
5. DEC-V3-002 Scope/Causal Closure 与独立 Resolution Governance；
6. DEC-V3-003A/B Actor Architecture；
7. cross-layer Pipeline and Provenance Decision；
8. DEC-V3-004A/B EHS and AI Architecture；
9. DEC-V3-005 的 domain-specific qualification profiles 与 package-level claim map；
10. 是否授权产生 Architecture Final Specification 的独立决定。

## 9.4 Recommended Disposition of Current Recommendations

| v1.0 Recommendation | v1.1 Review Disposition |
|---|---|
| DEC-V3-001 Option B | 保留为 candidate conceptual direction；joint gate 与 qualification status 待 005/004/pipeline 重审 |
| DEC-V3-002 Option B | 降级为 conditional boundary-treatment preference；不得作为 global architecture baseline 直接批准 |
| DEC-V3-003 Option B | 保留为 conditional composite pattern；先拆 agency/evolution，绑定 research and resolution decisions |
| DEC-V3-004 Option B | 保留为 conditional EHS function preference；AI authority 另行决定，pipeline 另行决定 |
| V3-P01–P12 | 保留为 candidate principles；为每条增加 owner DEC、evidence basis、affected claims 与 qualification consequence |
| GOV-V3-001/013 | 分别提升/合并到 meta-decision 与 DEC-V3-005，不再只作为末尾 checklist |

---

# 10. Open Questions

以下问题没有被本 Review 关闭。

## 10.1 V3 Subject and Authority

1. **[Open Question]** “V3”是 combined architecture baseline，还是 HWS、Capability、EHS 与 Governance 各自版本的组合声明？
2. **[Open Question]** 谁能批准 architecture mission，谁能定义 qualification criteria，谁能独立 assess，谁能授予/撤销 status，谁能授予 Canon？
3. **[Open Question]** Project Author acceptance 与 Independent Review 不一致时，各自影响的是 project commitment、qualification status 还是 public claims？

## 10.2 Research Objective

4. **[Open Question]** ELBA WORLD 的 primary research object 是 actual world continuation、mechanism explanation、conditional prediction、possibility-space exploration，还是 historiography？
5. **[Open Question]** 若多目标并存，冲突时优先保护 Actual continuity、explanatory validity、predictive performance 还是 historiographical restraint？
6. **[Open Question]** prediction 面向 artificial world future、现实历史类比，还是两者；各自如何避免 self-validation？
7. **[Open Question]** 默认 time horizon 与 question-specific horizon 如何配准 monthly events、medium cycles 和 long-duration structures？

## 10.3 Foundational Canon and Frontier

8. **[Open Question]** 1814–1890 Foundational Canon 的冻结允许何种 correction 或 clarification，而不改变 branch identity？
9. **[Open Question]** 1891-01-01 frontier 需要继承哪些 ongoing processes、actor memories、perceptions、liabilities 和 unresolved conflicts？
10. **[Open Question]** post-frontier 何种 structural change 可以 endogenously 发生，何种仍保留给 authorial/governance authority？
11. **[Open Question]** pre-frontier late evidence 是否触发 Day-0 requalification、Actual supersession 或只形成 provenance addendum？

## 10.4 Historical World, Scope and Resolution

12. **[Open Question]** DEC-V3-001 的 Interpretation 应是 historical-world qualification 必要条件，还是独立 EHS/product qualification？
13. **[Open Question]** core 是研究问题选择的临时 scope、现有 Europe capability lineage，还是长期 architecture center？
14. **[Open Question]** causal closure 的 materiality threshold 由谁、针对何种 question 和 claim class 决定？
15. **[Open Question]** Resolution Governance 应是独立 DEC、DEC-V3-002 子 DEC，还是 V3 constitutional principle？

## 10.5 Actor Architecture

16. **[Open Question]** polity agency 是否按外交、财政、军事、司法与地区治理分别授予？
17. **[Open Question]** interest/identity evolution 哪些是 endogenous mechanism，哪些必须由 evidence-bound or authorial event 决定？
18. **[Open Question]** fully decomposed organizational ecology 是全局 option，还是可被 hybrid architecture 按问题局部启用的 resolution mode？

## 10.6 Pipeline, EHS and AI

19. **[Open Question]** Source Ecology / observation model 属于 world architecture、EHS、还是两者之间的独立 interface layer？
20. **[Open Question]** nonactual ensembles、counterfactuals、robustness branches 和 raw world state 能以什么身份进入 EHS；哪些永远不能成为 historian evidence？
21. **[Open Question]** EHS 对世界模型的反馈只能提出 research/model revision，还是存在任何可治理的 correction path；如何保证不回写 committed Actual/Canon？
22. **[Open Question]** AI reviewer independence 是否必须跨模型、跨权限主体、跨组织或包含人类 dissent；单纯不同 agent identity 是否一律不足？

## 10.7 Qualification

23. **[Open Question]** 五类 qualification 是否都允许 partial/conditional status，还是某些只能 pass/fail/not-assessed？
24. **[Open Question]** qualification validity 是持续到 subject 变化、固定期限、question horizon 结束，还是由 evidence/architecture change 触发？
25. **[Open Question]** Historical World Qualification 与 Causal Model Qualification 的边界如何避免重复，同时防止二者互相替代？
26. **[Open Question]** 某一 Historiographical Product 是否必须由 qualified EHS 产生；若人工外部史家使用同一 evidence，qualification path 是否相同？

---

本报告没有生成最终 v1.1，没有批准 DEC-V3-001 至 DEC-V3-007，没有修改 Canon、HWS、EHS、Capability、Actual Realization 或任何工程文件，也没有授权 Architecture Final Specification 或 Implementation Plan。

**INDEPENDENT REVIEW REPORT COMPLETE — STOP FOR PROJECT AUTHOR / ARCHITECTURE GOVERNANCE REVIEW**
