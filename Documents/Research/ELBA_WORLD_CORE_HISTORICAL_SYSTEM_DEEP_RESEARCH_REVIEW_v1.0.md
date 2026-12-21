# ELBA WORLD Core Historical System Deep Research Review

**Document:** `ELBA_WORLD_CORE_HISTORICAL_SYSTEM_DEEP_RESEARCH_REVIEW_v1.0.md`  
**Version:** 1.0  
**Date:** 2026-08-24  
**Role:** ELBA WORLD Core Historical System Deep Research Board  
**Document type:** Comprehensive Deep Research Review  
**Status:** **RESEARCH REVIEW — PROJECT AUTHOR / ARCHITECTURE GOVERNANCE JUDGMENT REQUIRED**  
**Authority effect:** **NONE**  
**Not:** Canon; qualification; Architecture Final Specification; Implementation Plan; Code Design; DEC approval

---

## Statement-class legend

本报告使用以下八类、不可互换的陈述标签：

| 标签 | 含义 | 不得被解释为 |
|---|---|---|
| **[Existing Project Evidence]** | 本轮提供的 ELBA 项目文件直接支持的事实；均受文件日期与范围限制 | 外部一般知识；当前时刻的无限期状态；未来能力 |
| **[Existing Review Finding]** | 既有 Architecture Review / Independent Review / EFR 的审查结论 | 已批准修复；已批准架构 |
| **[External Academic Research] [Established / Mainstream Academic Position]** | 在相关学科中具有稳固基础或广泛采用的方法立场 | 无争议真理；ELBA 已实现能力 |
| **[External Academic Research] [Contested Academic Position]** | 有重要影响但存在实质争论的理论或解释 | 直接工程要求 |
| **[External Academic Research] [External Modeling / Dataset Practice]** | 外部模型、标准或数据项目展示的实践 | 数据可直接迁入 ELBA；1891 年完整覆盖 |
| **[ELBA Architecture Implication]** | 从项目证据与外部研究推导出的高层架构约束 | 设计批准；实现方案 |
| **[ELBA Proposed Direction]** | 研究委员会建议 Project Author 后续采纳或交由 DEC 关闭的方向 | Approved Decision |
| **[Open Question]** | 仍需 Project Author、Architecture Authority 或范围正确的 assessor 决定的问题 | 缺陷必然存在；可由本报告自行关闭 |

另用 **[Project Author Direction]** 逐字义概括本轮任务书中已给出的方向。这些方向不是本报告重新投票的对象；本报告只研究其边界、风险与所需澄清。

---

# 1. Executive Conclusions

## 1.1 总结论

**[Existing Project Evidence]** 截至提供材料的 2026-08-21 evidence cutoff，ELBA 已具有可信的区域性、可审计基础：十层概念架构；冻结的 Foundational Canon；HWS 3.5.0 的确定性随机寻址、事件哈希链、checkpoint 与 replay；Europe-1890 Capability v1.3.1 的有界能力；Actual 与 Canon 分离；以及 EHS 1.0 的 O/E/A/N、Writer Firewall、Source Ecology 与研究方法合同。此结论不证明当前执行字节仍与某次 qualification 完全一致，也不把 2026-08-21 的 frontier 当成 2026-08-24 的实时状态。

**[Existing Review Finding]** 同一材料明确否定了三种过度声明：当前证据不建立 global causal closure；不建立内生 evolving historical-agent production path；也不建立 resident end-to-end AI Agent historiography system。现有 64-country runtime 的内部引用闭合，不等于世界范围的历史因果闭合。

**[ELBA Architecture Implication]** 若 ELBA 要可信地称为“实验性历史世界系统”，其下一代总体架构不能只扩大 roster、增加变量或延长运行时间。它必须同时解决六个彼此耦合但不可混同的问题：

1. **世界如何持续存在与变化**：实体、物质、制度、关系、过程与约束具有生命周期和历史继承；
2. **主体如何行动并成为别的主体**：person、office、organization、faction、movement、government、regime、polity、state、empire、dependency、population 与 identity group 不能压成 `Country = state vector`；
3. **全球如何因果在场而非均匀高分辨率**：coverage 与 resolution 是正交轴，低分辨率部分仍须保有身份、状态、关系、未结义务、历史和可恢复接口；
4. **时间和因果如何执行**：事件、过程、结构、持续效应、延迟、并发、反馈、不同时间尺度与执行顺序必须具有显式语义；
5. **世界如何留下不完整、偏斜、有权力结构的痕迹**：world truth、actor knowledge、record/source、research evidence、historian claim 与 narrative 必须分层；
6. **何种主张可被允许**：technical correctness、historical plausibility、causal adequacy、forecast skill、world qualification、EHS qualification 与 historiographical admissibility 不可相互传递。

## 1.2 十四项核心研究结论

### EC-01 — “世界”不是 country table

