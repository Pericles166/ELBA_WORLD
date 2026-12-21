# Elba Historiographical System v1.0 — START HERE

**项目：** 厄尔巴岛世界 / ELBA_WORLD  
**系统：** Elba Historiographical System（EHS）  
**版本：** 1.0.0  
**状态：** ACTIVE CURRENT HISTORIOGRAPHICAL SYSTEM  
**生效依据：** Project Author instruction at 2026-08-18T10:12+08:00: 调用所有能力...建立 Elba Historiographical System v1.0

## 1. 本次建立解决什么问题

EHS v1.0 不是新的模拟器，也不是 HWS 3.5.0 的插件。它是位于 `Canon Governance` 与正式历史写作之间的独立史学研究系统，用于阻止旧的：

`HWS output → Canon filtering → monthly prose`

短路。

EHS 的核心总纲是：

> **厄尔巴岛世界的历史首先是真实发生的世界，其次才是可被知道的过去，再其次才是被史家提出问题、解释和组织的历史，最后才是被写出来的文本。**

因此：

`HWS / Canonical Reality`
→ `Historical Observability / Source Ecology`
→ `Evidence Horizon`
→ `Historical Questions`
→ `Claims / Rival Interpretations`
→ `Actor + Retrospective Horizons`
→ `Process / Causal Analysis`
→ `Scale / Periodization`
→ `Historiographical Thesis`
→ `Red-Team`
→ `CURRENT MATURE SYNTHESIS`
→ `Writer Firewall`
→ `Literary Composition`
→ `Literary Editorial Review`
→ `GENERAL_HISTORY / Specialized History`

## 2. 本次对 HWS 的影响

- HWS Core 仍为 **3.5.0**；不改 bytes、不重跑 January/February、不重新 qualification。
- Europe-1890 Capability Pack 本轮不升级。
- hwsctl / Windows execution profile / official realization / seed / model-form 均不变。
- EHS 不授权 March 1891，不执行 future tick。
- 只有未来确认“档案、新闻、统计、保密、记录保存/毁损”等必须成为**世界内部的内生动态变量**，且现有 Capability/HWS 无法表达时，才另行提出 Capability 或 Core change。

## 3. 当前史学产品状态

- January 1891 Canon：不变。
- February 1891 Canon：不变。
- 现有 January / February `GENERAL_HISTORY`：保留原 bytes，但不再是 current mature synthesis；降格为 `SUPERSEDED_HISTORIOGRAPHICAL_DRAFT / MONTHLY_METHOD_FAILURE_SAMPLE`。
- 当前正式 `GENERAL_HISTORY`：**NONE — NO MATURE SYNTHESIS YET**。
- Simulation 可在作者未来解除暂停后继续按月运行；但 Canon freeze 不再自动产生 monthly GENERAL_HISTORY。

## 4. 正常月度作者体验

每月模拟后，默认人类产品改为：

1. `AUTHOR_CANON_BRIEF`：本月真正值得作者知道的 actual/Canon 变化，可短、可为空；不是成熟史书。
2. `CANON_STATUS`：哪些进入 Canon / 被排除 / 仍不确定。
3. `HISTORIOGRAPHY_STATUS`：哪些研究问题得到新证据、是否出现新的成熟综合；允许明确写 `NO NEW MATURE SYNTHESIS`。

只有在 EHS 的史学研究真正成熟时，才产生新的正式历史正文。

## 5. 目录导读

- `01_...CONSTITUTION`：史学宪制。
- `02_...ARCHITECTURE`：数据边界、Writer Firewall、系统接口。
- `03_...SOURCE_ECOLOGY`：史料生态与可知性。
- `04_...RESEARCH_WORKFLOW`：史家从问题到综合的工作流。
- `05_...HORIZON`：后见视域、成熟度与 Horizon Sensitivity。
- `06_...CAUSAL_SCALE_PERIODIZATION`：因果、事件、尺度、分期。
- `07_...ANALYST_RED_TEAM`：Historian-Analyst 与 Red-Team。
- `08_HISTORICAL_PROSE_AND_LITERARY_STANDARD_v2.0`：史学完成后的文学写作和反 AI 编辑。
- `10_MONTHLY...v2.0`：新的月度世界生产循环。
- `11_SYSTEM...v3.0`：项目总架构更新。
- `schemas/`：机器可读契约。
- `reference/ehs_validate.py`：参考验证器与 Writer Firewall 静态审计。


## 学术基础与来源分层

本体系不声称存在一个统一的“现代史学教条”。它把依据分为三类：

1. **专业实践底线 / broad professional norms**：证据可追踪、史料批判、解释可争论、视角不等于任意相对主义、学术共同体通过批判改进解释。
2. **理论传统 / theoretical resources**：Collingwood、Gadamer、Danto、Ricoeur、Koselleck、Braudel、Sewell、历史距离、档案理论、process tracing 等为不同问题提供概念资源；它们彼此并非全部同义，也不构成一套学界统一理论。
3. **ELBA 项目推导 / project-original methodology**：四个时钟、Horizon Sensitivity、Actor latent state 作为 anti-anachronism control、Writer Firewall、Historian-Analyst + Historiographical Red-Team、CURRENT MATURE SYNTHESIS 等，是本项目在上述传统基础上的制度化设计，不冒充现成学界术语。

主要校准文献：
- American Historical Association, *Statement on Standards of Professional Conduct*（2023修订版）。
- American Historical Association, *Guiding Principles for Artificial Intelligence in History Education*（2025）。
- R. G. Collingwood, *The Idea of History*；相关哲学史综述见 Stanford Encyclopedia of Philosophy。
- Hans-Georg Gadamer, *Truth and Method*；相关解释学综述见 Stanford Encyclopedia of Philosophy。
- Arthur C. Danto, *Analytical Philosophy of History* / *Narration and Knowledge*。
- Paul Ricoeur, *Time and Narrative*；*Memory, History, Forgetting*。
- Reinhart Koselleck, *Futures Past*。
- Fernand Braudel, longue durée / multiple temporalities 传统。
- William H. Sewell Jr., “Historical Events as Transformations of Structures” (1996)。
- Mark Salber Phillips, *On Historical Distance*。
- Henry Rousso, *The Latest Catastrophe: History, the Present, the Contemporary* (2016)。
- Andrew Bennett & Jeffrey T. Checkel (eds.), *Process Tracing* (Cambridge, 2015)。
- Christopher Gerteis, “Writing Against the Machine: Computational Authorship and Historical Writing” (2026), DOI 10.1111/1468-229x.70092。
- Noah J. Kim-Baumann & Torsten Hiltmann, “HistoRAG” (2026), arXiv:2606.18103。
- Lirong Gao et al., “Can LLMs Act as Historians? … ProHist-Bench” (ACL 2026), DOI 10.18653/v1/2026.acl-long.1378。
- Jiahao Qiu et al., “HistBench and HistAgent” (2025), arXiv:2505.20246。
