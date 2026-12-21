# PROJECT_STATE_2026-08-13

**Project:** 厄尔巴岛世界  
**State date:** 2026-08-13  
**Status:** `ACTIVE — PRE-CAMPAIGN CAPABILITY ENGINEERING`  
**Canonical simulation:** `PROHIBITED_FOR_NOW`  
**Current HWS Core:** `HWS 3.4.1`  
**Day 0:** `1890-12-31 23:59:59`  
**Day 1:** `1891-01-01 00:00:00`  
**Canonical Freeze Gate:** `DISABLED_PENDING_EUROPE_1890_CAPABILITY_PACK`

---

## 1. Six Core Objects

| # | Core object | Current status | Governance meaning |
|---|---|---|---|
| 01 | `PROJECT_CANON_CONTEXT` | `ACTIVE / AUTHORITATIVE` | 项目最高Canon与authority治理；继续作为最高层规则之一 |
| 02 | `PROJECT_STATE` | `UPDATED — THIS FILE` | 活状态文件；本文件取代2026-08-12版本作为最新项目状态 |
| 03 | `HWS_3.4.1` | `COMPLETE / FROZEN AUTHORITATIVE CORE` | 当前唯一正式模拟Core；92/92 tests，35/35 independent audit，full replay；ROM trajectory仍NOT_QUALIFIED |
| 04 | `FOUNDATIONAL_CANON_1814_1890_v1.0` | `COMPLETE / ACTIVE FROZEN BASELINE` | 1814—1890人工奠基正典正式主文件 |
| 05 | `FOUNDATIONAL_CANON_1890_BOUNDARY_STATE_v1.0` | `COMPLETE / ACTIVE FROZEN TECHNICAL BASELINE` | Day-0机器可审计冻结快照；Capability qualification仍NOT_QUALIFIED |
| 06 | `EUROPE_1890_CAPABILITY_PACK` | `NOT_BUILT / OPEN_BLOCKER` | 当前唯一主要campaign blocker；必须完成EP-0—EP-10并通过Release Gate |

横向规范：`HISTORICAL_PROSE_STYLE_STANDARD_v1.0 = ACTIVE BASELINE`。

辅助权威记录：`FOUNDATIONAL_CANON_EXTRACTION_ADJUDICATION_v1.0 = BASELINE COMPLETE`。

---

## 2. Canon Hierarchy

```text
Three Author-Locked Foundational Premises
        ↓
FOUNDATIONAL_CANON_EXTRACTION_ADJUDICATION_v1.0
        ↓
FOUNDATIONAL_CANON_1814_1890_v1.0
        ↓
FOUNDATIONAL_CANON_1890_BOUNDARY_STATE_v1.0
        ↓
Europe-1890 Capability Pack
        ↓
HWS 3.4.1 Day-1 Actual Realization
        ↓
Detailed Trace / Replay / Audit / Robustness
        ↓
Freeze Gate
        ↓
Canonical Timeline
```

三项基础反事实：

1. 拿破仑一世留在厄尔巴；
2. 拿破仑二世未早逝并继承厄尔巴；
3. 约阿希姆·缪拉避免1815最终覆灭，那不勒斯缪拉王朝存续。

---

## 3. Day-0 Hard Invariants

- 1890-12-31为人工Foundational Canon最终时点；
- 1891-01-01开始后续历史由HWS产生；
- 不存在现实1871型统一German Empire；
- 不存在现实1867型Austria-Hungary；
- 不存在覆盖整个意大利半岛的现实式统一萨伏依意大利；
- 法国第二帝国仍存续，拿破仑五世在位；
- 厄尔巴拿破仑二世仍在位并执行永久武装中立；
- USA与CSA并存；
- 墨西哥第二帝国存续；
- 巴西帝国已经崩溃，但1891正式共和国尚未发生；
- 1889—1890两顶王冠战争已结束，翁贝托一世已放弃西班牙王位；
- 任何1891+ legacy trajectory不得预置。

---

## 4. HWS 3.4.1 Current Qualification

`HWS 3.4.1`继续作为authoritative Core baseline。

已通过：
- 92/92 tests；
- 360-month Detailed run；
- 8,670-event full replay；
- final state/event chain一致；
- 100-year ROM numerical stress；
- 35/35 independent audit；
- clean-unpack regression；
- deterministic release rebuild。

仍未通过：
- `ROM trajectory accuracy = NOT_QUALIFIED`；
- Europe-1890 historical capability未建设；
- Canonical Freeze继续fail-closed。

因此ROM不得替代actual Detailed realization进入Canon。

---

## 5. Europe-1890 Program Status

旧`EUROPE_1890_ROADMAP`中的现实`German Empire 1890`和`Austria-Hungary 1890`默认模板已经被Foundational Canon否定。

自本状态文件起：

- 旧roadmap降格为`SUPERSEDED PLANNING ARCHIVE`；
- 新roadmap为`EUROPE_1890_ROADMAP_v2.0`；
- EP-0 Architecture & Qualification Specification由`EUROPE_1890_EP0_ARCHITECTURE_QUALIFICATION_v1.0`定义；
- 不启动EP-1大规模证据录入，直到EP-0 baseline通过静态架构验证；
- 不启动任何1891+ Canonical realization。

---

## 6. Immediate Work Queue

### Current
`EP-0 — Architecture & Qualification Specification`

### Then
`EP-1 — Historical Evidence Base`

### Followed by
EP-2 Political / Institutional Ontology  
EP-3 Diplomatic System  
EP-4 Economic / Fiscal / Industrial  
EP-5 Military Capability  
EP-6 Spatial / Operational  
EP-7 HWS 3.4.1 Integration  
EP-8 Historical Calibration / Day-0 consistency  
EP-9 Red-team & Independent Audit  
EP-10 Release Gate

---

## 7. Current Blockers / Open Evidence

主要开放字段已经由Boundary State显式冻结为UNKNOWN / OPEN_EVIDENCE：

- 厄尔巴1890精确宪制、内阁、议会、司法；
- 意大利邦联共同机关、成员、财政/外交/军权；
- 1867后德意志邦联、普鲁士、莱茵体系之间的精确authority；
- 奥地利中央—匈牙利高自治的精确authority graph；
- 西班牙1890战争后具体王位/摄政/内阁；
- 埃及、波斯尼亚、马赫迪苏丹国的精确权力/控制边界；
- Europe-wide population / fiscal / industrial / military / rail / ports / supply数据；
- 现实历史继承actor的分叉外溢验证。

这些是Capability engineering任务，不是Foundational Canon作者级缺口。

---

## 8. Archive / Superseded Materials

以下继续保存，但不得覆盖当前主线：

- 三份1918 legacy world/state/military files；
- HWS 3.1及旧1890—1918 trajectory；
- 1918-02-28旧HWS 3.0.2 freeze；
- 旧`EUROPE_1890_ROADMAP`；
- migration / takeover transitional reports；
- HWS 3.2.0—3.4.0历史版本（若有发行包，作为engineering provenance）。

---

## 9. Current Governing Decision

项目正式从“Foundational Canon construction”转入：

> **Europe-1890 Historical Capability Engineering**

当前不得进行历史延续模拟。下一可执行工程阶段为EP-1，但须以本轮完成的EP-0架构/资格基线为约束。