**[External Academic Research] [Established / Mainstream Academic Position]** 历史社会科学、组织研究、历史地理、人口研究和网络科学都把国家之外的组织、群体、网络、人口、领土、制度与物质系统视为独立分析对象。时间网络还表明，关系的激活顺序本身会改变可达性与扩散结果，而非只有节点属性重要（[Holme & Saramäki, *Temporal Networks*](https://doi.org/10.1016/j.physrep.2012.03.001)）。

**[ELBA Proposed Direction]** 把 historical world 定义为“可继承状态 + 动态实体生态 + 多层关系网络 + 物质/制度约束 + 显式因果时间 + 观察/记录生成条件”，而不是国家向量集合。

### EC-02 — 不是每个 entity 都是 agent，也不是每个 agent 都是 state

**[ELBA Architecture Implication]** 必须分别回答：某对象是否有稳定身份；是否拥有行动能力；谁能代表它；其权限是否有效；它可观察什么；它能记住什么；它如何决策；以及它如何诞生、分裂、合并、被俘获、失能、消亡或被继承。把这些问题合并成一个“actor score”会制造 category error。

### EC-03 — 政变、革命与国家消亡不是同一事件

**[External Academic Research] [Established / Mainstream Academic Position]** 比较政治与国际法区分政府、政体、国家连续性和国家继承；后两者本身仍有争议。1983 年关于国家财产、档案与债务继承的维也纳公约专门处理若干继承对象，但尚未生效，不能当作普遍自动规则（[UN International Law Handbook](https://legal.un.org/avl/studymaterials/handbook/english/book_1.pdf)）。

**[ELBA Proposed Direction]** 政治转型必须允许：政府迅速更替，政体规则在中期改变，财政/行政/军队能力滞后，承认与领土控制存在争议，而国家身份可能连续、分裂、合并或未决。不得用一次 scalar buff/debuff 代替。

### EC-04 — 集体身份是历史过程，不是永恒人口标签

**[External Academic Research] [Established / Mainstream Academic Position]** 当代 ethnicity/nationalism 研究普遍反对把群体当作天然、内部同质且永远存在的实体；Brubaker 的“groupism”批判尤其要求区分类别、组织、动员与实际群体性（[Brubaker publications](https://brubaker.scholar.ss.ucla.edu/articles-and-book-chapters/)）。

**[External Academic Research] [Contested Academic Position]** 民族主义的 modernist、ethnosymbolist、constructivist 等解释在工业化、精英工程、既有象征资源与群众动员的权重上没有统一结论（[nationalism theory review](https://www.nature.com/articles/s41599-022-01432-w)）。

**[ELBA Proposed Direction]** 让 identity category、self-identification、external classification、boundary、salience、organization、mobilization 与 institutional recognition 分离并随历史变化。

### EC-05 — 全球覆盖与动态分辨率必须同时成立

**[Existing Review Finding]** 当前 Europe-1890 runtime 没有 rest-of-world node、migration edges、世界价格/资本/货币网络、一般 territorial-owner 因果层或全球环境传播节点；亚洲主要政治体缺席。

**[ELBA Architecture Implication]** `global causal coverage` 的合格含义不是“模拟多少国家”，而是任何可能对研究对象产生 material causal contribution 的 actor、system、network 或 boundary flow 不得因 roster 缺席而无因无果。`dynamic multi-resolution` 则决定该对象此刻被展开到何种粒度。两者不可做成 A/B/C 单选。

### EC-06 — 升降分辨率是一种历史保持变换

**[ELBA Proposed Direction]** 任何 promotion/demotion 都应保有或显式界定损失：identity、lineage、state sufficient statistics、relationships、commitments、latent heterogeneity、uncertainty、event history、actor memory 与 causal interfaces。低分辨率对象不能在晋升时凭空获得与先前世界不相容的过去；高分辨率对象降级后也不能删除其债务、条约、人口或冲突承诺。

### EC-07 — 单一 monthly tick 不足以表达历史时间

**[External Academic Research] [Established / Mainstream Academic Position]** 历史学与社会科学长期强调多重时间尺度；事件史方法把“何时发生”视为解释的一部分（[Event History and Social Science](https://www.cambridge.org/core/books/event-history-modeling/event-history-and-social-science/7527316187A83C4A465009B9508244EB)）。混合模型研究还显示，不同模型的时间与更新语义若未显式规定，接口会产生歧义。

**[ELBA Proposed Direction]** 区分事件时间、过程持续时间、结构有效期、决策时间、观察时间、记录时间与治理时间；规定并发、先后、延迟、反馈、同一时点提交与跨层同步的语义。执行顺序不得由 manifest 插入顺序暗中决定因果方向。

### EC-08 — 随机性不是“让故事更有趣”

**[ELBA Architecture Implication]** 至少分开 aleatory variability、epistemic uncertainty、historical contingency、measurement uncertainty、model-form uncertainty、semantic uncertainty 与 boundary uncertainty。随机地址与 seed 只支持可重放性，不构成历史证据；reroll 选择喜欢的叙事会把研究变成游戏化结果筛选。

### EC-09 — emergence 需要可说明的生成约束

**[External Academic Research] [Contested Academic Position]** Generative social science 主张从局部互动“长出”宏观规律是解释的重要条件，但 Epstein 后来也明确指出：能生成并不足以构成好解释；荒谬微观规则同样可能生成目标模式（[Inverse Generative Social Science](https://www.jasss.org/26/2/9.html)）。

**[ELBA Proposed Direction]** 新组织、新身份、新制度和新行动 repertoire 可以内生出现，但其形成必须有可追溯前提、资源、关系、规则、机会结构与选择机制；AI 文本生成不得成为世界实体无因出现的替代机制。

### EC-10 — Source Ecology 位于 observation/evidence 边界，不是缺失世界的补丁

**[Existing Project Evidence]** EHS Source Ecology 继承 world ontology 以约束可成为 historian evidence 的内容；它不创建 HWS 中缺失的 Qing、Japan、colonial networks 或全球价格机制。

**[ELBA Proposed Direction]** 世界可以生成文件、报纸、统计、传闻、档案、遗失与审查等“痕迹事件”；Source Ecology 负责来源类型、保存、可得性、偏差和 admissibility。后来的 EHS 不得反向为世界补造从未产生的证据。

### EC-11 — EHS 可以高度自动化，但不能自证

**[External Academic Research] [Established / Mainstream Academic Position]** NIST Generative AI Profile 将 governance、content provenance、pre-deployment testing 与 incident disclosure 作为核心，并把 confabulation、automation bias 与 value-chain risks 纳入风险（[NIST AI 600-1](https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf)）。历史材料上的 LLM 信息抽取显示工具价值，但并不免除人工交叉核验与来源批判（[Computational Humanities Research study](https://www.cambridge.org/core/journals/computational-humanities-research/article/retrieving-information-from-unstructured-historical-sources-using-large-language-models/845FDD146FF8A9283A32BFF0C3160F5F)）。

**[ELBA Proposed Direction]** AI 可研究、分析、提出竞争解释、做 counterfactual comparison、red-team 和 drafting；但不能拥有 Canon authority、Actual replacement、reroll 或 Simulation Progression veto。Reviewer independence 要求独立身份、独立证据绑定、独立提交对象与无自我覆写权，不能仅更换 prompt/persona。

### EC-12 — qualification 必须按 subject、purpose 与 claim 分型

**[External Academic Research] [Established / Mainstream Academic Position]** VVUQ 明确区分 verification（实现是否符合形式模型）、validation（对预定用途是否充分代表现实）和 uncertainty quantification（输入/模型不确定性如何传至结果）（[ASME VVUQ](https://www.asme.org/codes-standards/publications-information/verification-validation-uncertainty)）。

**[ELBA Proposed Direction]** Simulation、Historical World、Causal Model、EHS 与 Historiographical Product 五类 qualification 彼此不传递；全部都不等于 Canon 或 empirical truth。每份 qualification 必须绑定 subject identity、scope、intended use、evidence、assessor、validity period/event、requalification trigger、revocation 与 permitted claims。

### EC-13 — 长期运行的主要风险是语义累积，而非单次 tick 失败

**[ELBA Architecture Implication]** 10–100+ 年后，最危险的问题包括：微小偏差复利、实体数量失控、身份断裂、schema/ontology drift、旧关系悬空、分辨率升降失真、模型假设越出 evidence ceiling、档案与 EHS 引用腐烂、以及后见信息泄漏。需要把 world time、knowledge time、record time、system time 与 decision time 分开；temporal-database 研究区分 valid time 与 transaction time，正说明“何时发生”与“何时被系统相信”是正交问题（[Snodgrass, *Temporal Databases*](https://rts.cs.arizona.edu/pubs/LNCS639.pdf)）。

### EC-14 — anti-game 不等于反对抽象

**[ELBA Proposed Direction]** 应拒绝静态 national score、固定 roster、永恒边界、全局 action menu、event card、tech tree 与为叙事服务的 reroll；但允许有研究目的、因果充分、误差与 claim ceiling 明示、并可被 stress-tested 的抽象。问题不是“抽象还是细节”，而是抽象是否保留关键机制、历史继承和不确定性。

## 1.3 本轮最重要的新增问题

**[ELBA Architecture Implication]** 除任务书已列领域外，本轮发现至少八个足以影响总体架构的问题：

1. **多时钟 epistemic temporality**：发生、被知、被记、被发现、被解释与被治理的时间不同；
2. **semantic/category evolution**：`state`、`nation`、`race`、`citizenship`、`class` 等类别本身随历史变化；
3. **observer/measurement institution**：人口普查、地图、报纸、统计局既观察世界也改变世界；
4. **claim-relative causal closure**：闭合不是一次性全局徽章，而是相对于问题、时间窗、机制与误差容限的责任；
5. **cross-model causal compatibility**：各 federate 单独合理不保证组合后的变量含义、时间与守恒一致；
6. **resolution hysteresis and information debt**：降级会累积将来无法无损恢复的未知；
7. **reflexivity and model intervention**：若模拟结论影响世界内或外的决策，观察与干预可能改变被预测对象；
8. **moral/legal category and mass-violence representation**：暴力、强制迁移、殖民统治与身份分类不能被中性“效率/稳定性分数”吸收。

这些问题在第 30 节给出 core-issue 判定。

---

# 2. Research Method and Evidence Discipline

## 2.1 封闭的项目证据集

**[Existing Project Evidence]** 本报告的项目事实只来自本轮提供或由其索引定位的下列材料：

| Evidence ID | 文件/集合 | 本报告允许使用的地位 |
|---|---|---|
| **ADP-1.1** | `ELBA_WORLD_V3_ARCHITECTURE_DECISION_PACKAGE_v1.1.md` | Governance Decision Draft；所有 META/DEC 均未因本报告而获批 |
| **ADP-1.0** | `ELBA_WORLD_V3_ARCHITECTURE_DECISION_PACKAGE_v1.0.md` | 被 v1.1 重构但保留的历史草案 |
| **IRB-1.1** | `ELBA_WORLD_V3_ARCHITECTURE_DECISION_PACKAGE_v1.1_REVIEW.md` | 第二轮独立架构审查 findings；不是批准 |
| **EFR-1.0** | `ELBA_WORLD_V3_EPISTEMOLOGICAL_FOUNDATION_REVIEW_v1.0.md` | 非 Canon 的研究 review；其中 `[P]` 不自动升级为架构原则 |
| **BC-INDEX** | `BASELINE_CONSOLIDATION_INDEX.json` | 2026-08 baseline 文件身份与导航索引 |
| **BC-00…08** | `BASELINE_CONSOLIDATION` 核心 Markdown 文件 | 以 A/B/C/D 分级的 2026-08-21 evidence baseline |
| **IAR-S/G/R** | `INDEPENDENT_REVIEW_SUMMARY.md`, `CAPABILITY_GAP_FINDINGS.md`, `ARCHITECTURE_RISKS.md`, `RECOMMENDED_DECISIONS.md` | 静态、只读 independent review；findings 与 recommendations 分离 |
| **TASK-DIR** | 本轮任务书 | Project Author Directions 与研究授权；不是 Canon 或 DEC approval |

**[Existing Project Evidence]** BC-00 自身说明：priority dossiers 的 `CURRENT`、`PENDING`、`NOT_GRANTED`、`NOT_AUTHORIZED` 不能脱离其历史时间被当作现在状态；独立 Phase 1A Asset Inventory 文件未找到。因而本报告不填补该缺口，也不把外部学术常识当成项目资产事实。

## 2.2 外部研究方法

**[External Academic Research] [Established / Mainstream Academic Position]** 外部检索覆盖 history/historiography、historical sociology、political science、IR、nationalism/ethnicity、sociolinguistics、demography、economic history、institutional economics、conflict/state formation、historical GIS、network science、complex systems、ABM、system dynamics、computational social science、digital humanities、provenance、VVUQ 与 AI assurance。优先使用 peer-reviewed 论文、major academic monographs、大学/国际组织数据项目和官方标准页面。

研究采用四道过滤：

1. **年代适用性**：现代数据集不得因权威而自动外推到 1891；
2. **概念适用性**：现代 national accounts、ethnic category 或 state border 不得无说明地倒灌；
3. **用途适用性**：descriptive dataset、causal evidence、calibration input 与 benchmark target 分开；
4. **主张适用性**：某方法支持 technical credibility，不意味着 historical truth 或 Canon。

## 2.3 对“共识”和“争议”的处理

**[External Academic Research] [Established / Mainstream Academic Position]** 本报告把如下立场视为强基线：实体/关系随时间变化；观察与来源具有选择偏差；模型 validation 相对于 intended purpose；不确定性需要传播；国家、民族、语言与制度不能无条件等同；网络时间和边类型会影响传播。

**[External Academic Research] [Contested Academic Position]** 本报告不裁定以下争论：世界体系的单一结构逻辑；民族主义究竟以 modernism 还是 ethnosymbolism 为主；国家形成中战争、资本、文化与殖民关系的相对权重；secularization；严格 prediction 在开放社会系统中是否可行；以及 ABM 的 generative sufficiency 可在多大程度上构成历史解释。

## 2.4 推理与禁止项

**[ELBA Architecture Implication]** “外部方法可借鉴”不等于“ELBA 应采用该软件或 schema”。本报告只提出高层 requirements、decision axes 与 research/qualification needs；不提出 module、class、database schema、API、代码或 migration steps。

**[Open Question]** 若 Project Author 后续希望采用某一具体数据集作为 Day-0 或 calibration input，必须另做 provenance、license、temporal coverage、category mapping、measurement uncertainty 与 1891 fitness review。本报告不能授予该适用性。

---

# 3. Current ELBA Architecture Baseline

## 3.1 已有、且证据支持的能力

**[Existing Project Evidence]** BC-00 把 intended system 表述为十层：Foundational Canon；Evidence/Provenance；World Capability；HWS Core；Actual Realization；Formal Execution/Trace；Execution Platform；Local Control Plane；Canon Governance；EHS/Historical Product。archive、version、identity 与 provenance 横切各层。

**[Existing Project Evidence]** HWS 与 Capability 责任分离；Actual output 不自升 Canon；control tools 是 orchestrator 而非第二个 HWS；EHS 在下游消费 qualified Canon/evidence，不改变 HWS；Simulation、Canon、evidence、historiography 与 author interaction 有独立 clocks；immutable bytes 的状态通过 detached authority/current pointers 表达而非重写。

**[Existing Project Evidence]** 在 2026-08-21 baseline 中，HWS 3.5.0 为 accepted frozen Core，Europe-1890 Capability v1.3.1 为 campaign-qualified；runtime 具有 68 actor ontology、64 structural country records、233 technical actor states、45 institution records。HWS 提供 deterministic RNG addressing、hash-chained events、replay、checkpoint 与 fail-closed procedure semantics。

**[Existing Project Evidence]** 同一 baseline 的时间截面是：Actual frontier 1891-08，local Canon frontier 1891-02，EHS research frontier 不晚于 February Canon，March–August tranche 为 `TERMINAL_PASS` 待 governance。这里仅记录历史 evidence snapshot，不声称它仍是当前 frontier。

## 3.2 世界模型的已知边界

**[Existing Project Evidence]** 当前 declared capability 是 Europe-1890 plus mandatory external-boundary actors，不授权“complete global Capability Pack”。China/Qing、Japan 与 Korea/Joseon 在审查的 ontology/runtime/capability text 中缺席；美国、墨西哥过渡体、巴西过渡体、加拿大、埃及与 Mahdist Sudan 等仅构成有限边界覆盖。

**[Existing Project Evidence]** 64 structural countries 共享 18-domain top-level state shape，但 evidence、institution、spatial 与 historiographical resolution 显著不均。多数经济、军事、空间输入为 `QUALIFIED_UNKNOWN`；transport-derived trade/contact edges 不是已验证的历史 bilateral flows。

**[Existing Project Evidence]** runtime 有 102 trade edges 和 101 diplomacy/contact edges，但缺少 rest-of-world aggregate、世界供需/价格反馈、跨境资本/货币网络、migration edges、一般 territorial-owner causality、全球环境/疾病传播以及大部分殖民地子节点。

## 3.3 Actor 与 EHS 的已知边界

**[Existing Review Finding]** HWS agency types 已区分 person、office、institution、faction、organization，并有 lifecycle mutation API；但 polity/country 与 territory 不是 lifecycle entity kind，production federates 未展示内生调用。十个 succession record 均为 `UNKNOWN_BEYOND_CURRENT_DAY0_HOLDER`；February 与 August 间 233 actor 的核心身份、role、authority、goals 等没有已发现的内生演化。

**[Existing Project Evidence]** EHS 1.0 已定义 10A–10L logical workflow、七个 schemas、Writer Firewall、Red-Team protocol、16-stage research workflow、O/E/A/N 与 Source Ecology；pilot 展示 44 O-domain transitions、602 semantic events、176 decisions 和八个 H1 episodes，但 H0=0、H1 高度集中于 Elba/Spain，且没有 mature General History。

**[Existing Review Finding]** 本地只发现一个 reference validator，未发现 resident end-to-end agent/workflow engine。synthesis 可以自报 red-team decision 与 Writer Firewall string，而无需绑定 reviewer identity、独立 review artifact、claim/evidence resolution 或 model/tool provenance；因此当前 EHS 是强方法基础，不是 operational AI Agent assurance architecture。

## 3.4 Governance 与 qualification 的已知边界

**[Existing Review Finding]** exact-byte doctrine、immutable archive、detached authority 与 explicit promotion 是现有强项；live conformance、issuer authentication、revocation/freshness、clone/restore semantics、runtime-environment identity 与 cross-version compatibility 尚未闭合。独立审查还发现 active controller 40-file source 与 qualified 41-file baseline 漂移，以及 Canon-delivery → config trust-root rebinding 的静态风险路径。

**[ELBA Architecture Implication]** 下一代设计必须以这些能力为 foundation，而不是宣称它们已经覆盖未来目标；也不能以“未来总体架构研究”为由撤销或修改任何现存 Canon、qualification 或 Actual。

---

# 4. Project Author Directions

下列七项只做准确重述与研究性边界说明。

## 4.1 AUTHOR-DIR-01 — Core process

**[Project Author Direction]** `Simulation / Historical World Generation → Observation / Historical Knowledge → Explanation / Historiography → Writing / Historical Product`。

**[ELBA Architecture Implication]** 四段之间需要显式 admissibility、provenance 和 feedback restrictions；尤其不能把 historiographical inference 倒写为 world event。

## 4.2 AUTHOR-DIR-02 — Plural research program

**[Project Author Direction]** 当前优先级为 Actual continuation / conditional future exploration > possibility-space / counterfactuals > mechanism explanation > historiographical product。ELBA 不被缩减为单一论文问题模型；问题可从生成历史中出现。

**[ELBA Architecture Implication]** 仍需给每一次研究运行声明 mode、question、horizon、claim type 与 comparison set，否则一个多目标 world platform 会产生无法 qualification 的泛化主张。

## 4.3 AUTHOR-DIR-03 — Frozen foundation, generated Actual, asynchronous governance

**[Project Author Direction]** 1814–1890 Foundational Canon 冻结；1891-01-01 后 Actual 由 historical-world system 生成。Simulation Progression 不依赖 AI/EHS/historian/Canon reviewer 的月度授权；只有真实 technical/integrity fail-closed 可以自动阻断。世界可按日、月、季度、tranche、年或历史阶段连续运行，具体节律仍待决定。Canon Admission 异步，Actual/Canon/EHS frontiers 可不同步。

**[ELBA Architecture Implication]** 必须区分执行完整性 gate 与 epistemic/governance review；后者可限制 claims 或 Canon admission，但不能获得世界推进 veto。更长 execution cadence 不能消除 checkpoint、branch identity 与 boundary audit 的需要。

## 4.4 AUTHOR-DIR-04 — Global causal coverage + dynamic multi-resolution

**[Project Author Direction]** 整个世界保持因果在场，但不是所有区域、人物和变量永远最高分辨率。重要性上升时可提高分辨率，暂时低材料性部分可降低；identity、state、relationships 与 causal interfaces 必须可恢复。Europe 不得成为永久本体核心。

**[ELBA Architecture Implication]** 需决定 materiality、promotion/demotion、loss budget、hysteresis、interface conservation 与 qualification envelope；这些不是对方向本身重新投票。

## 4.5 AUTHOR-DIR-05 — Evolving historical agent ecology

**[Project Author Direction]** Country 不再只是 state vector；state vector 保留为 material/structural layer。目标包含 identity、institutions、authority、capacity、interests、perception/misperception、memory/collective memory、strategic culture、relationships/coalitions、decision、learning/adaptation、legitimacy 与完整 lifecycle，并覆盖 person/office/organization/faction/movement/polity 等。

**[ELBA Architecture Implication]** `Country` 自身应被拆成 polity/state/government/regime/territory/population/institutional ecology 等关系，而非用更大的单一对象模拟全部。

## 4.6 AUTHOR-DIR-06 — Historical Cognition / Historiography System

**[Project Author Direction]** EHS 目标是完整 Historical Cognition/Historiography System 与高度自动但受约束 AI agents。AI 可 research、source analysis、question/rival-hypothesis generation、causal analysis、counterfactual comparison、Red-Team、synthesis、drafting；无 Canon authority、Actual replacement authority、reroll authority 或 Simulation Progression veto。

**[ELBA Architecture Implication]** 权限边界必须由 artifact identity、scope-correct authority 与 independent evidence binding 支持，而非仅靠 prompt 声明。

## 4.7 AUTHOR-DIR-07 — V3 label

**[Project Author Direction]** “V3”是当前 architecture-review 工作标签；正式 generation/version lineage 仍属 META architecture 问题。

**[ELBA Architecture Implication]** 本报告沿用 META-V3/DEC-V3 名称仅为可追溯性，不把它解释为已发布 generation。

---

# 5. Complete Core Problem Map

## 5.1 问题域地图

| Core domain | 必须回答的 architecture question | 若遗漏的系统性失败 | 主要 owner / affected DEC |
|---|---|---|---|
| System subject & authority | “ELBA WORLD V3”绑定哪些 subject/version/trust roots；谁能批准、qualification、Canon、撤销 | status 漂移、自批、错误继承 | META-V3-001, DEC-V3-005 |
| Research program | world continuation 与具体研究问题如何共存；prediction/explanation 边界为何 | 全能但不可检验；或退化成单题模型 | DEC-V3-006 |
| Canon/frontier | 1891 边界、继承面、UNKNOWN、ongoing process、no future leakage | frozen past 与 generated future 接缝失真 | DEC-V3-007 |
| Historical worldhood | 哪些状态、实体、约束、关系、因果、观察条件是最低充分 | 只有 state transition，没有历史世界 | DEC-V3-001 |
| Entity ecology | 什么存在；什么行动；什么代表什么；如何 birth/split/merge/death/succeed | 永恒 roster、身份断裂、国家拟人化 | DEC-V3-003；建议拆分 |
| Global causal coverage | 哪些 actors/systems/networks/flows 必须 causally present | 外部世界成为无因噪声 | DEC-V3-002 |
| Resolution governance | 八类 resolution 如何升降、保存与 qualification | 晋升造史、降级删史、Europe 永恒核心 | DEC-V3-008 |
| Causal time semantics | event/process/structure、并发、延迟、顺序、feedback 如何执行 | manifest order 变成隐藏理论 | 建议新增独立 DEC |
| Domain mechanisms | 人口、制度、战争、经济、技术、环境、信息、宗教等如何交互 | 各域成为互不守恒的数值 buff | DEC-V3-001/002/003；profiles |
| Uncertainty & branches | 不确定性类型、randomness、ensemble、counterfactual、Actual identity | reroll、伪概率、Actual/非 Actual 混淆 | DEC-V3-009；建议新增 DEC |
| Observation/source ecology | 世界如何产生、保存、丢失与暴露痕迹 | omniscient historian；synthetic evidence loop | DEC-V3-009, DEC-V3-004 |
| Historiography/AI | claims、hypotheses、review、synthesis、writer 与 AI authority | AI 自证、来源幻觉、叙事污染 Actual | DEC-V3-004/009 |
| Qualification & claims | 什么 subject 在何用途下允许说什么 | technical PASS 被写成 historical truth | DEC-V3-005 |
| Long-run continuity | ontology/category/version/identity 如何跨 10–100+ 年演化 | 数十年后不可解释、不可 replay | META, DEC-V3-003/005/009 |
| Ethics/category risk | 暴力、殖民、身份、民族、race、class 如何避免现代化与游戏化 | 伤害被 score 化；类别权力不可见 | DEC-V3-001/003/004/009 |

## 5.2 层级关系

**[ELBA Architecture Implication]** 问题的逻辑依赖不是 DEC 数字顺序：

1. subject/authority 与 common qualification semantics 提供治理外壳；
2. research program 与 1814/1891 boundary 定义用途和起点；
3. historical-world definition 决定什么必须存在；
4. global causal coverage 与 resolution governance 决定何者以何种粒度在场；
5. entity ecology 与 domain mechanisms 决定世界如何行动和变化；
6. causal-time/uncertainty semantics 决定变化如何执行并如何分支；
7. observation/provenance 决定世界如何成为可知对象；
8. EHS/AI 决定如何解释与写作；
9. subject-specific qualification profiles 最后才能规定允许的 claims。

**[Open Question]** Architecture Decision Package 是否接受新增独立的 `Causal Time / Execution Semantics` 与 `Uncertainty / Branch Identity` 决策记录，或把它们作为现有 DEC 的明确子决策？第 34 节给出拆分建议，但不指定最终编号。

---

# 6. Dynamic Historical Entity Ecology

## 6.1 Academic baseline

**[External Academic Research] [Established / Mainstream Academic Position]** 社会世界中的 entities 并非只按主权国家分类。组织生态研究把 organization 的 founding、change、competition 与 mortality 作为长时段对象（[Hannan & Freeman, *Organizational Ecology*](https://www.hup.harvard.edu/books/9780674643499)）；contentious-politics 传统把 movement、campaign、brokerage、boundary activation 与 repertoire 当作动态过程，而非固定“反对派单位”（[Tilly, *Regimes and Repertoires*](https://press.uchicago.edu/ucp/books/book/chicago/R/bo4100797.html)）。

**[External Academic Research] [Established / Mainstream Academic Position]** 行动者通常具有 bounded rationality，且组织环境塑造其可见选项与选择过程；行为还可能遵循“适当性逻辑”——角色、身份、规则与正当性——而不仅是后果最大化（[Simon tradition review](https://link.springer.com/article/10.1007/s10203-024-00436-2); [March & Olsen](https://ideas.repec.org/p/erp/arenax/p0026.html)）。国家决策者的 perception/misperception 也不能由 objective state 直接推导（[Jervis, *Perception and Misperception*](https://www.jstor.org/stable/j.ctvc77bx3)）。

## 6.2 Entity、actor、office 与 aggregate 的边界

**[ELBA Architecture Implication]** 建议以四个正交判断取代单一 `actor_type` 想象：

| 判断 | 核心问题 | 例子 |
|---|---|---|
| **Identity-bearing entity** | 是否可跨时间被指认为“同一或继承相关对象”？ | person、office、organization、territory、treaty、population category |
| **Agent** | 是否能基于可得信息与权限作出选择并造成 effect？ | person、cabinet、military command、firm、movement committee |
| **Represented collective** | 谁能、在什么条件下代表该 collective？ | government 代表 state；union committee 代表 members；使节代表 sovereign |
| **Analytical aggregate** | 该对象是否只是观察/模型聚合，而无自身 authority？ | population cohort、market index、macro-region、risk class |

同一对象可跨类别变化：movement 可能形成 organization；organization 可能 capture government；government 可能失去实际控制但保留外部承认；diaspora network 可能无统一 command，却能通过汇款、媒体和组织产生因果贡献。

## 6.3 必须覆盖的 entity ecology

**[ELBA Proposed Direction]** 下一代 world ontology 至少应能表达下列概念区别；这不是数据库 schema：

| Family | 必须保留的历史区别 |
|---|---|
| Persons | 生卒、身份主张、技能、关系、office holding、信息与记忆；person 不等于 office |
| Offices | 法定/事实权限、vacancy、holder、delegation、contested appointment、succession rule |
| Organizations | membership、resources、governance、internal factions、jurisdiction、founding/merger/dissolution |
| Factions & coalitions | 可重叠、短暂、议题特定、可背叛或重组；不必拥有法人连续性 |
| Movements | network、shared claims、repertoire、mobilization、organization density；不能预设统一 leader |
| Governments | 对 state/polity 提出统治权并实际控制若干 apparatus 的组合；可 competing |
| Regimes | 权力取得、分配、约束与正当化的规则结构；更换不必终结 state |
| Polities/states/empires | territorial jurisdiction、sovereignty claims、recognition、fiscal/coercive apparatus、constituent relations |
| Dependencies/colonies/protectorates | sovereignty、administration、external representation、fiscal/military control可能由不同主体持有 |
| Territories/places | material space、jurisdiction、control、use、name、meaning、boundary history分离 |
| Populations/groups | demographic persons 与被分类/自认/组织化的 ethnic、national、linguistic、religious、class groups 分离 |
| Diasporas/transnational networks | 多地 membership、origin/host ties、remittance、media、association 与 political mobilization |

## 6.4 Agency composition

**[ELBA Proposed Direction]** 对确属 agent 的对象，研究支持以下组合维度，但不要求所有 agent 以相同内部结构实现：

1. identity 与 boundary；
2. institutional location、role 与 authority；
3. material capacity 与 access，不等于正式权力；
4. interests、commitments、values 与 legitimacy needs；
5. perception、misperception、information access 与 uncertainty；
6. episodic、institutional、collective 与 strategic memory；
7. relationships、membership、coalitions、obligations 与 rivalries；
8. decision mechanism、agenda setting、deliberation、delegation 与 veto；
9. learning、adaptation、habit、doctrine 与 repertoire change；
10. lifecycle、lineage、capture、incapacity、death 与 succession。

**[External Academic Research] [Established / Mainstream Academic Position]** Collective memory 不是简单存储在一个国家向量中的事实列表，而是在社会框架中重构（[Halbwachs, *On Collective Memory*](https://press.uchicago.edu/ucp/books/book/chicago/O/bo3619875.html)）。

## 6.5 Known failure modes

**[ELBA Architecture Implication]** 必须防止：

- **state anthropomorphism**：让“法国”像一个一致的人直接最大化 utility；
- **office/person fusion**：领导人死亡导致 office 或 state 一同消失，或继任者自动继承个人记忆；
- **organization/aggregate fusion**：把“工人”“民族”“教会”当作有单一意志的 actor；
- **authority/capacity fusion**：法定命令被视为必然执行；
- **memory/world-truth fusion**：agent 立即知道所有真实 event；
- **fixed repertoire**：身份、目标、role menu 永久不变；
- **lifecycle as label change**：split/merge 只改名称，不处理关系、财产、人员、债务和档案；
- **AI-created agency**：语言模型产生一个 plausible movement 名称即令其存在。

## 6.6 Direction and open questions

**[ELBA Proposed Direction]** 保留 material/structural state layer，但把行动、代表权和 lifecycle 放入 entity ecology；以“谁在何时、基于何种信息、凭何权限、通过何制度、对何对象作出何种承诺/行动”作为 actor trace 的最低语义。

**[Open Question]** 哪些 entity kinds 必须拥有内部 decision mechanism，哪些只需 state/lifecycle，哪些可在低分辨率下作为 aggregate/interface？

**[Open Question]** collective actor 的代表权如何从 membership、office、recognition、coercion 与实际 compliance 中产生，又如何争议化？

---

# 7. Polity / State / Sovereignty / Territory Lifecycle

## 7.1 Conceptual baseline

**[External Academic Research] [Established / Mainstream Academic Position]** state continuity、state identity、succession、recognition、government continuity 与 territorial control 是相关但不同的问题。COW 的 State System Membership 提供 1816 年以来成员状态的编码实践，但其 membership criteria 是研究操作化，不是完整国家本体（[COW State System Membership](https://correlatesofwar.org/data-sets/state-system-membership/)）。CShapes 记录 1886–2019 全球国家边界及 dependent territories，并对欧洲延伸至 1816；它提供历史 GIS 边界实践，不提供国家内部制度、债务或实际 sovereignty 的全部语义（[CShapes](https://icr.ethz.ch/data/cshapes/)）。

**[External Academic Research] [Contested Academic Position]** 国际法中的 continuity/succession 分类并不总是整齐；学术讨论明确批评把两者当作无歧义二分（[Cambridge discussion](https://www.cambridge.org/core/books/sovereignty-statehood-and-state-responsibility/room-for-state-continuity-in-international-law-a-constitutionalist-perspective/CDDD3761009E478C171DF710B4D46C03)）。因此模型不能把“首都易手”“王朝结束”“领土变化”自动映射为国家死亡。

## 7.2 Sovereignty as a bundle of relations

**[ELBA Architecture Implication]** 对 1891 及其后世界，sovereignty 至少需要区分：

- internal legal claim；
- effective territorial control；
- administrative control；
- external representation/treaty competence；
- fiscal extraction 与 debt responsibility；
- coercive command；
- recognition by specific external actors；
- suzerainty、protectorate、dependency、condominium 或 autonomy 等层级/共享关系；
- population/citizenship or subjecthood relation。

这些维度可分属不同 entities，且可 disputed/UNKNOWN。将 sovereignty 做成一个 0–1 flag 会错误表示 empire、protectorate、occupation、civil war 和 unrecognized state。

## 7.3 Lifecycle events and processes

**[ELBA Proposed Direction]** polity/state lifecycle 应允许 formation、recognition、constitutional transformation、territorial accession/cession、annexation、occupation、secession、union、federation、partition、collapse、continuity claim、succession settlement 与 extinction。每一项都可能是过程而非单一 event，并允许多方冲突主张。

## 7.4 Successor inheritance surface

**[ELBA Architecture Implication]** successor inheritance 不能由单一 `successor_id` 解决。至少逐项决定：

| Inheritance object | 可能结果 | 必须保留的争议/证据 |
|---|---|---|
| Territory & jurisdiction | whole/partial/contested/occupied | de jure claim、de facto control、boundary uncertainty |
| Population status | citizenship/subjecthood choice、automatic assignment、statelessness、dual claim | law、practice、migration、identity |
| Public debt & assets | proportional、territorial、negotiated、repudiated | creditors、currency、guarantees、settlement |
| Treaties & memberships | continuity、clean slate、selective succession、contested | treaty type、counterparty recognition |
| Military forces | transfer、division、demobilization、defection、private capture | command、personnel loyalty、materiel location |
| Institutions & law | continuity、replacement、partial carryover、local divergence | formal rule vs actual practice |
| Archives & records | transfer、division、capture、loss、copy | custody、access、secrecy、provenance |
| Memory & legitimacy claims | adoption、rejection、competition | actor narratives，不等于 world truth |
| Diplomatic recognition | actor-specific and time-varying | recognizing actor、scope、effective date |

**[External Academic Research] [Established / Mainstream Academic Position]** 联合国 succession 文书将 state property、archives、debts、treaties 与 nationality 分开处理，恰好说明 inheritance 不是一个布尔开关（[UN legal materials](https://legal.un.org/diplconf_records/1983_succession/)）。但这些文书的法律地位与历史时期适用性必须逐案限定。

## 7.5 Atomicity without instant homogeneity

**[ELBA Proposed Direction]** “atomic transition invariant”应表示同一因果提交中不能产生相互矛盾的 owner/authority/identity references；它不意味着社会现实瞬间同质化。转型后可以合法存在 competing governments、overlapping law、split military command、delayed recognition、old tax routines 与 local institutional continuity。

## 7.6 Failure modes and open questions

**[ELBA Architecture Implication]** 主要失败包括：地图边界变化却 actor identity 不变且无 lineage；state death 连带删除债务/条约；regime change 被误作 state succession；colonial territory 无自身人口与机构；recognition 由全局布尔值决定；档案由继承者无条件全知。

**[Open Question]** ELBA 的 state/polity identity continuity 由哪些 scope-correct criteria 判断：self-claim、institutional continuity、territory/population、international recognition、legal settlement，还是组合？谁有权在 contested case 中给出 Actual-world operational identity，而不把它冒充最终史学判断？

---

# 8. Government / Regime / Revolution / Coup / Civil War

## 8.1 Why one scalar transition is insufficient

**[External Academic Research] [Established / Mainstream Academic Position]** 政治制度可能渐进层叠、漂移、转换或耗竭，而不只在革命时离散替换（[Mahoney & Thelen, *Explaining Institutional Change*](https://books.google.com/books/about/Explaining_Institutional_Change.html?id=PACmgwrYeRMC)）。Contentious politics 也把 revolution 视为组织、联盟、repertoire、state response 与机会结构相互作用的过程。

**[External Academic Research] [External Modeling / Dataset Practice]** Powell–Thyne coups dataset 主要覆盖 1950 年以后；Geddes–Wright–Frantz autocratic-regime data 覆盖 1946–2010。它们可借鉴事件定义和 regime spell 实践，不能直接填充 1891 世界（[coups data](https://jonathanmpowell.com/coups/); [autocratic regimes](https://sites.psu.edu/dictators/)）。

## 8.2 Layered political transition

**[ELBA Proposed Direction]** 对 coup、revolution、civil war、constitutional crisis 与 regime transition，至少分辨下列变化速度：

| Temporal layer | 可能迅速变化 | 通常不会因一次 event 自动完成 |
|---|---|---|
| Immediate | office holder、command post、capital control、legal proclamation、communications、emergency authority、loyalty declarations | nationwide compliance、recognition、legitimacy、tax collection |
| Short/medium | cabinet/army/police reorganization、factional coalition、provincial alignment、law enforcement、payroll、credit access | bureaucratic skill、institutional routines、social identity |
| Medium/long | constitutional practice、property settlement、land relations、education、citizenship、party system、state capacity | collective memory、demography、language shift、deep legitimacy |

## 8.3 Civil war semantics

**[External Academic Research] [External Modeling / Dataset Practice]** UCDP 区分 state-based、non-state 与 one-sided violence，并有明确阈值和 actor definitions；其系统数据主要从 1946 年开始，适合借 definition/uncertainty practice，不是 1891 data source（[UCDP definitions](https://www.uu.se/en/department/peace-and-conflict-research/research/ucdp/ucdp-definitions)）。

**[ELBA Architecture Implication]** civil war 需要允许：territorial control 随时间变化；regular/irregular forces；foreign sponsorship；local governance；desertion与defection；civilian displacement；multiple claimants；分层 war aims；以及 conflict termination 与 political settlement 不同步。国家不能仅有 `civil_war=true` 与统一 national capacity penalty。

## 8.4 Government, regime, and state continuity

**[ELBA Proposed Direction]** government 是持有/主张特定 governing offices 与 apparatus 的 actor constellation；regime 是取得、使用和限制权力的规则；state/polity 是更长时段的 jurisdictional/relational entity。三者的生命周期必须可分别变化并相互影响。

## 8.5 Open questions

**[Open Question]** 在 competing government 情况下，谁拥有国际 treaty action、谁控制国内 law、谁被 specific foreign actor 承认，应否逐关系决定？

**[Open Question]** 哪些 transition invariants 是世界完整性 fail-closed，哪些只是 historical plausibility/qualification failure，不能阻断 Simulation Progression？

---

# 9. Population / Ethnicity / Nation / Identity Dynamics

## 9.1 Population is not identity

**[External Academic Research] [Established / Mainstream Academic Position]** demographic population 是按出生、死亡、年龄、性别、家庭、迁移与居住等观察/估计的人员集合；ethnic/national category 则涉及自我认同、他者分类、政治相关性、边界与动员。EPR 只编码被认为“politically relevant”的 ethnic groups，且核心时段为二战后；它说明 group inclusion 是研究规则，不是世界中所有群体的自然清单（[EPR](https://icr.ethz.ch/data/epr/)）。

**[ELBA Proposed Direction]** person 可同时拥有多重、强度不同、情境相关的语言、宗教、地方、帝国、阶级、职业与 national identifications；group category 可由 state census、church、movement、scholar、foreign power 或本人采用，且这些分类不必相同。

## 9.2 Nation and nationalism

**[External Academic Research] [Contested Academic Position]** 主要解释传统可粗分为：

- **modernist**：nation/nationalism 与 mass education、print、industrialization、centralized state 等现代过程密切相关；
- **ethnosymbolist**：既有 myths、memories、symbols 与 ethnic ties 对现代 nation formation 有持续约束；
- **constructivist/institutional**：categories 与 boundaries 在政治竞争、组织、普查、战争和制度中形成并改变；
- **practice/banal approaches**：日常分类、例行符号与组织实践维持 nationhood。

本报告不选择唯一学派。Architecture 的责任是允许 competing mechanisms 被提出和检验，而不是把某一理论硬编码成 universal law。

## 9.3 Nation-building mechanisms

**[ELBA Architecture Implication]** nation-building 不能等于一个 monthly `nationalism +x`。潜在机制包括 schooling、conscription、bureaucratic classification、standard language、press/telegraph、ritual、maps/census、transport integration、war、migration、party/movement organization、colonial rule、religious institutions 与 repression；同一机制可产生整合、排斥、反动员或 regional nationalism。

## 9.4 Demographic processes

**[External Academic Research] [External Modeling / Dataset Practice]** IPUMS International harmonizes census microdata，但国家/年份覆盖不均且 source categories 各异（[IPUMS International](https://international.ipums.org/)）；HYDE 提供长时段人口与土地使用估计，是 gridded reconstruction 而非逐人世界真相（[HYDE 3.2](https://essd.copernicus.org/articles/9/927/2017/)）。DEMIG C2C 的 bilateral flows 主要从 1946 年开始；早期 aggregate totals 也不等于完整 origin-destination network（[DEMIG](https://www.migrationinstitute.org/data/demig-data/demig-c2c-data)）。

**[ELBA Proposed Direction]** 表达人口 stock 与 births/deaths/migration/household formation；迁移同时改变 origin、destination、family networks、labor、disease exposure、citizenship、remittances 与 identity politics。人口数字必须携带估计方法与 uncertainty，而非虚假个位精度。

## 9.5 Failure modes and open questions

**[ELBA Architecture Implication]** 避免：primordial group roster；每人唯一 ethnic label；census category 等于 self-identity；identity 自动决定政治行为；assimilation 是单向线性；migration 只是人口数搬移；“national unity”作为无来源 scalar。

**[Open Question]** 低分辨率人口如何保留内部异质性，使未来 resolution promotion 不会凭空发明 age/sex/class/language/religion distribution？

---

# 10. Language Dynamics

## 10.1 Distinct dimensions

**[External Academic Research] [Established / Mainstream Academic Position]** Language 与 ethnicity 不同；语言生态至少涉及 competence、use、domain、literacy、intergenerational transmission、prestige、official status、education、media、mobility 与 bilingualism。UNESCO language-vitality framework 把代际传承、speaker numbers/proportions、使用领域、媒体、新领域与 documentation 等分开（[UNESCO Language Vitality](https://unesdoc.unesco.org/ark:/48223/pf0000183699)）。

**[External Academic Research] [Contested Academic Position]** Abrams–Strogatz 等竞争模型把 language shift 简化为 status 与 population proportions，展示了形式机制价值，也因忽略 bilingualism、institutions、identity 和空间异质性受到扩展与批评（[Abrams & Strogatz](https://www.nature.com/articles/424900a); [Kandler review/model](https://pmc.ncbi.nlm.nih.gov/articles/PMC5441700/)）。

## 10.2 Architecture requirements

**[ELBA Proposed Direction]** 至少区分：

- person/community competence 与 actual use；
- household、market、school、army、administration、religion、press 等 domains；
- spoken、written、standardized、dialect continuum 与 script；
- official/legal status、schooling policy 与 enforcement capacity；
- prestige、economic mobility、network reach 与 identity attachment；
- language shift、maintenance、revival、koineization、standardization 与 language death；
- multilingual institutions 与 translation/brokerage。

## 10.3 Dataset limits

**[External Academic Research] [External Modeling / Dataset Practice]** Glottolog 提供 language/family/reference catalog，WALS 提供 structural features，APiCS 提供 contact-language structures；三者都不是 1891 global speaker counts、language-use domains 或 political salience 数据库（[Glottolog](https://glottolog.org/), [WALS](https://wals.info/), [APiCS](https://apics-online.info/)）。Language-minority ABM 可借用 household/network/education mechanisms，但需历史 calibration（[JASSS language-minority model](https://www.jasss.org/22/4/3.html)）。

## 10.4 Failure modes and open questions

**[ELBA Architecture Implication]** 不得用 `one actor = one language`，不得把 official language 当成 universal competence，不得把 language death 当作 speaker count 到零的瞬时 event，也不得从 modern linguistic classification 反推历史 actors 自己使用相同 categories。

**[Open Question]** ELBA 是否需要在低分辨率 world coverage 中保存 language-use distributions 与 institutional domains，还是仅保存会影响跨境/政治因果的 interface variables？证据 ceiling 如何设定？

---

# 11. Institutions / State Capacity

## 11.1 Strong baseline and disputes

**[External Academic Research] [Established / Mainstream Academic Position]** Institutions 是塑造互动的 formal/informal rules 与 practices，不能与 organizations 等同（[North, *Institutions, Institutional Change and Economic Performance*](https://www.cambridge.org/core/books/institutions-institutional-change-and-economic-performance/AAE1E27DF8996E24C5DD07EB79BBA7EE)）。Ostrom 的 IAD 传统强调 rules-in-use、action situations 与 nested governance，而非只有法律文本（[IAD review](https://www.cambridge.org/core/journals/journal-of-institutional-economics/article/laws-norms-and-the-institutional-analysis-and-development-framework/D5A406119308DAEA1F3226FC803282FE)）。

**[External Academic Research] [Contested Academic Position]** 战争与 coercion、capital、bargaining、colonial extraction、elite competition、law、religion、infrastructure 与 knowledge systems 对 state formation/capacity 的相对权重高度有争议。Tilly 的 coercion/capital 传统很有影响，但不应未经检验地全球普适化（[Tilly book record](https://books.google.com/books/about/Coercion_Capital_and_European_States.html?id=b1FzvFLSBBUC)）。

## 11.2 Capacity is multidimensional

**[ELBA Proposed Direction]** state/institutional capacity 至少分开：

- fiscal extraction and accounting；
- administrative reach and information；
- coercive capability and command compliance；
- legal adjudication/enforcement；
- infrastructure provision and maintenance；
- public-health/education capability；
- monetary/financial capacity；
- personnel competence, corruption and patronage；
- territorial unevenness；
- legitimacy/compliance，不等于 coercion。

Formal authority、available resources、organizational routine、local intermediary cooperation 和 actual outcome 不能压成一个 score。

## 11.3 External data practice

**[External Academic Research] [External Modeling / Dataset Practice]** Historical V-Dem 将若干民主/制度指标追溯到 1789，但只覆盖约 80 个 polities，并依赖 expert-coded estimates（[Historical V-Dem](https://www.v-dem.net/about/historical-v-dem/)）。Hanson–Sigman state-capacity 数据覆盖 1960–2015，不能直接用作 1891 calibration（[State Capacity Dataset](https://www-personal.umich.edu/~jkhanson/state_capacity.html)）。Seshat 的多变量、时段化编码可借鉴 codebook/uncertainty practice，但其 polity units 和 coding judgments 不应自动成为 ELBA ontology（[Seshat codebook](https://seshatdatabank.info/sitefiles/code-book-4.20.2021.pdf)）。

## 11.4 Failure modes and open questions

**[ELBA Architecture Implication]** 主要失败是：capacity scalar；law-on-books 自动生效；central state capacity 均匀覆盖 territory；institutional change 即时且无反作用；corruption 只是负值；殖民 apparatus 被视为与 metropolitan administration 同一机制。

**[Open Question]** 哪些 capacity dimensions 是所有 polity 的最低因果接口，哪些只能在 evidence-rich/high-resolution 情况下展开？

---

# 12. War / Security / Military Systems

## 12.1 War is an organizational and material process

**[External Academic Research] [Established / Mainstream Academic Position]** 战争不只是两国 military score 比较。它同时依赖 mobilization、personnel、command、doctrine、training、logistics、transport、finance、industry、intelligence、alliances、morale、weather、disease、domestic legitimacy 与 war aims。COW 提供 interstate/intrastate/extra-state/non-state wars、MIDs、alliances、national capabilities 等可比较编码传统；这些 dataset 是研究构造，不能替代完整机制（[COW datasets](https://correlatesofwar.org/data-sets/)）。

**[External Academic Research] [External Modeling / Dataset Practice]** ATOP 从 1815 年开始编码 alliance treaty obligations，适合研究承诺类型与起止 spell；treaty obligation 不等于实际履约或军事可用性（[ATOP](https://www.atopdata.org/)）。COW MIDs 覆盖 1816–2014 的 militarized disputes，但 event coding 与 casualty/issue thresholds 仍是分析选择（[MIDs](https://correlatesofwar.org/data-sets/mids/)）。

## 12.2 Required distinctions

**[ELBA Proposed Direction]** 军事/安全域至少需要区分：

| Dimension | 必须避免的简化 |
|---|---|
| Forces | paper establishment ≠ trained/available units；metropolitan ≠ colonial/local forces |
| Command | legal command ≠ obedience；多重 command、defection、coup allegiance可变 |
| Logistics | personnel count ≠ deployable power；rail/port/shipping/supply/maintenance决定 reach |
| Doctrine & learning | technology possession ≠ effective employment；war experience 改变 organization |
| Intelligence/perception | objective adversary state ≠ perceived threat/capability |
| Alliances | signed treaty ≠ automatic participation；obligation、interpretation、domestic approval不同 |
| War aims | 可分层、改变、冲突；termination 不等于 settlement |
| Civilian relation | requisition、displacement、occupation、one-sided violence、disease与production反馈 |

## 12.3 Security dilemma and escalation

**[External Academic Research] [Contested Academic Position]** deterrence、security dilemma、organizational process、misperception、domestic politics 与 imperial competition 对 escalation 的解释相互竞争。Architecture 不应固定“军备增长必然战争”或“理性 deterrence 总有效”，而应允许这些机制成为不同 causal model families。

## 12.4 Known failure modes

**[ELBA Architecture Implication]** 避免：单一 army strength scalar；固定行动菜单；战争由一次 dice roll 结算；领土自动归 winner；casualty 不反馈人口/家庭/财政；军队与政府永远同一 actor；技术 tree 自动增加 combat power；外部殖民军/海运因 roster 缺席无法行动。

**[Open Question]** global low-resolution military interface 最低需要保留哪些变量，才能让 absent-region naval power、arms flows、colonial troops 和 alliance obligations 对 focal history causally present？

---

# 13. Economy / Finance / Global Markets

## 13.1 Historical economy is not GDP plus growth

**[External Academic Research] [Established / Mainstream Academic Position]** 经济史数据通常是后设重建；Maddison Project 的 long-run GDP/population estimates 对跨时比较极有价值，但不是 contemporaneous 1891 actor knowledge，也不能表达 distribution、informal production、colonial extraction 或 household welfare 的全部（[Maddison Project](https://www.rug.nl/ggdc/historicaldevelopment/maddison/?lang=en)）。现代 GDP concept 倒灌到 1891 会产生 measurement/category anachronism。

**[External Academic Research] [External Modeling / Dataset Practice]** CEPII TRADHIST 构建 1827–2014 bilateral trade，早期覆盖显著不平衡，适合外部 benchmark 与 missingness 研究，不宜被当作无误差完整网络（[TRADHIST](https://www.cepii.fr/cepii/en/bdd_modele/bdd_modele_item.asp?id=32)）。Jordà–Schularick–Taylor macrohistory 从 1870 年左右提供部分国家的长期 macrofinancial series，覆盖范围不是全球 1891（[JST Macrohistory](https://sites.google.com/site/oscarjorda/home/macrofinancial-data)）。

## 13.2 Required economic layers

**[ELBA Proposed Direction]** 至少区分：

- population/household livelihoods、wages、prices、food security 与 inequality；
- sectors、firms、labor relations、land/tenure 与 production capacities；
- stocks/flows：capital stock、inventory、debt、tax、spending、imports/exports；
- money、currency regimes、exchange、reserves、credit、banks 与 defaults；
- transport/shipping/insurance/communications constraints；
- bilateral/multilateral trade、commodity-specific markets、world prices 与 substitution；
- formal economy、informal/coercive labor、colonial transfers 与 nonmarket production；
- actor perception：government/bank/merchant 所知数据与 world state 分离。

## 13.3 Global finance and contagion

**[External Academic Research] [Established / Mainstream Academic Position]** 1890 Baring Crisis 展示 sovereign/provincial debt、London banking、Argentina 与区域 contagion 的跨境联系；它适合作为 ELBA global-interface stress test，而不是一组固定 replay target（[NBER, *The Baring Crisis and the Great Latin American Meltdown*](https://www.nber.org/system/files/working_papers/w13403/w13403.pdf)）。

**[External Academic Research] [Contested Academic Position]** Classical gold-standard era 的 adjustment、credibility、capital mobility 与国内成本在经济史中存在争论；“gold standard”本身也有不同制度实践（[EH.net overview](https://eh.net/encyclopedia/gold-standard/)）。不能用一个 universal gold constraint 方程覆盖所有 polity。

## 13.4 Failure modes and open questions

**[ELBA Architecture Implication]** 主要失败：GDP score 决定全部；real/nominal 混淆；货币制度无 balance-sheet effects；贸易边只由距离决定；世界价格由 focal region 内生却声称全球；殖民地只是帝国 bonus；金融危机作为随机 event card；早期估计给出无 uncertainty 的精确值。

**[Open Question]** global causal coverage 的 economic minimum 是否按 commodity/finance/shipping networks 而非国家 roster 定义？不同市场需要何种动态 resolution？

---

# 14. Technology / Infrastructure / Diffusion

## 14.1 Invention, adoption, use, and impact are different

**[External Academic Research] [Established / Mainstream Academic Position]** Cross-country Historical Adoption of Technology (CHAT) 收集 100 多种技术、150 多国、1800 年以来 adoption indicators，展示 adoption timing 的比较实践；数据异质且“拥有/安装”不等于有效使用或社会后果（[CHAT](https://www.nber.org/research/data/cross-country-historical-adoption-technology)；[Comin & Hobijn paper](https://www.nber.org/papers/w15319)）。技术扩散受 skills、capital、infrastructure、institutions 和 complementary technologies 约束（[WIPO diffusion report](https://www.wipo.int/web-publications/world-intellectual-property-report-2026/en/1-how-do-new-technologies-diffuse.html)）。

## 14.2 Architecture requirements

**[ELBA Proposed Direction]** 分开：

1. knowledge/invention；
2. prototype与commercial availability；
3. adoption decision；
4. installed stock 与 geographic reach；
5. operation、maintenance、skills 与 reliability；
6. organizational/institutional complement；
7. productivity、military、information、environmental与social impacts；
8. learning、standardization、lock-in 与 obsolescence。

Infrastructure 是 networked stock with capacity, bottlenecks, ownership, access and maintenance，不是一次建设后的永久 bonus。

## 14.3 Information and transport technology

**[External Academic Research] [Established / Mainstream Academic Position]** Telegraph 既降低传输时延，也改变 news coverage、market coordination 与 political participation；影响依赖接入、ownership、内容选择与识字率（[telegraph and political participation](https://www.cambridge.org/core/journals/journal-of-economic-history/article/electric-telegraph-news-coverage-and-political-participation/ED94AFBDA3C5501B7E2B3AF7618AF0E1)）。Historical transport GIS 可提供局部 network benchmark，但如 Atack 的美国数据并非 global source（[Atack data](https://my.vanderbilt.edu/jeremyatack/data-downloads/)）。

## 14.4 Failure modes and open questions

**[ELBA Architecture Implication]** 反对线性 tech tree、自动 diffusion、技术等级同质化、发明即生产率提升、线路有无代替 capacity/reliability、以及用现代 diffusion curve 无证据回填早期世界。

**[Open Question]** 低分辨率 actor 如何保存 technology exposure、installed capacity 与 absorptive capacity 的最低信息，以便其历史重要性上升时可一致晋升？

---

# 15. Environment / Disease / Resources

## 15.1 Coupled human–natural dynamics

**[External Academic Research] [Established / Mainstream Academic Position]** 环境不是 exogenous weather shock 列表。climate variability、land use、water、soil、resource extraction、crop ecology、animal disease、human disease、transport 与 institutions 形成反馈。HYDE 的 historical land-use reconstruction、NOAA 20CR 的 ensemble reanalysis 与 Berkeley Earth 的 temperature reconstruction都包含方法与覆盖不确定性，而非完美 historical truth（[HYDE](https://landuse.sites.uu.nl/hyde-project/); [NOAA 20CRv3](https://psl.noaa.gov/data/20thC_Rean/); [Berkeley Earth](https://essd.copernicus.org/articles/12/3469/2020/)）。

**[External Academic Research] [External Modeling / Dataset Practice]** 20CRv3 覆盖 1836–2015 并提供 ensemble，可借其 uncertainty practice；早期观测稀疏度必须保留。SPEI 全球 drought series 从 1901 年开始，不适用于 1891 direct initialization（[SPEI](https://spei.csic.es/)）。

## 15.2 Disease dynamics

**[External Academic Research] [Established / Mainstream Academic Position]** Compartmental epidemic models 从 Kermack–McKendrick 传统开始提供 transmission mechanisms，但社会接触、mobility、reporting、immunity、public health 与 pathogen uncertainty 决定历史适用性（[original paper](https://royalsocietypublishing.org/rspa/article/115/772/700/2165/A-contribution-to-the-mathematical-theory-of)）。19 世纪 mortality records 可帮助识别 epidemic signatures，但 records 的 cause attribution 与 completeness 有限制（[historical mortality study](https://pmc.ncbi.nlm.nih.gov/articles/PMC11815498/)）。

## 15.3 Architecture requirements

**[ELBA Proposed Direction]** 分开 hazard、exposure、susceptibility/vulnerability、transmission network、institutional response、actor perception 与 observed mortality。Resource stock、access、property/control、extraction capacity、market price 与 ecological regeneration也须分离。

疾病与灾害应通过人口、军队、劳工、财政、migration、legitimacy、information 与 conflict 回馈；不同 actor 对 outbreak 的认知可迟到、错误或被压制。

## 15.4 Failure modes and open questions

**[ELBA Architecture Implication]** 避免每月独立 weather dice、灾害 event card、所有国家同一 exposure、disease 只减人口、环境无记忆、资源无限、historical reanalysis ensemble mean 被当作 exact truth。

**[Open Question]** 在 1891 evidence ceiling 下，global environment/disease coverage 应采用哪些可被 qualification 的 boundary processes，而不是伪精确的全球格点重建？

---

# 16. Information / Media / Public Sphere

## 16.1 Information exists in the world before it becomes evidence

**[ELBA Architecture Implication]** 至少区分：

1. event/world condition；
2. signal or trace 产生；
3. medium/source creation；
4. transmission、delay、distortion、censorship 与 loss；
5. actor reception、attention、credibility judgment 与 memory；
6. archive survival/access；
7. EHS acquisition、criticism、claim 与 narrative。

因此，报纸、telegram、rumor、diplomatic dispatch、statistical report、speech 与 private letter 都可以是 world entities/events，也可以后来成为 sources；它们不等于所描述事件本身。

## 16.2 Media systems and collective action

**[External Academic Research] [Established / Mainstream Academic Position]** 信息扩散依赖 network timing 与 threshold/coordination，而非 uniform broadcast。Granovetter threshold model 展示个人参与阈值如何产生集体结果；它是抽象机制，不是普适 protest law（[Granovetter PDF](https://fbaum.unc.edu/teaching/articles/Granovetter_AJS_1978.pdf)）。Framing research则强调 movement 与 media 如何选择、命名和解释 grievance（[Snow et al. framing processes](https://www.jstor.org/stable/223459)）。

**[External Academic Research] [Contested Academic Position]** “public sphere”边界、参与者、排除结构与媒体效果在不同历史社会中差异很大。ELBA 不应假定存在统一 national public opinion scalar。

## 16.3 Architecture requirements

**[ELBA Proposed Direction]** 媒体/信息 actors 需要 ownership、audience/reach、language、cost、speed、reliability、censorship、editorial/organizational interests 与 network position。Actor perception 更新应基于可到达 sources 与信任，而非 world omniscience；沉默与未报道也可能是有因果性的结果，但不得被自动解释为事件不存在。

## 16.4 Failure modes and open questions

**[ELBA Architecture Implication]** 主要失败：global instant knowledge；消息只携带 truth 无 framing；telegraph 自动等于全国覆盖；“public opinion”单值；媒体无组织利益；EHS 以后写出的解释反向成为当时 actor 可知信息。

**[Open Question]** 模拟生成的 source text 应达到何种 resolution？若只生成 semantic record 而非全文，EHS 能允许哪些 historiographical claims？

---

# 17. Religion / Ideology / Culture

## 17.1 Religion and ideology are not residual variables

**[External Academic Research] [Contested Academic Position]** Classical secularization theory、religious-economies approach 与 historical alternatives 对 modernization 和 religious vitality 关系没有统一答案；Gorski 的历史化审查认为简单版本的两方都不足（[Historicizing the Secularization Debate](https://www.cambridge.org/core/books/handbook-of-the-sociology-of-religion/historicizing-the-secularization-debate/8B1C2AB66EFD20B8BF6BB10A9EA622C7)）。

**[External Academic Research] [Established / Mainstream Academic Position]** Religion 可同时是 belief/practice、organization、authority、community、identity、memory、law、education 与 transnational network。Ideology 可被视为互相关联、用于理解/正当化/挑战政治经济秩序的共享观念系统，而非左右轴上一点（[complex-systems approach to ideology](https://jspp.psychopen.eu/index.php/jspp/article/view/4763/4763.html)）。

## 17.2 Architecture requirements

**[ELBA Proposed Direction]** 区分 doctrine、practice、organization、clergy/office、membership、identity、ritual、material resources、education、charity、media、legal status 与 political alliance。Culture 应通过 repertoire、norm、symbol、taste、knowledge、practice 与 transmission 展开；不能作为解释所有残差的 national trait scalar。

**[External Academic Research] [Established / Mainstream Academic Position]** Cultural transmission 与 social learning 可造成 cumulative change、persistence 与 local adaptation，但文化演化研究自身包含生物类比限度和机制争论（[Boyd et al., cultural niche](https://www.pnas.org/doi/10.1073/pnas.1100290108)）。

## 17.3 Failure modes and open questions

**[ELBA Architecture Implication]** 避免：`religiosity`、`ideology`、`culture` 三个固定 national scores；religion 随 modernization 自动下降；意识形态自动给 action menu；把 contemporary left/right 或 denomination roster 投回 1891；把 cultural difference 当作不可变 national essence。

**[Open Question]** 哪些 symbolic/meaning-bearing phenomena 必须作为 actor interpretation state，而哪些可在 structural layer 以 institutions/practices 表达？

---

# 18. Transnational Actors and Networks

## 18.1 Why country-to-country edges are insufficient

**[External Academic Research] [Established / Mainstream Academic Position]** Banks、firms、shipping lines、missionaries、diasporas、scientific associations、labor movements、revolutionary networks、religious orders、news agencies 与 international organizations 可跨越国家边界并拥有自身资源、组织与策略。COW IGO data 从 1815 年开始提供 intergovernmental organization membership practice，但只覆盖特定组织形式（[COW IGO](https://correlatesofwar.org/data-sets/igos/)）。

**[External Academic Research] [External Modeling / Dataset Practice]** 1901–1913 bank correspondent research汇集约 14 万条 correspondent entries，显示金融网络不能只由国家间 edge 表示（[Oxford GloCoBank project report](https://glocobank.web.ox.ac.uk/article/undefined-0)）。19 世纪 shipping logs 与 port-route data 可帮助重建移动网络，但来源覆盖由保存、航线和机构决定（[Library of Congress CLIWOC map](https://blogs.loc.gov/maps/2023/04/new-interactive-map-visualizes-ship-logbooks-from-the-18th-and-19th-centuries/); [historic ports/routes study](https://pmc.ncbi.nlm.nih.gov/articles/PMC6700343/)）。

## 18.2 Architecture requirements

**[ELBA Proposed Direction]** Transnational entity/network 应允许：多重 jurisdiction；distributed offices；membership overlapping；resource flows；brokerage；host-state constraints；origin-state ties；秘密/公开组织；network fragmentation；以及 recognition 不同于 sovereignty。Network edge 需有 type、direction、capacity、cost、reliability、activation interval、information asymmetry 与 provenance。

**[External Academic Research] [Established / Mainstream Academic Position]** Multilayer-network theory提醒：trade、finance、kinship、alliance、communication 等 layers相互依赖，压成单一 edge 会丢失传播与 failure pathways（[Kivelä et al., *Multilayer Networks*](https://academic.oup.com/comnet/article/2/3/203/2841130)）。

## 18.3 Failure modes and open questions

**[ELBA Architecture Implication]** 主要失败：所有外部关系都归国家政府；公司/银行只是 GDP modifier；diaspora 只算 migration stock；network edge 永久开启；组织总部所在地等于 nationality/authority；跨国 actor 在 state roster 外即不存在。

**[Open Question]** 对低分辨率 transnational networks，最低可恢复 state 是 edge aggregates、named organizations、flow distributions，还是三者组合？

---

# 19. Multi-scale Causality and Multiple Temporalities

## 19.1 Scales are analytical and causal

**[External Academic Research] [Established / Mainstream Academic Position]** Historical explanation常在 persons/households、organizations/communities、polities/markets/networks 与 global systems之间移动。ABM 特别适合研究 heterogeneous local interactions 如何产生 macro patterns；system dynamics 擅长 stocks、flows、feedback 与 delays；network models 表达 relational pathways。任何一种都不是所有尺度的唯一正确形式（[Epstein, generative social science](https://www.jstor.org/stable/j.ctt7rxj1); [Sterman, *Business Dynamics*](https://mitmgmtfaculty.mit.edu/jsterman/business-dynamics/)）。

**[ELBA Architecture Implication]** `micro → macro` emergence 与 `macro → micro` constraint 同时存在。比如 individual enlistment 产生 army mobilization，army mobilization 又改变 household labor、food prices与identity；market prices约束 firms/households，而其集体决策又改变 prices。

## 19.2 Multiple temporalities

**[External Academic Research] [Contested Academic Position]** Braudel 的 event/conjuncture/longue durée 是有影响的历史时间框架，但不是可直接转译为三个固定 engine frequencies 的自然定律（[Braudel, 1958](https://www.persee.fr/doc/ahess_0395-2649_1958_num_13_4_2781)）。Abbott 的 processual sociology强调 sequence 和 turning points 对社会解释的重要性（[Abbott, *Time Matters*](https://books.google.com/books/about/Time_Matters.html?id=dtyvJcvordAC)）。

**[ELBA Proposed Direction]** 至少承认：

- 秒/日级 communication、battle、market shock；
- 周/月级 mobilization、price adjustment、cabinet crisis；
- 季/年级 harvest、budget、migration、institutional reform；
- 十年级 demographic transition、language shift、state-building、technology diffusion；
- 世代级 collective memory、identity、human capital 与 ecological change。

固定 tick 可作为 execution envelope，但不能把所有 mechanism 变成同一速度；每个过程需要 own duration、latency、renewal/decay 与 observation cadence。

## 19.3 Cross-scale causal contract

**[ELBA Proposed Direction]** 每个跨层影响至少声明：source level、target level、aggregation/disaggregation meaning、effective time、delay、uncertainty、conservation/consistency rule 与 reversibility。Aggregate variable 的变化不得无来源地改写 individual/entity histories；micro expansion 也不得自动假定 aggregate 内部均匀。

## 19.4 Failure modes and open questions

**[ELBA Architecture Implication]** 主要失败：只 upward causation；macro scalar直接 buff person behavior；所有机制 monthly update；事件与结构竞争同一写入；fast subsystem 多次更新却 slow subsystem看见未来信息；aggregation 破坏 stock conservation。

**[Open Question]** 哪些 cross-scale interfaces 是所有 world configurations 的 minimum contract，哪些依研究 mode/profile 启用？

---

# 20. Events / Processes / Structures / Emergence

## 20.1 Four distinct objects

**[ELBA Proposed Direction]** 使用以下高层区别：

| Object | Minimum meaning | Example | Common error |
|---|---|---|---|
| **Event** | 有时间位置、参与者、前置条件与状态/关系 effect 的 occurrence | appointment、battle、default、treaty signature | 把所有慢变过程切成 event card |
| **Process** | 有开始/持续/阶段/可能终止的变换 | mobilization、epidemic、industrialization、assimilation | 每 tick 重复同一 instantaneous shock |
| **Structure** | 跨较长时间限制/赋能互动的关系、stock、institution或environment | class relation、rail network、fiscal system | 永恒常量；或每月随意波动 |
| **Mechanism** | 连接 cause 与 outcome 的实体/活动链，产生可检查中间表现 | credit withdrawal → bank stress → trade contraction | 相关系数或故事文本冒充 mechanism |

**[External Academic Research] [Established / Mainstream Academic Position]** Process tracing 用 case 内证据研究 causal mechanism 如何展开，而非只排列 cause/outcome（[Bennett & Checkel](https://books.google.com/books/about/Process_Tracing.html?id=gpMZBQAAQBAJ)）。它可启发 EHS 检查 simulated traces，但不自动验证 executable mechanism。

## 20.2 Causal timing and execution-order semantics

**[Existing Review Finding]** 当前 HWS 有 `FederationPlan` dependency ordering，但未发现 production 使用；实际按 manifest order 执行，且 read contracts 缺少等价 runtime enforcement。因而文件顺序可能成为未经决定的 causal theory。

**[External Academic Research] [External Modeling / Dataset Practice]** IEEE HLA 为 distributed simulation 提供 federation、object model、ownership 与 logical-time coordination 的成熟概念；它证明 time/ownership/interface 必须显式，但本报告不建议直接采用该标准（[IEEE 1516-2025 overview](https://standards.ieee.org/ieee/1516/6687/)）。Hybrid simulation 文献同样要求 modules、interfaces 与 updating rules明示（[hybrid SD–ABM framework](https://pureportal.strath.ac.uk/en/publications/a-framework-for-conceptualising-hybrid-system-dynamics-and-agent-/)）。

**[ELBA Proposed Direction]** Architecture 必须决定：

- read-at-start、staged write、commit、rollback 与 conflict resolution；
- simultaneous event 是 partial order 还是 deterministic total order；
- causally dependent events 能否同一 time instant；
- process start/end、duration、interrupt/cancel、delayed effect；
- federate/submodel ownership、read/write/effect domains；
- conservation、invariants 与 exception semantics；
- actor perception 使用 pre-event、post-event 还是 delayed observation state。

## 20.3 Emergence without arbitrary invention

**[ELBA Proposed Direction]** Emergent entity/structure 的 admissible formation 至少需要：

1. antecedent actors/resources/relationships；
2. triggering conditions/opportunity；
3. formation mechanism与组织阈值；
4. identity/lineage assignment；
5. authority/membership/representation source；
6. material state and commitments；
7. trace/evidence of formation；
8. uncertainty and alternative outcome accounting。

AI 可提出 candidate label 或 narrative description，但不能单独满足这些世界条件。

## 20.4 Failure modes and open questions

**[ELBA Architecture Implication]** 主要失败：event log只有最终 delta；同 tick 同时读写造成 hidden feedback；“emergent”成为无法解释的随机新增；process 无持续状态；structure 只是缓慢变量；EHS 看到完整内部因果但世界 actors没有任何痕迹。

**[Open Question]** Causal execution semantics 是否应成为独立 architecture DEC？本报告判断其影响横跨所有 federates、Actual integrity 和 causal qualification，层级高于 implementation detail。

---

# 21. Global Causal Coverage and Dynamic Multi-resolution

## 21.1 Orthogonal axes

**[Project Author Direction]** Global causal coverage 与 dynamic multi-resolution 同时成立；Europe 不是永久本体核心。

**[ELBA Architecture Implication]** 必须把三个问题分开：

1. **Coverage:** 哪些 entities/systems/networks/flows 在 causal universe 中；
2. **Resolution:** 每一对象按 temporal、spatial、actor、institutional、material、information、causal、observation 八轴展开到何种粒度；
3. **Coupling:** 不同 resolution objects 如何交换 causally meaningful state/effects。

## 21.2 Modeling traditions and trade-offs

| Tradition / operating pattern | 解决什么 | 不能自动解决 | ELBA 适配判断 |
|---|---|---|---|
| Uniform global high resolution | 统一 schema、简化接口、避免 promotion | 数据/算力爆炸、伪精确、所有区域同质化 | 不符合 Author Direction；仅作局部 benchmark |
| Fixed core + external interfaces | 控制成本、明确 focal system | core ontology固化、外部不能内生成为中心、接口可能吸收关键反馈 | 可作为运行模式，不可把 Europe 永久化 |
| Dynamic adaptive resolution | 按 materiality升降、控制成本 | promotion history、loss、hysteresis、threshold gaming | 首选研究方向；尚未 qualification |
| Hierarchical/multi-level agents | micro/meso/macro嵌套 | authority与aggregation冲突、double counting | 适合 entity ecology，但需显式跨层语义 |
| Federated heterogeneous models | domain expertise、不同模型形式组合 | time/semantics/ownership不一致、组合后不闭合 | 可借 interface discipline；不是自动答案 |
| Hybrid ABM + SD + networks + equations | 匹配不同机制与尺度 | calibration、identifiability、validation复杂 | 方法论上合理，需 claim-specific qualification |

**[External Academic Research] [Established / Mainstream Academic Position]** Multiple-resolution modeling literature把 aggregation/disaggregation、multiple-resolution entities 和 consistency 视为核心难题，而不是简单 performance switch（[MRM review](https://www.mdpi.com/2078-2489/16/8/635)）。Spatial ABM 也特别警告 scale、boundary 与 spatial representation 会影响结果（[JASSS spatial ABM review](https://www.jasss.org/23/1/3.html)）。

## 21.3 Minimum causally sufficient resolution + evidence ceiling

**[ELBA Proposed Direction]** 每一研究 mode/claim 采用两道约束：

- **floor — minimum causally sufficient resolution:** 再粗就会遗漏 material actors, heterogeneity, feedback, thresholds 或 timing；
- **ceiling — evidence ceiling:** 再细就会把 UNKNOWN、现代 proxy 或建模假设伪装为历史事实。

两者若冲突，正确结果不是填入 plausible 数值，而是缩小 claim、改变 research question、采用 uncertainty/interface model 或声明 qualification 不可达。

## 21.4 Promotion/demotion preservation contract

**[ELBA Proposed Direction]** 高层上，resolution change 至少携带：

- persistent identity、aliases、lineage 与 branch；
- valid-time state 与 uncertainty；
- membership、territory、authority、ownership 与 relations；
- debts、treaties、contracts、wars、projects 与 other open commitments；
- demographic/material distributions or bounded latent heterogeneity；
- event/process history 与 irreversible losses；
- actor memory/perception sufficient state；
- source/observation history；
- causal interface calibration与conservation residual；
- reason、effective time、assessor/profile 与 reversibility class。

这是一组 architecture responsibilities，不是数据 schema。

## 21.5 Materiality and focus

**[ELBA Architecture Implication]** Materiality 不能只由对当前 Europe focal metrics 的影响决定，否则 Europe 永久成为自证核心。候选依据应组合：current causal contribution、potential near-horizon contribution、network centrality/brokerage、uncertainty、commitments、stress-test exposure、research questions 与 justice/visibility constraints。必须防止低证据地区因“看不见”而永远被判低材料性。

## 21.6 Failure modes and open questions

**[ELBA Architecture Implication]** 主要失败：global roster counting；rest-of-world 无 agency；interface只给 exogenous shock 无 feedback；promotion 生成不存在的过去；demotion 删除 commitments；resolution label 不绑定 evidence/claims；所有维度同升同降；focal metrics 内生锁定 Europe。

**[Open Question]** materiality thresholds、promotion authority、automatic vs governed transitions、loss budget 与 requalification triggers 由谁决定？哪些变化属 world execution，哪些属模型配置/branch change？

---

# 22. Uncertainty / Stochasticity / Path Dependence

## 22.1 Uncertainty taxonomy

**[External Academic Research] [Established / Mainstream Academic Position]** Aleatory uncertainty 通常指模型者不期待通过更多知识消除的 variability；epistemic uncertainty 源于知识/模型不足且原则上可能缩小。分类本身与模型者知识状态有关（[Der Kiureghian & Ditlevsen discussion](https://orbit.dtu.dk/en/publications/aleatory-or-epistemic-does-it-matter/)）。

**[ELBA Proposed Direction]** ELBA 至少分别记录：

| Type | Meaning in ELBA | Correct treatment direction |
|---|---|---|
| Epistemic | 历史输入、机制、边界或类别未知 | UNKNOWN/range/model plurality；研究可缩小 |
| Aleatory | 模型中明确的 irreducible variability assumption | 分布、replications、convergence；不冒充真实频率 |
| Historical contingency | 多个因果可行结果在特定 sequence/choice 下分叉 | branch/ensemble identity；不 reroll selection |
| Model-form | competing mechanisms/functional forms | model ensemble、sensitivity、claim limit |
| Parameter | 已选模型参数不确定 | uncertainty propagation/global sensitivity |
| Measurement/reconstruction | source/estimate误差与 missingness | provenance、interval/ensemble、no false precision |
| Semantic/category | 概念边界/编码含义不确定或变化 | versioned definitions、alternative mappings |
| Boundary/resolution | omitted external influence或aggregation loss | interface residual、coverage test、promotion |
| Actor-subjective | world actor 所知/相信的不确定 | perception state；不能与研究者 epistemic 合并 |

## 22.2 Determinism, randomness, and reproducibility

**[Existing Project Evidence]** HWS deterministic RNG addressing、hash chain、checkpoint 与 replay 是重要技术基础。

**[ELBA Architecture Implication]** Deterministic replay 证明“同一 identified run 可复现”，不证明 random mechanism 历史合理。随机流身份须与 Actual、counterfactual、benchmark、ensemble、sensitivity lane 绑定；paired sensitivity 需要真正共同随机数，而不是仅相同 master seed 但不同 address identity。

**[ELBA Proposed Direction]** 禁止按叙事喜好 reroll official Actual。失败的技术运行可在明确 fail-closed/invalid-run 规则下重做，但不能把有效、仅“不好看”的 realization 替换掉。

## 22.3 Path dependence and memory

**[External Academic Research] [Contested Academic Position]** Path dependence/increasing returns literature强调早期 sequence、self-reinforcement、switching costs 与 institutional lock-in，但“历史重要”不能成为任何结果的事后万能解释（[Pierson paper](https://www.critical-juncture.net/uploads/2/1/9/9/21997192/pierson_increasing_returns.pdf); [Arthur](https://sites.santafe.edu/~wbarthur/increasingreturns.htm)）。

**[ELBA Proposed Direction]** 把 path dependence 具体化为：irreversible investment、learning curve、network externality、legal precedent、organizational routine、coalition commitment、memory/narrative 与 sunk relationship；每项有 persistence/decay、carriers 和可能的 disruption mechanism。

## 22.4 Sensitivity and deep uncertainty

**[External Academic Research] [Established / Mainstream Academic Position]** Uncertainty analysis量化 output uncertainty；sensitivity analysis把 uncertainty 归因到 inputs/assumptions（[European Commission JRC](https://joint-research-centre.ec.europa.eu/sensitivity-analysis-samo/methods_en)）。在 deep uncertainty 下，RAND 的 RDM 主张探索多种 plausible futures 与 robust strategies，而非假装有单一最佳概率 forecast（[RAND DMDU](https://www.rand.org/global-and-emerging-risks/centers/pardee/dmdu-decision-making-under-deep-uncertainty.html)）。

**[Open Question]** ELBA 的 conditional future exploration 应输出 calibrated probabilities、scenario frequencies、possibility envelopes，还是仅条件轨迹？不同 claim 的 threshold 需由 DEC-V3-006/005 共同关闭。

---

# 23. Observation / Source Ecology / Evidence

## 23.1 Seven non-interchangeable layers

**[ELBA Proposed Direction]** 建议明确：

| Layer | Definition | Authority/claim limit |
|---|---|---|
| Simulation world state | 某 identified realization 中实际生效的 states/events/processes | Actual lane truth；不是 empirical history或Canon |
| Actor knowledge | world actors在当时可接触、相信、误解或遗忘的内容 | 决策输入；不等于 world truth |
| Trace/source object | 世界中产生的 document、testimony、statistic、artifact、rumor、absence等 | 需 provenance 与 survival/access history |
| Observation | observer从可用 traces 形成的 measurement/description | 可错、可缺、受方法与分辨率限制 |
| Evidence | 在特定 research question 下经 source criticism 被允许支持/反对 claim 的观察 | question- and claim-specific |
| EHS analysis | claims、hypotheses、mechanism/counterfactual analysis 与 review artifacts | 无权改写 Actual/Canon |
| Historiographical product | 对特定 audience/purpose 的有论证叙事/综合 | 需 claim/evidence lineage；不是 world state |

## 23.2 Source Ecology placement

**[Existing Project Evidence]** 当前 Source Ecology 在 EHS downstream 继承 world ontology；现有设计禁止 synthetic-evidence loop。

**[ELBA Proposed Direction]** 维持这一权威边界，同时允许 world-generation layer 内生模拟 source production/survival/access：政府报告可能被创建、修订、销毁或封存；报纸可能误报；口述记忆可能重构；统计局的 category 可能改变被治理 population。Source Ecology 应规定来源生态与 admissibility，而不是替缺失 causal world 编造数据。

## 23.3 Provenance and epistemic clocks

**[External Academic Research] [External Modeling / Dataset Practice]** W3C PROV 以 Entity–Activity–Agent、usage、generation、derivation 与 responsibility 表达 provenance（[PROV-DM](https://www.w3.org/TR/prov-dm/); [PROV-O](https://www.w3.org/TR/prov-o/)）。CIDOC CRM 提供 event-centric cultural-heritage integration，允许 temporal entities 和 uncertain identity；TEI 对 certainty、precision 与 responsibility 有明确 encoding practice（[CIDOC CRM](https://cidoc-crm.org/); [TEI certainty/responsibility](https://www.tei-c.org/release/doc/tei-p5-doc/zh-TW/html/CE.html)）。这些是概念资源，不是要求 ELBA 直接采用其技术格式。

**[ELBA Proposed Direction]** 每个可被研究的 claim/source chain 至少区分：

- occurrence/valid time；
- actor observation/knowledge time；
- record creation/revision time；
- archive custody/access time；
- EHS acquisition/ingestion time；
- interpretation/review/publication time；
- system transaction/supersession time。

这防止后来发现的档案被当作当时 actor 已知，也防止 correction 逆写旧 Actual。

## 23.4 Power, silence, and observation bias

**[External Academic Research] [Established / Mainstream Academic Position]** Trouillot 强调权力在 fact creation、archive assembly、narrative retrieval 与 retrospective significance 等阶段制造历史沉默（[Trouillot, *Silencing the Past*](https://archive.org/details/silencingpastpow0000trou)）。普查与地图也不是被动镜子；它们建立 administrative categories 和 legibility。

**[ELBA Architecture Implication]** Source absence 不得简单转为 event absence；elite literate institutions 的高 document density 不得自动提高其 historical importance；低档案可见地区也不能因 Source Ecology “低分辨率”而从 causal universe 消失。

## 23.5 No retroactive rewrite

**[ELBA Proposed Direction]** 新证据/interpretation 可以 supersede observation、claim、EHS analysis 或 Canon status；不得改变 identified Actual realization 的已发生 event bytes。若发现 foundation input error，需要 correction/branch identity 与 authority，而非静默重写过去。

**[Open Question]** 模拟内生成的 sources 是否属于 Actual state、独立 Evidence lane，或两者有双重身份？它们的 canonical admission 与 EHS admissibility 是否分别治理？

---

# 24. EHS + AI Agent Historiography

## 24.1 Target operating concept

**[Project Author Direction]** EHS 目标是完整 Historical Cognition/Historiography System，AI高度自动但受约束；无 Canon、Actual replacement、reroll 或 progression veto authority。

**[ELBA Proposed Direction]** 研究支持的高层 cognitive chain 是：source discovery/intake → identity/provenance → source criticism → extraction/observation → claim construction → question formation → rival hypotheses → causal/mechanism analysis → temporal/network comparison → counterfactual/ensemble comparison → red-team → synthesis → writing。各步可以多轮、分支和退回；writing 不应直接读取 unreviewed world internals而绕开 evidence chain。

## 24.2 AI authority matrix

| AI activity | Candidate permission | Required constraint | Prohibited elevation |
|---|---|---|---|
| Retrieval/source discovery | search, rank, request access | source identity、query/model/version provenance、coverage limits | 未检索即“不存在” |
| Extraction/annotation | propose entities/events/relations | span/page binding、confidence、human/independent checks for material claims | annotation自动变 Canon/evidence |
| Question/hypothesis generation | propose alternatives | distinguish question from claim；record assumptions | 自选唯一 research objective |
| Causal analysis | compare traces/mechanisms | model/run/claim identity；uncertainty；negative evidence | correlation/generation冒充证明 |
| Counterfactual comparison | compare identified nonactual lanes | no contamination of Actual；comparability contract | reroll Actual |
| Red-Team | challenge submission | independent identity/evidence/log；cannot edit target | same agent self-asserts independence |
| Synthesis/drafting | compose claim-bound text | citation resolution、claim status、uncertainty、audience | writing creates evidence/Canon |

## 24.3 Reviewer independence

**[Existing Review Finding]** 当前 EHS schema/validator 可接受 self-declared Red-Team/Writer Firewall fields，未绑定独立 reviewer artifact、identity、hash 或 claim graph。

**[External Academic Research] [Established / Mainstream Academic Position]** Conformity assessment强调 competence、impartiality 与 consistent operation（[ISO/IEC 17020 overview](https://www.iso.org/standard/52994.html)）；IIA Three Lines 将 independent assurance 与管理/monitoring角色分开（[IIA Three Lines](https://www.theiia.org/en/resources/statements-of-position/)）。这些治理传统不等同于历史学 peer review，但共同说明 independence 是组织/权限/证据属性，不是语气属性。

**[ELBA Proposed Direction]** 独立 review 至少要求：与被审对象不同的 immutable identity；无法改写 submission；独立读取被允许 evidence；披露 shared model/provider/data；记录 reviewer instructions/tooling；绑定 review findings 到 claim/source/version；由另一 authority 处理 acceptance。更换 prompt、role name、temperature 或对同一上下文“反思”均不足。

## 24.4 AI-specific risks

**[External Academic Research] [Established / Mainstream Academic Position]** LLM 会生成无法追溯的 bibliographic citations，且 topic familiarity/prompting 并不能消除该风险（[citation-hallucination study](https://pmc.ncbi.nlm.nih.gov/articles/PMC12658395/)）。历史实践方面，generative AI 可辅助 semantic search、multimodal analysis 和 corpus work，但仍需 source criticism 与方法透明（[Cambridge, *Using Generative AI in Historical Practice*](https://www.cambridge.org/core/elements/using-generative-ai-in-historical-practice/7C1392A6E9DBD379FAA42E2D16A6D45B)）。

**[ELBA Architecture Implication]** 必须治理 confabulation、citation substitution、automation bias、homogenized hypotheses、prompt/model drift、opaque training knowledge、cross-lane leakage、tool side effects、self-evaluation correlation 与 archival bias amplification。

## 24.5 Open questions

**[Open Question]** 哪些 EHS activities 可全自动，哪些需要 materiality-based independent review，哪些永远保留 human/Author authority？

**[Open Question]** AI model/version变更何时触发 EHS requalification；相同 provider 的 analyst 与 reviewer 是否足够独立？

---

# 25. Validation / Qualification / Scientific Credibility

## 25.1 Qualification is purpose-bound and non-transitive

**[External Academic Research] [Established / Mainstream Academic Position]** 模型 validation 的标准定义是：对 intended purpose，模型是否充分代表研究系统；不存在脱离用途的 universal validation（[JASSS validation methods](https://www.jasss.org/27/1/11.html)）。NASA credibility frameworks把 input pedigree、verification、validation、uncertainty、robustness等分开评估（[NASA simulation credibility](https://ntrs.nasa.gov/api/citations/20160013550/downloads/20160013550.pdf)）。

**[ELBA Proposed Direction]** 每个 qualification record 必须具备：subject identity；scope；intended purpose；criteria；evidence；assessor identity/independence；decision authority；validity start/end/event；assumptions；permitted/forbidden claims；requalification triggers；revocation/supersession；dependencies。Qualification 不传递、不等于 Canon、不等于 empirical truth。

## 25.2 Five required profiles

| Qualification profile | Subject | Core questions | Permitted claim example | Explicitly does not establish |
|---|---|---|---|---|
| **Simulation Qualification** | exact engine/capability/config/environment/run profile | implementation、determinism、replay、contracts、invariants、numerics是否合格 | “此 identified profile 在范围内可重复执行” | historical plausibility、global closure、Canon |
| **Historical World Qualification** | world definition + initial/inherited state + lifecycle/coverage/resolution envelope | 是否具备研究用途所需世界条件与 inheritance | “对指定时空/claim class 是 causally sufficient world representation” | 每个 event 是真实历史；forecast skill |
| **Causal Model Qualification** | specific mechanism/domain/coupling and claim | mechanism、timing、identifiability、sensitivity、alternatives是否充分 | “在指定条件下可支持机制/conditional claim” | 其他 domains/periods；唯一因果解释 |
| **EHS Qualification** | exact cognition workflow/agents/tools/policies | provenance、claim integrity、source criticism、independence、permissions | “可对指定 evidence classes 形成受约束 analysis” | Canon authority；world truth；product correctness |
| **Historiographical Product Qualification** | exact product/edition/claim graph/audience | citations、claim support、uncertainty、counterargument、review | “产品对指定 audience/purpose 符合 admissibility” | Simulation/World/EHS 本身全部合格；Canon |

## 25.3 Credibility evidence portfolio

**[External Academic Research] [Established / Mainstream Academic Position]** ODD protocol改善 ABM 的可说明性与可复制性，但 documentation 不是 validation（[ODD protocol](https://www.jasss.org/23/2/7.html)）。Pattern-oriented modeling用多个真实系统 patterns 约束设计、parameterization 与 evaluation，减少只匹配一个 outcome 的风险（[Grimm et al.](https://pure.knaw.nl/portal/en/publications/pattern-oriented-modeling-of-agent-based-complex-systems-lessons-)）。

**[ELBA Proposed Direction]** 资格证据组合可包括：

1. code/solution/input verification 与 deterministic replay；
2. unit/domain/cross-layer invariants 与 conservation tests；
3. conceptual-model review、historian/domain-expert challenge；
4. multi-pattern calibration/validation，避免单一 target overfit；
5. historical backcasting/hindcasting，在 no-future-leakage 条件下测试；
6. out-of-sample period/region/mechanism checks；
7. parameter/global sensitivity、model-form ensembles、uncertainty propagation；
8. extreme-condition、boundary、resolution promotion/demotion、long-horizon stress；
9. negative controls、counterexamples、rival mechanism discrimination；
10. independent replication/review 与 claim audit。

## 25.4 Explanation, prediction, and counterfactual credibility

**[External Academic Research] [Established / Mainstream Academic Position]** Explanation 与 prediction 是不同目标；高 in-sample explanatory fit 不保证 out-of-sample prediction，反之亦然（[Shmueli, *To Explain or to Predict?*](https://doi.org/10.1214/10-STS330)）。Process tracing可支持 mechanism claims；forecast需要 prospective/held-out evaluation；counterfactual则需要 intervention、comparability与structural invariance assumptions。

**[ELBA Architecture Implication]** Author Direction 把 continuation/future exploration置于首位，这提高而非降低 forecast qualification责任。Actual continuation 的一条 realized trajectory 不能校准概率；ensemble frequency 也只有在 model class 与 uncertainty interpretation 合格时才允许概率语言。

## 25.5 No self-validation

**[Existing Review Finding]** 现有 risk R-06/R-07/R-12 分别涉及 EHS self-approval、qualification status脱离 executing bytes、validation category error。

**[ELBA Proposed Direction]** builder可提供 evidence但不能单独授予 scope-critical qualification；same AI/agent可以做预检但不能成为唯一独立 assessor。Assessor 必须验证 live subject identity 和依赖，而非读取 cached `QUALIFIED` 字符串。

## 25.6 Open questions

**[Open Question]** 每个 profile 的 claim taxonomy、acceptance thresholds、assessor independence、validity/revocation 与 failure effect 仍需 DEC-V3-005；其中大多数 qualification failure 应限制 claim/admission，而非阻断 Simulation Progression。

---

# 26. Long-term 10–100+ Year World Evolution

## 26.1 Horizon-specific risk profile

**[ELBA Architecture Implication]** 长期风险不是短期风险的简单倍数：

| Horizon | Dominant risks | Required architecture property |
|---:|---|---|
| 0–10 years | execution-order bias、parameter sensitivity、short-memory artifacts、boundary omissions | replay、explicit causal schedule、sensitivity、coverage audit |
| 10–30 years | demographic compounding、institutional drift、network/technology diffusion、unresolved succession | process persistence、lifecycle、stocks/flows、open commitments |
| 30–50 years | actor turnover、movement/institution birth/death、language/identity change、major war/regime shifts | person/office separation、entity ecology、category evolution |
| 50–100 years | state/empire dissolution、decolonization、global market restructuring、multiple generations | lineage/succession、dynamic resolution、global recentering |
| 100+ years | ontology mismatch、archive/model obsolescence、unknown novel forms、small-bias domination | versioned semantics、supersession、preservation、claim requalification |

## 26.2 Accumulation and drift

**[External Academic Research] [Established / Mainstream Academic Position]** Long-lived information systems face schema/ontology evolution; changes must be identified and relationships among versions made explicit, because data should survive changing conceptual structures（[ontology versioning study](https://research.vu.nl/ws/portalfiles/portal/29675469/KAIS03.pdf)）。OAIS 提供 long-term digital preservation 的 reference model，提醒保存的不只是 bits，还包括未来可解释所需 representation information（[OAIS overview](https://www.oclc.org/research/publications/2000/lavoie-oais.html)）。

**[ELBA Proposed Direction]** 长期世界需保留：

- immutable Actual event/state lineage；
- model/capability/config/environment identity；
- ontology/category version与mapping；
- valid-time、record/transaction-time、decision-time；
- entity aliases、splits/merges/successors；
- source/claim/product referential integrity；
- qualification scope与requalification history；
- archived tools/definitions sufficient for interpretation。

这是 preservation responsibility，不要求本报告指定存储技术。

## 26.3 World growth and garbage collection

**[ELBA Architecture Implication]** 长期 entity ecology 会产生 millions of persons、organizations、relationships、events 与 sources。简单删除“非重要”对象会破坏 genealogy、debt、migration、disease、memory、evidence 与 future promotion。Architecture 需要区分 active causal state、compressed historical state、archived trace 与 disposable derived view；任何压缩都有 loss statement 与 claim impact。

## 26.4 Semantic evolution

**[External Academic Research] [Established / Mainstream Academic Position]** Conceptual history强调概念语义与使用随历史情境变化（[Koselleck, *The Practice of Conceptual History*](https://www.sup.org/books/theory-and-philosophy/practice-conceptual-history)）；Skinner警告脱离当时语言/意图语境解释思想会导致 mythologies/anachronism（[Skinner, 1969](https://www.jstor.org/stable/2504188)）。

**[ELBA Proposed Direction]** 区分：world actors 当时使用的 category；simulation internal analytical category；later observer/EHS category。新类别出现时，不 retroactively relabel past persons as if they used it；研究者可建立 later analytical mapping，但需 provenance 与 uncertainty。

## 26.5 Bias compounding and regime shifts

**[ELBA Architecture Implication]** 短期看似可接受的 uniform tie-break、constant archetype、small growth bias、missing migration 或 fixed action menu，会在几十年后主导世界。Qualification 需测试 path-dependent distribution、rare transition、extinction、institutional diversity 与 resolution churn，而不仅是 monthly conservation。

## 26.6 Governance cadence

**[Project Author Direction]** Canon/EHS review 不得成为每月 progression gate。

**[ELBA Proposed Direction]** 长期运行可按技术完整性持续推进，并在异步 governance 中冻结/审查 identified tranches、events 或 thematic corpora。治理可以暂停某类 claim、Canon admission 或 downstream product，不得以“史学未写完”阻断有效 world execution。

## 26.7 Open questions

**[Open Question]** 何种 ontology/category change 可在同一 Actual lineage 中向前生效，何种 change 改变 causal semantics 因而必须新 branch/generation？

**[Open Question]** 长期压缩/archival resolution 的 evidence ceiling 与可恢复保证由谁 qualification？

---

# 27. Anti-game / False Precision / Anachronism Review

## 27.1 Game-like failure signatures

**[ELBA Architecture Implication]** 下列模式若成为主要因果机制，会使 ELBA 更像 strategy game 而非 experimental historical world：

- nations with fixed personality/score sheets；
- eternal roster and modern borders；
- universal action menus keyed only by role；
- monthly event cards与arbitrary cooldown；
- tech tree/unlocks；
- war strength comparison and instant territory transfer；
- scalar legitimacy/stability/nationalism/culture；
- optimal-agent teleology；
- narrator-selectable rerolls；
- visible world truth fed directly to actors；
- “historical flavor text”掩盖无机制 state deltas。

这不是说离散状态、指标、规则或事件不能使用；它们必须服务于研究问题、保留 causal carriers、允许反例与不确定性，并受 claim ceiling 约束。

## 27.2 False precision

**[External Academic Research] [Established / Mainstream Academic Position]** 历史 macro statistics 常由不完备 sources 与重建 assumptions产生。Jerven 对发展统计的研究表明，measurement procedures、rebasing与data quality可实质改变 GDP narratives（[Jerven research](https://www.mortenjerven.com/research/)）。Scott 对 administrative legibility 的研究则警告，国家可通过 standardized categories简化社会，而简化既产生 capacity也删除 local knowledge（[Scott, *Seeing Like a State*](https://www.jstor.org/stable/j.ctt1nq3vk)）。

**[ELBA Proposed Direction]** 数值保留 scale/interval/distribution/provenance/measurement model；`UNKNOWN` 不用 plausible point estimate 静默覆盖。可执行性需要数值时，应明确其是 model latent、prior、archetype、constraint 还是 observed estimate，并限制 historiographical claim。

## 27.3 Historical category ontology

**[ELBA Proposed Direction]** `state`、`nation`、`citizenship`、`race`、`ethnicity`、`class`、`empire`、`colony`、`bureaucracy`、`GDP`、`ideology`、`border` 与 `rational actor` 不能默认具有 20/21 世纪同义。每个 material category 需：historical label/use；speaker/institution；valid interval；competing meanings；analytical mapping；以及是否进入 actor self-understanding、administrative practice 或 only later historiography。

## 27.4 Anti-anachronism tests

**[ELBA Proposed Direction]** 对重大机制/产品提问：

1. 当时 actors 能否使用该概念/信息？
2. 该边界/单位/分类当时由谁建立，是否 contested？
3. 现代数据对过去做了何种 retrospective harmonization？
4. 模型是否把 later outcome 作为 earlier agent knowledge？
5. “country/state/nation/government”是否被互换？
6. 现代 policy rationality 是否替代当时 institution/role/values？
7. 低档案可见是否被误作低历史活动？

## 27.5 Ethical and representational risk

**[ELBA Architecture Implication]** genocide、enslavement、colonial extraction、forced migration、famine、religious persecution 与 identity violence 不能被娱乐性 event bonus/penalty表达。即使 world mechanics需要抽象，也应保留 actors、coercion、victims/populations、material effects、responsibility uncertainty、sources/silences 与 claim restrictions。

**[Open Question]** Project Author 是否需要独立的 ethical/harm representation governance 决策，尤其用于 mass violence、race/ethnicity与colonial categories？

---

# 28. Historical Stress-test Cases

## 28.1 Use rule

**[ELBA Proposed Direction]** 以下案例是 architecture stress tests，不是要求 ELBA replay 已知结果，也不是以 outcome matching 取代 validation。测试问题是：若人工世界出现类似机制，系统能否表示、追踪、观察、解释和限制 claims？

## 28.2 Cross-regional case portfolio

**[External Academic Research] [External Modeling / Dataset Practice]** 下列真实案例与来源仅用于检验 representation capability；其实际结果既不是 ELBA 的预定轨迹，也不是单一 outcome benchmark。

| Case | Region / period | Mechanisms stressed | Architecture pass question | Research anchor |
|---|---|---|---|---|
| Baring Crisis | Argentina–London–Latin America, 1890s | sovereign/provincial debt、banks、contagion、gold/credit、information | focal Europe外部金融网络能否内生反馈；非国家 bank是否有agency | [NBER study](https://www.nber.org/system/files/working_papers/w13403/w13403.pdf) |
| First Sino-Japanese War | East Asia, 1894–95 | military reform、naval logistics、empire、treaty、territorial change、recognition | 当前不存在于 Europe roster 的 actors能否成为高分辨率中心 | [COW/MID data context](https://correlatesofwar.org/data-sets/mids/) |
| Bombay plague / Indian famine crises | South Asia, 1896–1900 | disease、climate/food、colonial administration、migration、information、coercion | hazard、food market、colonial capacity与source bias能否耦合 | [historical epidemic-method study](https://pmc.ncbi.nlm.nih.gov/articles/PMC11815498/) |
| Philippine Revolution / Spanish-American War | Caribbean–Pacific, 1896–1902 | colonial revolution、interstate war、sovereignty transition、occupation | empire aggregate能否分解 colony/local movements与外部 force | [COW Territorial Change](https://correlatesofwar.org/data-sets/territorial-change/) |
| Boxer movement and intervention | China/global, 1899–1901 | movement、religion、foreign coalition、siege、misperception、indemnity | decentralized movement与multi-state intervention可否共存于网络 | [global-history methodology](https://www.cambridge.org/core/books/rethinking-global-history/introduction/F848C1BE701D115F57E10DA742031A9C) |
| Russo-Japanese War + 1905 Revolution | Eurasia, 1904–05 | war–finance–legitimacy feedback、military learning、domestic contention | external war如何改变 regime、movement与fiscal system | [Jervis perception framework](https://www.jstor.org/stable/j.ctvc77bx3) |
| Xinhai Revolution | China, 1911–16+ | provincial uprisings、dynastic end、state continuity、competing governments、warlord fragmentation | government/regime/state是否分别转型；province/military entities如何重组 | [US Office of the Historian](https://history.state.gov/milestones/1899-1913/chinese-rev) |
| Mexican Revolution | Mexico, 1910–20s | regional factions、civil war、army dissolution/reformation、land、constitution、state-building | movement/faction/government与territorial control能否动态演化 | [Cambridge chapter](https://www.cambridge.org/core/books/state-and-nation-making-in-latin-america-and-spain/mexican-state-porfirian-and-revolutionary-18761930/57778F8B6575A3D55FF31E31266C673E) |
| First World War | Global, 1914–18 | alliance obligations、mass mobilization、industry、shipping、empire、colonial troops、finance、propaganda | 多层global systems与不同时间尺度能否闭合 | [1914–1918 Online](https://encyclopedia.1914-1918-online.net/) |
| Russian Revolution/Civil War | Eurasia, 1917–22 | coup/revolution distinction、dual power、civil war、ideology、successor claims、debt repudiation | office、government、regime、state、army、party是否可分裂/继承 | [Archigos leaders practice](https://www.prio.org/publications/40) |
| 1918 influenza | Global, 1918–19 | war mobility、multiwave epidemic、censorship/reporting、public health、demography | disease与information/war/population是否互馈；观察滞后能否表示 | [CDC historical review](https://archive.cdc.gov/www_cdc_gov/flu/pandemic-resources/1918-commemoration/1918-pandemic-history.htm) |
| Ottoman dissolution / Turkish succession | Middle East/Balkans, 1908–23 | regime change、imperial collapse、wars、population exchange、debt/archives、continuity controversy | successor inheritance能否逐对象、逐承认 actor处理 | [continuity debate](https://www.cambridge.org/core/journals/leiden-journal-of-international-law/article/turkey-successor-or-continuing-state-of-the-ottoman-empire/B3512009F20CED7173E9D27E37A5EE83) |
| Great Depression | Global, 1929–39 | bank networks、gold regimes、trade collapse、unemployment、politics、policy diffusion | model能否产生跨域 contagion而非global shock card | [JST Macrohistory](https://sites.google.com/site/oscarjorda/home/macrofinancial-data) |
| Chinese Civil War | China, 1927–49 | competing state projects、territorial control、parties/armies、foreign intervention、migration | 一个“China country record”能否容纳多重 government/army/polity claim | [CHGIS historical geography](https://gis.harvard.edu/china-historical-gis) |
| Indian independence and Partition | South Asia, 1940s–50s | decolonization、union/partition、citizenship、mass migration、identity violence、assets/institutions | successor、population、border、archive与memory能否同时处理 | [Cambridge migration chapter](https://www.cambridge.org/core/books/migration/partition-of-india-and-migration/9302E01005E984B36BFAAB8FD7017F01) |
| Indonesian Revolution | Southeast Asia, 1945–49 | decolonization、external intervention、regional authority、state formation、financial settlement | colony不是空 territory；movement/government/foreign recognition可否演化 | [Cambridge state-formation case](https://www.cambridge.org/core/books/external-intervention-and-the-politics-of-state-formation/creating-indonesia-18931952/E946517EB8969B67B30DD09C18186787) |
| African decolonization portfolio | Africa, 1940s–70s | empire dissolution、nationalism、language、borders、armed/nonarmed movements、capacity inheritance | global recentering、colonial successor institutions与data scarcity能否处理 | [Cambridge World History](https://www.cambridge.org/core/books/cambridge-world-history/decolonization-and-its-legacy/F8DF0879F5E4B701A33D92D9F33A201D) |

## 28.3 Pass criteria

**[ELBA Proposed Direction]** Stress case 不要求相同 outcome；至少检查：entities可表示；identity/lifecycle一致；global interfaces存在；causal timing可追；uncertainty不被抹平；actors只使用可得信息；sources有偏差/缺失；EHS可形成 rival explanations；qualification能限制过度 claim。

**[Open Question]** Project Author 应选哪些 cases 成为 architecture benchmark suite，哪些只保留 research references？选择需跨地区、机制和资料可得性，而非按 narrative familiarity。

---

# 29. Important External Projects / Datasets / Modeling Traditions

## 29.1 Dataset and project fitness matrix

**[External Academic Research] [External Modeling / Dataset Practice]** 下表逐项区分项目所解决的问题、未解决的问题、1891 适用性与 ELBA 可允许的使用角色；任何一行都不构成数据采用或 qualification。

| Project / dataset | Solves / provides | Does not solve | 1891 suitability | ELBA use discipline |
|---|---|---|---|---|
| [COW State System](https://correlatesofwar.org/data-sets/state-system-membership/) | 1816+ state membership operationalization | sovereignty bundle、internal actors、colonies完整性 | **Partial** | membership benchmark/method；不可作完整 ontology |
| [COW Territorial Change](https://correlatesofwar.org/data-sets/territorial-change/) | 1816+ territorial change events | fine control、population、legal inheritance | **Useful but incomplete** | stress/benchmark；需 GIS/legal evidence |
| [CShapes](https://icr.ethz.ch/data/cshapes/) | 1886+ global boundaries/dependencies | causal relations、uncertain control、institutions | **High temporal fit from 1886** | spatial baseline candidate，仍需 evidence/licensing review |
| [EPR / GeoEPR](https://icr.ethz.ch/data/epr/) | politically relevant groups、settlement geography | all identities、pre-1946 dynamics、自我认同 | **Low direct fit** | methodology/group-salience concepts only |
| [UCDP](https://ucdp.uu.se/downloads/) | conflict actor/event/termination definitions, post-1946 | 1891 data、all violence、full mechanisms | **Low direct fit** | definition and validation practice |
| [ATOP](https://www.atopdata.org/) | alliance treaty obligations 1815+ | actual compliance、informal alignment | **Good temporal fit** | treaty/obligation benchmark，not behavior truth |
| [Archigos](https://www.prio.org/publications/40) | effective leaders 1875–2004、entry/exit | institutions、collective agency、all offices | **Moderate–good** | leader-transition benchmark；not actor ecology |
| [Seshat](https://seshat-global-history-databank.github.io/seshat/) | long-run polity/social variables、codebook practice | complete world state、uncontested coding | **Variable** | methodology/pattern benchmarks；case review required |
| [Historical V-Dem](https://www.v-dem.net/about/historical-v-dem/) | expert-coded institutions back to 1789 for subset | global 1891 coverage、objective ground truth | **Partial** | institutional benchmark with uncertainty |
| [COW IGO](https://correlatesofwar.org/data-sets/igos/) | IGO memberships 1815+ | firms/movements/informal networks | **Good for scope** | transnational-government organization layer only |
| [Maddison Project](https://www.rug.nl/ggdc/historicaldevelopment/maddison/?lang=en) | long-run GDP/population reconstructions | contemporaneous knowledge、distribution、precision | **Useful aggregate** | broad constraints/benchmark, never exact actor input by default |
| [TRADHIST](https://www.cepii.fr/cepii/en/bdd_modele/bdd_modele_item.asp?id=32) | bilateral trade 1827–2014 | balanced early coverage、all commodities/colonial flows | **Partial** | network benchmark + missingness model |
| [JST Macrohistory](https://sites.google.com/site/oscarjorda/home/macrofinancial-data) | macrofinancial series from ~1870 subset | global 1891 coverage、micro/colonial systems | **Partial** | selected-country validation/stress |
| [Historical Financial Statistics](https://www.centerforfinancialstability.org/hfs.php) | long financial series ~1500–1950 | complete standardized global network | **Potentially useful** | source-by-source provenance/definition review |
| [IPUMS International](https://international.ipums.org/) | harmonized census microdata | uniform historical categories/coverage | **Country-specific** | demographic reconstruction where source exists |
| [HYDE](https://landuse.sites.uu.nl/hyde-project/) | gridded population/land-use reconstructions | exact local truth、institutions/migration | **Broad constraint** | low-resolution environmental/population priors with uncertainty |
| [Human Mortality Database](https://www.mortality.org/Project/Overview) | high-quality mortality series for selected populations | global 1891 coverage、cause mechanisms | **Limited geography** | calibration/benchmark where available |
| [DEMIG](https://www.migrationinstitute.org/data/demig-data/demig-c2c-data) | bilateral migration post-1946; some longer totals elsewhere | 1891 global flow network | **Low direct** | methodology and later validation periods |
| [Glottolog](https://glottolog.org/) / [WALS](https://wals.info/) | language catalog/classification; structural features | speaker counts、use domains、politics、1891 dynamics | **Reference only** | identifiers/features, not language ecology state |
| [CHAT](https://www.nber.org/research/data/cross-country-historical-adoption-technology) | 1800+ technology adoption indicators | use quality、causal impact、uniform coverage | **Moderate** | diffusion benchmarks with definition review |
| [NOAA 20CRv3](https://psl.noaa.gov/data/20thC_Rean/) | 1836–2015 ensemble weather reconstruction | exact local observations、human vulnerability | **Temporal fit; variable confidence** | ensemble forcing/benchmark; preserve spread |
| [World Historical Gazetteer](https://whgazetteer.org/) | place records linked across time/language | authoritative borders、complete world coverage | **Useful reference** | reconciliation/aliases/provenance methodology |
| [China Historical GIS](https://gis.harvard.edu/china-historical-gis) | Chinese admin geography 221 BCE–1911 and 1820/1911 layers | full social/economic world、uncontested boundaries | **Excellent regional relevance** | regional spatial benchmark; not global ontology |
| [Clio-Infra](https://clio-infra.eu/) | global historical socio-economic data hub | uniform measurement/complete 1891 state | **Variable** | discovery and comparative constraints; dataset-specific review |
| [World Religion data / ARDA RAS](https://ras.thearda.com/) | modern religion/state measures (RAS 1990–2014) | 1891 direct data、practice/organization ecology | **Not direct** | concepts/method only; do not backcast |

## 29.2 Modeling traditions

**[External Academic Research] [External Modeling / Dataset Practice]** 这些传统提供互补的建模实践，不存在因被列入即成为 ELBA architecture choice 的默认继承。

| Tradition | Strength | Known limitation | ELBA implication |
|---|---|---|---|
| Agent-based modeling | heterogeneous agents、local interaction、emergence | calibration/validation、arbitrary behavior、compute | use where agency/interaction material；ODD-like transparency |
| System dynamics | stocks/flows、feedback、delays、long horizons | aggregate homogeneity、weak identity/lifecycle | use for material/macrosystems, not replace actors |
| Network science | relational structure、diffusion、centrality、multilayer/temporal paths | edge semantics/context may be thin | typed/time-bounded relations and mechanisms |
| Discrete-event simulation | explicit events、queues、time ordering | slow processes/continuous change need representation | causal schedule semantics and process coupling |
| Event-history/survival models | timing of transitions、hazards、censoring | observational association ≠ mechanism | benchmark lifecycle timing, not sole world engine |
| Historical GIS | changing places/borders、spatial joins | false border precision、modern cartographic categories | time-bounded geometry + uncertainty + claims |
| Process tracing | within-case mechanisms/evidence | limited generalization、not executable validation | EHS causal analysis and benchmark design |
| Pattern-oriented modeling | multiple patterns constrain ABM | pattern choice/independence difficult | multi-pattern causal/world qualification |
| VVUQ / sensitivity | technical/empirical credibility and uncertainty | thresholds purpose-dependent | qualification profiles, nontransitive claims |
| Federated/hybrid modeling | fit method to domain/scale | semantic/time/interface mismatch | cross-model contracts need independent qualification |

## 29.3 General dataset rule

**[ELBA Proposed Direction]** 外部 dataset 对 ELBA 可有五种不同角色：identifier/reference；historical input candidate；constraint/prior；calibration/validation benchmark；methodological exemplar。每次使用必须显式声明角色，禁止“著名数据集 = 可直接作为 1891 world truth”。

---

# 30. Newly Discovered Core Problems

## 30.1 Discovery test

某问题若改变 historical realism、causal validity、world continuity、actor identity、global closure、EHS epistemology 或 long-term scalability，且不能仅通过局部实现优化解决，即被判为 core architecture issue。

## 30.2 NCP-01 — Epistemic multi-temporality

**[ELBA Architecture Implication]** 该问题之所以属于 core architecture： 发生、观察、记录、发现、录入、解释和治理时间混合，会制造 future leakage 和 retroactive rewrite；影响 actor decisions、EHS claims、Canon 与 replay。

**[ELBA Proposed Direction]** 由 DEC-V3-009 主责，DEC-V3-007/005共同约束；采用多时钟语义而非单时间戳。

## 30.3 NCP-02 — Historical semantic/category evolution

**[ELBA Architecture Implication]** 该问题之所以属于 core architecture： 若 ontology 永恒不变，100 年世界会用 2026 concepts塑造1891 actors；若随意改 schema，又会破坏 identity/replay/claims。

**[ELBA Proposed Direction]** META 负责 version/compatibility；DEC-V3-001/003定义 world与actor category responsibility；DEC-V3-009保存 later analytical mappings。

## 30.4 NCP-03 — Observer institutions are causal actors

**[ELBA Architecture Implication]** 该问题之所以属于 core architecture： Census、statistical offices、maps、police files、press、archives 不只测量世界；其 categories影响 tax、conscription、identity、territory与policy。Observation layer不能完全无反馈，但反馈必须经当时 world actors，而不是 EHS hindsight。

**[ELBA Proposed Direction]** 区分 world-internal observation institutions 与 post-run EHS observation；只允许前者通过正常 causal path 反馈。

## 30.5 NCP-04 — Claim-relative causal closure

**[ELBA Architecture Implication]** 该问题之所以属于 core architecture： 绝对“世界已闭合”不可证；不同问题需要不同 actors/systems/horizons。若 closure 只是 global badge，会把 omission 风险隐藏在 qualification 后。

**[ELBA Proposed Direction]** DEC-V3-002 定义 coverage duty 与 residuals；DEC-V3-005 对每个 claim/profile评估 closure adequacy。

## 30.6 NCP-05 — Cross-model causal compatibility

**[ELBA Architecture Implication]** 该问题之所以属于 core architecture： 单个 economy、war、population model 都合格，组合后仍可能 double count、时钟错位、变量语义冲突或违反 stock conservation。资格非传递性在这里是实质架构要求。

**[ELBA Proposed Direction]** 新增/独立化 causal execution/interface decision；qualification 增加 composition profile，而不自动继承 constituent passes。

## 30.7 NCP-06 — Resolution hysteresis and information debt

**[ELBA Architecture Implication]** 该问题之所以属于 core architecture： 长期降级会丢失内部异质性；将来升格时若没有先前分布和 commitments，只能凭空造史。低证据地区还可能因低分辨率持续被判低材料性，形成反馈偏差。

**[ELBA Proposed Direction]** DEC-V3-008 定义 loss budget、hysteresis、latent heterogeneity、promotion evidence与qualification。

## 30.8 NCP-07 — Reflexivity and intervention

**[ELBA Architecture Implication]** 该问题之所以属于 core architecture： 若外部 Project Author、policy experiment或世界内actor接触 forecast/analysis，预测可能改变行动；model output 成为世界输入后，prediction target不再独立。

**[ELBA Proposed Direction]** DEC-V3-009规定外部反馈 lanes；Actual不得接受 EHS/forecast注入，除非作为明确 intervention branch并有 identity。

## 30.9 NCP-08 — Semantic compression and historical information loss

**[ELBA Architecture Implication]** 该问题之所以属于 core architecture： 10–100年实体/事件量必然要求压缩；若压缩规则不受 architecture/qualification治理，会删除后来解释所需的细节或制造不可区分 pasts。

**[ELBA Proposed Direction]** 保存 loss statement、affected claims、recoverability与source lineage；压缩是 resolution governance，不只是storage optimization。

## 30.10 NCP-09 — Moral/legal harm representation

**[ELBA Architecture Implication]** 该问题之所以属于 core architecture： 强制、暴力、displacement、slavery/colonial extraction等决定 population、identity、state formation与sources，也影响产品伦理。把它们压成 stability/cost 会系统性扭曲因果与史学。

**[ELBA Proposed Direction]** 作为 DEC-V3-001/003/004/009 横切 requirement，必要时独立 governance decision；不由本报告制定伦理 Canon。

## 30.11 NCP-10 — World conservation and accounting across entity change

**[ELBA Architecture Implication]** 该问题之所以属于 core architecture： Split/merge/succession/resolution change若不能说明 population、territory、assets、debts、forces与records去向，会出现无因创造/消失，破坏长期 world continuity。

**[ELBA Proposed Direction]** 将 conservation/explicit residual 作为 historical-world与causal qualification的 architecture invariant，具体机制按domain决定。

---

# 31. Architecture Implications for Current META-V3-001 and DEC-V3-001 through DEC-V3-009

## 31.1 Status discipline

**[Existing Project Evidence]** ADP-1.1 的 META-V3-001 与 DEC-V3-001…009 均是 `DRAFT — PROJECT AUTHOR DECISION REQUIRED` 体系中的 proposal/conditional preference；本报告不改变其 status。数字编号不表示逻辑顺序。

## 31.2 Decision impact matrix

| Current record | Research-supported amendment | Depends on / cross-impact | What must not be inferred |
|---|---|---|---|
| **META-V3-001 — V3 Subject / Version / Trust / Authority** | subject identity 应覆盖 world model、ontology/category version、causal composition、capability/config/runtime、Actual branch、source/EHS/AI tool与qualification lineage；分开 architecture approval、qualification、Canon、execution与status revocation authority | all DEC；尤其 005/009 | “V3”已正式发布；cached status证明 live conformance |
| **DEC-V3-006 — Research Objective / Historical Question** | 吸收 AUTHOR-DIR-02 的 plural priority；每个研究 activity 仍声明 mode、question、horizon、comparison、claim与uncertainty。prediction、explanation、counterfactual、writing分开qualification | META, 005, 009 | world-first意味着无研究问题/无intended purpose；ensemble频率就是概率 |
| **DEC-V3-007 — Foundational Canon / Frontier** | 吸收 AUTHOR-DIR-03：1814–1890 frozen、1891-01-01 generated Actual、async Canon/EHS、no monthly epistemic gate；补 ongoing processes、UNKNOWN、actor memory/perception、no-future-leakage、correction/branch、evidence-regime transition | META, 001, 009, 005 | Foundational Canon冻结意味着所有1891初始变量已知；post-frontier Actual自动Canon |
| **DEC-V3-001 — Historical World Definition** | 八项最低域扩展为 material state、dynamic entity ecology、multi-layer relations、constraints、causal time、uncertainty、observation/source conditions与historical inheritance；明确 world≠knowledge≠explanation | 006/007；blocks 002/003/008/009 | 更多state fields即可构成历史世界 |
| **DEC-V3-002 — Global Scope / Causal Closure** | coverage 以 actors/systems/networks/flows及claim-relative materiality定义；明确 omitted residual、feedback duty、boundary uncertainty；global history/world-systems只作方法来源，不作唯一理论 | 001, 006；couples 008/005 | 全球等于国家数；core+interface Option B已批准；一次closure badge适用于所有claims |
| **DEC-V3-008 — Resolution Governance** | 保持独立 DEC；八轴 resolution、floor/ceiling、promotion/demotion preservation、loss/hysteresis、materiality anti-bias、requalification | 001/002；blocks detailed 003 and profiles 005 | resolution只是compute setting；uniform schema等于uniform resolution |
| **DEC-V3-003 — Dynamic Historical Actor** | 建议拆分：agency/decision；entity ecology/lifecycle；polity-government-regime-succession；population/collective identity interfaces。material state 与 cognitive/institutional agency分离 | 001/002/008/007；feeds 009/005 | Country只需从vector升级成一个更复杂、统一理性agent |
| **DEC-V3-009 — Simulation–Observation–Canon–Historiography Interface** | 七层概念边界；Actual/nonactual lanes；source production vs Source Ecology；多种epistemic clocks；provenance/derivation；correction/supersession；no retroactive rewrite；external intervention/reflexivity | 007/001/003；blocks 004；feeds 005 | EHS可读取omniscient world internals并仍称“历史证据”；later knowledge可改过去 |
| **DEC-V3-004 — EHS / AI Historiography** | 按 AUTHOR-DIR-06目标扩展为 cognition chain；AI activity/authority matrix；claim/source/model lineage；reviewer independence为结构属性；model/provider drift与incident governance | 009, 006, 005, META | 当前EHS已是agent runtime；换prompt即独立red-team；AI可阻断progression |
| **DEC-V3-005 — Qualification Framework** | 保留五类profile并增加 composition、resolution-change、long-horizon、AI-tool/agent与claim map；nontransitive；live subject、validity、requalification、revocation、claim permissions | common semantics early；profiles在subjects决定后关闭 | technical PASS、historical plausibility、causal adequacy、Canon、truth相互推出 |

## 31.3 New independent decision pressure

**[ELBA Architecture Implication]** 现有 records 仍未给以下两个问题足够独立层级：

1. **Causal Time / Execution / Composition Semantics**：event/process/structure、read/write/commit、same-time order、delays、cross-model ownership、conservation与composition qualification；
2. **Uncertainty / Ensemble / Counterfactual / Branch Identity**：不确定性taxonomy、randomness interpretation、Actual/nonactual identities、common random numbers、reroll prohibition、intervention与claim language。

若埋在 DEC-V3-002/003/009 的后果段，这两个问题容易继续由实现顺序或运行惯例暗中决定。第 34 节建议独立 decision records；最终 ID 由 architecture governance 决定。

## 31.4 Existing project findings response

| Existing finding family | Research response | Remains open? |
|---|---|---|
| HWS-GCM-01…06 | 将 global 定义转向 causal coverage；补 networks/flows、interface residual、time/composition与qualification | Yes — no architecture approval/implementation evidence |
| ACT-01…07 | 从 lifecycle API 扩展为完整 entity ecology、representation、succession、identity/collective dynamics | Yes — current production capability仍未证明 |
| EHS-01…06 | 定义 cognition chain、AI权限、independence、claim/source/tool provenance与revision propagation | Yes — EHS target有方向但无operational qualification |
| GOV-01…06 | subject/live conformance、nontransitive profiles、authority separation、semantic/version lineage | Yes — governance decisions needed |
| R-01…14 | 研究新增 resolution information debt、epistemic clocks、composition risk、category evolution、reflexivity | Yes — risk recognition不是mitigation |

---

# 32. Decisions That Can Now Be Closed

## 32.1 Board authority limitation

**[Existing Project Evidence]** 本 Board 不是 Project Author、Architecture Approver、Canon Authority 或 qualification assessor。因此，**本节不关闭或批准任何 DEC**。“Can now be closed”仅表示外部研究与 Author Direction 已足以把某些问题提交给 scope-correct authority 作明确决定，无需再以“学术基础不足”为由保持模糊。

## 32.2 Directionally settled inputs for this research program

| Question | Research disposition | Why it is ready for governance closure | Remaining authority act |
|---|---|---|---|
| Core epistemic process | Simulation → Observation → Explanation → Writing | AUTHOR-DIR-01，且与 EFR/现有 EHS separation一致 | 将边界/feedback写入 DEC-V3-001/009/004并批准或修订 |
| Research-program plurality and priority | continuation > possibility/counterfactual > mechanism > product | AUTHOR-DIR-02 已给方向；research modes可分型qualification | Project Author 确认 scope、claim与horizon contract |
| Foundational/Actual boundary direction | 1814–1890 frozen；1891-01-01后generated Actual | AUTHOR-DIR-03；现有 architecture已有Actual≠Canon | 关闭exact inheritance/no-future-leakage/correction细则 |
| Async progression governance | simulation无AI/EHS/Canon monthly veto；only technical/integrity fail-closed | AUTHOR-DIR-03；与多时钟设计一致 | 定义fail-closed taxonomy与非阻断review effects |
| Global + dynamic multi-resolution direction | both required；Europe非永久core | AUTHOR-DIR-04；研究支持coverage/resolution正交 | 关闭materiality、interfaces、promotion/demotion、qualification |
| Actor upgrade direction | state vector仅material layer；evolving entity ecology required | AUTHOR-DIR-05；跨学科证据充分支持 | 决定taxonomy、representation、agency/lifecycle拆分 |
| EHS target/AI authority ceiling | full cognition/historiography + constrained automation；无四类authority | AUTHOR-DIR-06；AI risk research支持 | 决定workflow、independence、agent permissions、profiles |
| “V3” provisionality | working label，formal lineage未定 | AUTHOR-DIR-07 | META-V3-001 scope-correct authority正式命名/版本化 |
| Qualification non-transitivity | five subject profiles不可相互推出 | VVUQ、conformity与项目review一致 | DEC-V3-005 formal approval and claim map |
| World/knowledge/evidence/product separation | 不可合并 | 项目与外部provenance/史学方法共同支持 | DEC-V3-001/009/004边界批准 |

## 32.3 Not ready to close

**[ELBA Architecture Implication]** 上述方向可提交关闭，不等于具体 option、threshold、data source、model form、resolution grade 或 qualification criteria 已充分决定。特别是 v1.0/v1.1 中任何 Option B 仍不能因本报告被升级为 approved baseline。

---

# 33. Decisions That Still Require Project Author Judgment

## 33.1 Research program and claims

1. **[Open Question]** “Actual continuation / conditional future exploration”的最高允许语言是什么：trajectory、scenario、forecast、probability还是possibility？
2. **[Open Question]** 多目标 world platform 的 project-level success criteria 如何与每个 question-specific model/profile共存？
3. **[Open Question]** 哪些 generated research questions 可由 AI 自动开启，哪些需 Author登记才能产生对外 claim？

## 33.2 World and frontier

4. **[Open Question]** 1891-01-01 inheritance surface的 exact subject、temporal instant与ongoing-process semantics是什么？
5. **[Open Question]** Foundational Canon 的 `UNKNOWN` 如何继承为 post-frontier uncertainty，而不是默认值？
6. **[Open Question]** foundation error correction何时新 branch、何时 supersession mapping、何时 Canon governance action？

## 33.3 Entity ecology and political continuity

7. **[Open Question]** entity taxonomy 的 minimum mandatory kinds是什么；哪些可在特定 capability中暂不展开？
8. **[Open Question]** collective representation/authority的 operational criteria是什么，如何允许 contestation？
9. **[Open Question]** polity/state continuity与succession由哪些因素、何种 authority作 Actual-operational判断？
10. **[Open Question]** government/regime/state/polity/empire/dependency/territory是否在 architecture中成为独立 decision subjects？
11. **[Open Question]** population与collective identity在低分辨率下保留何种 heterogeneity，才能避免promotion造史？

## 33.4 Global coverage, resolution, and causal time

12. **[Open Question]** claim-relative causal-closure test 的 materiality、horizon、residual tolerance与assessor是谁？
13. **[Open Question]** global boundary interfaces按国家、region、commodity、network、system还是机制组织？
14. **[Open Question]** promotion/demotion可自动发生到什么程度；谁定义loss budget与hysteresis？
15. **[Open Question]** causal execution的同时间event、read/write/commit、delay、ownership、conservation语义是什么？
16. **[Open Question]** federated/hybrid model composition是否需要独立qualification profile？

## 33.5 Uncertainty and branches

17. **[Open Question]** Actual、ensemble、counterfactual、benchmark、sensitivity与intervention lanes的identity及交叉使用规则是什么？
18. **[Open Question]** 哪些 stochastic components表达 aleatory assumption，哪些只是 epistemic placeholder；claim如何区分？
19. **[Open Question]** technical invalidation与结果不合预期如何区分，谁可授权重执行且不构成reroll？

## 33.6 Observation, EHS, and qualification

20. **[Open Question]** world-generated source objects与downstream Source Ecology各自的authority、clock与admissibility是什么？
21. **[Open Question]** EHS是否能读取完整 world truth用于mechanism diagnostics；若能，如何与historian-evidence lane隔离？
22. **[Open Question]** AI analyst/reviewer independence的最低组织、provider、model与context separation是什么？
23. **[Open Question]** 五类 qualification的assessor、validity、revocation、claims、failure effects和requalification triggers是什么？
24. **[Open Question]** 哪些 qualification failure只限制claims/Canon/product，哪些属于 genuine technical/integrity fail-closed？

## 33.7 Long-term and ethics

25. **[Open Question]** ontology/category evolution何时可同-lineage向前，何时要求generation/branch change？
26. **[Open Question]** long-term compression/archival loss允许到何程度；后续研究如何知道哪些claims已不可恢复？
27. **[Open Question]** mass violence、colonialism、race/ethnicity、forced migration是否需要独立 ethical representation authority/review？

---

# 34. Recommended Additions / Splits / Amendments to the Architecture Decision Package

## 34.1 Revision posture

**[ELBA Proposed Direction]** 下表是对 ADP 下一轮的 review proposal，不是最终 v1.2/v2.0，也不批准任何记录。

| Action | Record / problem | Research basis | Recommended disposition |
|---|---|---|---|
| Retain + amend | META-V3-001 | subject/version/trust已正确提升为基础层；需长期ontology/AI/branch lineage | 增加semantic version、model composition、revocation/status recorder与authority separation |
| Retain + amend | DEC-V3-006 | Author已给plural priority；prediction/explanation仍需claim contract | 把Author Direction写为输入；加入mode/horizon/claim/uncertainty matrix |
| Retain + amend | DEC-V3-007 | boundary方向明确；ongoing processes/UNKNOWN/clocks未闭合 | 扩充inheritance surface、epistemic clocks、correction/branch、no-future-leakage |
| Retain + amend | DEC-V3-001 | historical world问题仍核心 | 明确entity ecology、material/relational/process/observation/uncertainty minimum conditions |
| Retain + amend | DEC-V3-002 | coverage问题不可与resolution合并 | 改为claim-relative closure、actors/systems/networks/flows、residual与feedback duty |
| Retain + expand | DEC-V3-008 | resolution独立层级已正确 | 加loss/hysteresis、latent heterogeneity、materiality anti-bias、compression与requalification |
| **Split** | DEC-V3-003 | 当前“dynamic actor”容纳agency、lifecycle、collective identity、state succession过多层级 | 至少拆为 (a) agency/decision; (b) entity ecology/lifecycle; (c) political continuity/succession；collective identity可为独立或profile子决策 |
| Retain + amend | DEC-V3-009 | cross-layer pipeline必要，但当前范围过大 | 明确七层、clocks、source ecology、lanes、feedback/no-rewrite；若仍过载，拆provenance/branch子DEC |
| Retain + amend | DEC-V3-004 | EHS目标已由Author定向 | 加cognition chain、AI permission matrix、review independence、incident/model drift、claim graph |
| Retain + amend | DEC-V3-005 | five-profile semantics正确 | 加composition/resolution/long-horizon/agent assurance，及live identity、claims、revocation |
| **Add independent DEC** | Causal Time / Execution / Composition | hidden manifest order是existing critical risk；跨模型time/ownership不可由implementation默认 | 独立于scope/resolution，作为world-execution基础决策 |
| **Add independent DEC** | Uncertainty / Ensemble / Branch Identity | Author的Actual/counterfactual/prediction goals要求严格lane semantics | 定义uncertainty types、randomness、reroll、Actual/nonactual、intervention与claim language |
| Consider cross-cutting governance DEC | Historical Category / Semantic Evolution | 10–100年后直接影响identity、anachronism、replay、EHS | 可置META子决策；必须有owner，不得散落在principles |
| Consider cross-cutting governance DEC | Harm / Ethical Representation | mass violence/colonial/identity categories影响world与historiography | 由Author决定独立性；至少绑定owner/authority/claim impact |

## 34.2 Proposed dependency order

**[ELBA Proposed Direction]** 建议逻辑顺序（不等于 ID 重编号）：

1. META subject/version/trust/authority；
2. common qualification semantics；
3. research program + Foundational/Frontier boundary；
4. historical-world definition；
5. global coverage + resolution governance；
6. entity ecology/political continuity/agency；
7. causal time/composition + uncertainty/branch identity；
8. observation/source/provenance pipeline；
9. EHS/AI historiography；
10. subject-specific qualification profiles/claim map。

Specific profiles在其subjects未决定前只能保持 open，即使common qualification semantics已先批准。

## 34.3 Required decision-record fields

**[ELBA Proposed Direction]** 延续 ADP-1.1 的完整 fields，并给每项新增：

- `Research Claim Class Affected`；
- `Historical Category / Temporal Applicability`；
- `Uncertainty / Residual Responsibility`；
- `Cross-model Composition Impact`；
- `Long-horizon / Resolution-change Impact`；
- `Failure Effect: block execution / restrict claim / restrict Canon / restrict product / advisory`。

## 34.4 Candidate principle ownership

**[Existing Review Finding]** IRB-1.1 要求 V3-P01…P12 绑定 owner DEC，且 EFR `[P]` 不自动升级。

**[ELBA Proposed Direction]** 下一版 principle register 应至少覆盖并绑定：world/knowledge/explanation separation→001/009；causal closure→002；resolution governance→008；historical inheritance→007/003；actor evolution→003；evidence discipline→009/004；qualification nontransitivity→005；authority separation→META；causal-time semantics→new DEC；branch/no-reroll→new DEC；semantic evolution→META/001；AI no-self-validation→004/005。全部仍为 proposals，直到 scope-correct approval。

---

# 35. Ranked Research and Architecture Risk Register

## 35.1 Ranking rule

Severity 评估对 historical realism、causal validity、world continuity、epistemic integrity与long-run recoverability的影响；likelihood仅基于既有 evidence和一般机制，不声称统计概率。

| Rank | Risk ID | Risk | Severity | Likelihood | Evidence / rationale | Primary owner |
|---:|---|---|---|---|---|---|
| 1 | DRR-01 | **False global causal claim**：regional internal closure被描述为global world | Critical | High unless decided | 当前无rest-of-world、migration、global finance/environment且Asia缺席 | DEC-002/005 |
| 2 | DRR-02 | **Entity identity/succession rupture**：government/regime/state/territory混同 | Critical | High over long horizon | 当前polity/territory非lifecycle entities；succession UNKNOWN | DEC-003/007 |
| 3 | DRR-03 | **Hidden causal order/composition**：manifest顺序或submodel接口成为理论 | Critical | Demonstrated risk | Independent Review已发现production dependency semantics不足 | New causal-time DEC |
| 4 | DRR-04 | **Epistemic leakage/retroactive rewrite**：later knowledge进入earlier actor/Actual | Critical | Medium–high | 多frontier、多时钟、EHS downstream使边界关键 | DEC-009/007 |
| 5 | DRR-05 | **Resolution invention/deletion**：promotion造史、demotion删commitments | Critical | High under Author direction unless governed | dynamic multi-resolution必然触发 | DEC-008/005 |
| 6 | DRR-06 | **Qualification category error**：technical PASS→historical truth/Canon | Critical | High | Existing R-12/GOV findings；五类subject不同 | DEC-005 |
| 7 | DRR-07 | **AI self-validation and citation confabulation** | Critical | High without structural separation | Current EHS self-assertable fields；external AI evidence | DEC-004/005 |
| 8 | DRR-08 | **Live subject/trust drift**：status不绑定executing bytes/authority roots | Critical | Existing evidence | 40/41 controller drift与trust-root path | META/005 |
| 9 | DRR-09 | **Long-run bias compounding**：小 tie-break/parameter/omission塑造几十年 | High | High | 现有fixed menus/ties与missing domains会复利 | 005 + domain profiles |
| 10 | DRR-10 | **Historical category anachronism** | High | High | modern state/nation/GDP/race等易倒灌 | META/001/003/009 |
| 11 | DRR-11 | **Country anthropomorphism**：state vector或统一agent替代ecology | High | High from current baseline | 当前production actor演化未证明 | DEC-003 |
| 12 | DRR-12 | **Global interface non-reciprocity**：外部只施加shock、不能反馈/行动 | High | High in core+interface | fixed core可能吸收agency与feedback | DEC-002/008 |
| 13 | DRR-13 | **Uncertainty collapse / false probability** | High | Medium–high | 多目标future exploration易把ensemble当probability | New branch/UQ DEC / 005 |
| 14 | DRR-14 | **Source visibility bias**：高档案密度=高历史重要性 | High | High | Source Ecology与global evidence不均；Trouillot问题 | DEC-009/004 |
| 15 | DRR-15 | **Observation institution omission**：census/media/maps无world causality | High | Medium | world→evidence separation若过硬会漏反馈 | DEC-001/009 |
| 16 | DRR-16 | **Transnational actor erasure** | High | High in country graph | current edges mainlycountries；banks/movements/diasporas关键 | DEC-001/002/003 |
| 17 | DRR-17 | **Economic/financial nonclosure** | High | Demonstrated | no world prices/capital/currency network | DEC-002 + causal profiles |
| 18 | DRR-18 | **Migration/demographic nonclosure** | High | Demonstrated | migration_edges=[]；长期人口复利 | DEC-002/003/008 |
| 19 | DRR-19 | **Game-like war/politics** | High | Medium–high | fixed menus/scalar states风险；war needs organizations/logistics | DEC-003 + domain profiles |
| 20 | DRR-20 | **Environmental/disease exogeneity** | High | High from baseline | current global propagation absent | DEC-001/002 |
| 21 | DRR-21 | **Ontology/schema drift and stale provenance** | High | High over 50–100y | long-lived category/tool/claim versions必变 | META/009/005 |
| 22 | DRR-22 | **Cross-layer double counting/nonconservation** | High | Medium | hybrid/federated composition common failure | New causal-time DEC/005 |
| 23 | DRR-23 | **Research-object diffusion**：world platform允许所有claims却无purpose | Medium–high | Medium | plural program不等于无intended use | DEC-006/005 |
| 24 | DRR-24 | **Model monoculture**：单一理论硬编码为historical law | Medium–high | Medium | nationalism、regime、war、economy多争议 | DEC-006 + profiles |
| 25 | DRR-25 | **Harm trivialization / ethical gamification** | High | Medium | mass violence/colonial categories跨world/product | 001/003/004/009 or new governance |

## 35.2 Risk concentration

**[ELBA Architecture Implication]** 风险不是均匀分布。最危险的交汇点有三处：

1. **002 + 008 + 003**：global coverage、resolution与entity identity若未共同设计，会产生低分辨率无主体世界；
2. **007 + 009 + 004**：frontier、observation与EHS若边界不严，会发生future leakage与AI自证；
3. **META + causal-time decision + 005**：subject identity、执行组合与qualification若不绑定，任何技术/历史claim都会漂移。

---

# 36. Final Synthesis: What ELBA WORLD Must Be Able To Do To Credibly Call Itself an Experimental Historical World System

## 36.1 Minimum credible capability statement

**[ELBA Proposed Direction]** 在任何 scope-correct approval 与 qualification 之前，本报告不授予称号。若未来 ELBA 要可信地使用“experimental historical world system”，它至少必须能够：

1. 从明确、冻结、无future leakage的 1891 frontier继承world state、ongoing processes、UNKNOWN与actor memories；
2. 让 Actual 持续推进而不依赖AI/EHS/Canon月度许可，同时在真实technical/integrity failure时fail closed；
3. 把 material/structural state 与 agency、institution、authority、perception、memory和decision分开；
4. 让 persons、offices、organizations、factions、movements、governments、regimes、polities、states、empires、dependencies、territories、populations、identity groups、diasporas与transnational networks出现、变化、分裂、合并、失能、消亡与被继承；
5. 在government/regime change时不自动杀死state，在state succession时逐项处理territory、population、debt、treaties、forces、institutions、citizenship、archives、recognition与memory；
6. 让 ethnicity、nation、language、religion、class与ideology作为历史形成、被分类、被组织和被争议的对象，而非固定traits；
7. 让人口、经济、金融、战争、技术、环境、疾病、信息、文化与跨国网络通过可追踪的stocks、flows、relations、delays和feedback相互作用；
8. 保持整个世界在因果宇宙中，同时按八类resolution动态聚焦，不把Europe固定为本体核心；
9. 在resolution升降时保存identity、history、relationships、commitments、heterogeneity、uncertainty、memory与causal interfaces，并显式记录损失；
10. 明确定义event、process、structure、mechanism、并发、顺序、延迟、read/write/commit与cross-model ownership，使文件顺序不能暗中决定历史；
11. 区分epistemic、aleatory、contingency、model-form、parameter、measurement、semantic、boundary和actor-subjective uncertainty；
12. 为Actual、ensemble、counterfactual、benchmark、sensitivity与intervention维护不可混淆的branch/run identity，禁止按叙事偏好reroll；
13. 只允许由有前提、有资源、有关系、有形成机制和有trace的emergence产生新实体，禁止AI任意造史；
14. 区分world state、actor knowledge、trace/source、observation、evidence、EHS analysis与historiographical product；
15. 保存发生、被知、被记录、被发现、被解释和被治理的不同时间及完整provenance；
16. 允许world内观察机构影响当时world，同时禁止post-run EHS hindsight反向影响Actual；
17. 让AI进行受约束研究、竞争假设、causal/counterfactual analysis、red-team、synthesis和drafting，但不拥有Canon、Actual replacement、reroll或progression veto authority；
18. 以真实独立身份、证据绑定和不可自改提交实现review independence，而非prompt角色扮演；
19. 分别qualification simulation、historical world、causal models、EHS与historiographical products；把每项绑定到subject、scope、purpose、evidence、assessor、validity、revocation和permitted claims；
20. 对10、30、50、100+年进行bias compounding、entity growth、ontology drift、resolution churn、rare transitions、global recentering与archive preservation stress；
21. 用跨地区历史案例检验representation capability，而不把真实历史结果硬编码为唯一正确trajectory；
22. 明确承认false precision、archival silence、Eurocentrism、modern categories与harm representation的风险；
23. 允许抽象，但要求抽象因果充分、证据不过界、误差可见、可被challenge并限制claims；
24. 让所有关键status、authority、qualification、source、claim、product和Actual lineage可审计、可撤销/被supersede且不静默改写过去。

## 36.2 Final Board judgment

**[Existing Project Evidence]** ELBA 当前已有的 deterministic/auditable HWS、layer separation、Actual/Canon distinction、Source Ecology与EHS方法，是进入上述研究议程的实质基础。

**[Existing Review Finding]** 当前证据仍只支持“strong regional, auditable simulation and governance foundation”，不支持已具备 global historical causal world、endogenous entity ecology 或 operational AI historiography 的完成态声明。

**[ELBA Proposed Direction]** 下一步不应先扩展代码或把某一 Option B 固化，而应由 Project Author / scope-correct architecture governance 依第 32–34 节关闭决策层级：研究目标与边界 → worldhood → coverage/resolution → entity ecology → causal time/uncertainty → observation/provenance → EHS/AI → qualification claims。

**[Open Question]** 在这些 decisions 被明确批准、subjects被精确定义并按用途qualification以前，ELBA 应使用何种受限称谓描述下一代目标与当前能力？本报告不自行决定。

---

**END OF RESEARCH REVIEW**  
**NO CANON CHANGE — NO QUALIFICATION — NO DEC APPROVAL — NO IMPLEMENTATION PLAN — NO CODE DESIGN**
