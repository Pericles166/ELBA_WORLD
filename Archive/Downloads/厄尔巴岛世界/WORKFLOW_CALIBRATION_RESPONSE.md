# WORKFLOW_CALIBRATION_RESPONSE

**Project:** 厄尔巴岛世界  
**Status:** MAIN GOVERNANCE WORKFLOW CALIBRATION RESPONSE  
**Basis:** `ELBA_WORLD_MAIN_GOVERNANCE_WORKFLOW_CALIBRATION_AND_CORRECTION_DIRECTIVE_v1.0`

## 1. 十五项校准答案

### 1. 项目的最终产品是什么？
可信的开放历史：`actual history → Canonical Timeline → formal historical prose`。Audit、controller、checkpoint、qualification 是保障层，不是最终产品。

### 2. 正常一个月的长期工作流从哪里开始，到哪里结束？
`完整 continuation checkpoint → one-month official execution → sealed raw output / trace → replay + audit → historical-semantic interpretation → quantitative / authority / robustness → Freeze Gate → Canon → Canonical Timeline → formal historical prose → live project-state / registry update → next-month readiness`。

### 3. Work / hwsctl / Main Governance / Project Author 各自负责什么？
- **hwsctl**：机械控制平面；执行 preflight、one-shot run、post-run validation、evidence packaging、fail-closed。
- **Work**：执行、验证、replay、trace-link、quantitative/authority audit、robustness、包装。
- **Main Governance**：独立解释、异常 materiality、authority 裁决、Freeze / Canon 治理、Canonical Timeline 与史学产品治理。
- **Project Author**：只处理真正不可替代的作者选择，以及必须由本人/本机完成的动作。

### 4. Project Author 是否应该审批每一个 archive checkpoint？
不应该。只要不改变世界、Canon、Core、realization 或根本方法论，常规 archive/current-state acceptance 属于可委托的 Main Governance 行政治理。

### 5. Windows execution platform 和 hwsctl qualification 后是否每月重做 qualification？
不应该。采用 `PERSISTENT QUALIFIED INFRASTRUCTURE + PER-RUN IDENTITY/PREFLIGHT`。只有 material dependency change、integrity break、regression、semantic divergence 或明确治理要求才 requalify。

### 6. 每个月是否必须新增一次 Project Author official continuation authorization？
不应机械要求。每个 official batch 必须有明确 scope authority 与 hard stop；在 standing delegation 内，routine 单月 run authority 可由 Main Governance 签发。只有真正作者事项升级 Project Author。

### 7. 什么情况才必须打断 Project Author？
仅三类：
1. 必须本人/本机完成的不可替代操作；
2. 真正不可替代的 world / Canon / authorial structure / historical interpretation choice；
3. 会改变 HWS Core、official realization、seed/draw/model-form、Foundational Canon 或重大治理宪制的决定。
多个开放项必须聚合成 `ONE AUTHOR DOCKET`。

### 8. 技术 warning / anomaly 是否自动升级作者？
否。Work + Main Governance 先分类、判断 materiality、做 replay / semantic audit，并判断是否 release-blocking。只有既有规则无法裁决、会改变历史含义或模型资格的事项才升级作者。

### 9. hwsctl 的成功标准是什么？
把长期重复机械工作压缩成少量稳定入口，而不是产生更多 audit 文件。理想作者体验：每个正式月最多一次明确的本机执行动作；无连续 PowerShell/Python/上传循环。

### 10. 大型 PROJECT_STATE_CHECKPOINT 应多久建立一次？
只在 major boundary：重大 Canon / Freeze 边界、Core / Capability / platform / controller material change、迁移/灾备 handoff、长阶段开始或结束。正常月度 run 不复制 60–70MB 项目。

### 11. actual output、Canon、Canonical Timeline、historical prose 有什么区别？
- **actual output**：正式 realization 的真实机器结果；
- **Canon**：经 qualification / Freeze 获得世界事实资格的范围；
- **Canonical Timeline**：面向历史记录的正式事实层；
- **historical prose**：依据 Canonical Timeline 与 qualified evidence 写成的人类历史叙事。
正式世界史正文不得混入 HWS / robustness / fail-closed / controller / workflow 自我说明。

### 12. 如果某个月非常平静，应该怎么办？
接受它平静。不制造事件、不 reroll、不把 proposal / perception / ledger 当成“历史新闻”。史学文本可以短，但必须像历史，而不是审计报告。

### 13. 当前系统架构是否应止于 Canon Governance Layer？
不应。必须增加 `Historical Product / Historiography Layer`：
`Freeze / Canon → Canonical Timeline → Historical Prose under HISTORICAL_PROSE_STYLE_STANDARD → monthly / annual synthesis`。

### 14. 旧 checkpoint 写 January Canon = NOT_GRANTED，但之后已有正式 Canon decision，怎么办？
不改写旧 checkpoint。它保留为当时真实 snapshot；live authority 使用后来的 hash-bound Canon decision / overlay；registry 在 current-status scope 标记旧 checkpoint 已被后续 authority supersede。不得因读取旧 checkpoint 回滚现状。

### 15. 正常情况下作者每个月应该看到什么？
默认只看三类人类产品：
1. 这个月发生了什么；
2. 哪些进入 Canon、哪些被排除或保留不确定；
3. 正式历史写出来是什么样。
SHA、manifest、event-chain、controller evidence 完整保存在后台。

## 2. 对错自评

**当前理解：15/15 已校准。**

此前实际工作方法存在以下明确错误：
- **WF-001 产品链截断**：我把流程停在 Freeze / Canon decision，没有把 Canonical Timeline 与正式史学产品当作必达终点。
- **WF-002 作者 gate 膨胀**：我把 checkpoint acceptance、continuation qualification、月度 authorization 等连续抛给作者。
- **WF-003 qualification 语义膨胀风险**：我一度把“进入新月份”处理得过于接近“重新 qualification”。
- **WF-004 缺少长期月度 SOP**：虽然做了很多 gate，却没有把正常月度生产链收敛成稳定的六阶段循环。
- **WF-005 史学产品地位不足**：正式历史文本被工程材料挤到下游，甚至最初混入 HWS、workflow 与治理自我说明。

这些不是 January simulation / audit 本身的缺陷，而是 Main Governance 的 workflow / ergonomics / product architecture 缺陷。

## 3. January 当前 Canon 一致性结论

`LOCAL_READY_v1.0` 中的 `January Canon = NOT_GRANTED`、`Canonical Freeze = DISABLED` 是其生成时真实 snapshot，保留不改。

此后已经存在正式、hash-bound decision：

- **Artifact:** `ELBA_WORLD_JANUARY_1891_FREEZE_GATE_PROJECT_AUTHOR_DECISION_v1.0.json`
- **Status:** `FINAL_PROJECT_AUTHOR_MAIN_GOVERNANCE_DECISION`
- **Decision:** `ACCEPT_WITH_SCOPED_CANON_FREEZE`
- **Scope:** January 1891 的 qualified actual-history scope 冻结至 `1891-01-31T24:00:00`；保留明确 semantic/narrative exclusions；不授权 February。
- **SHA-256:** `9ad9974ca468be4a262cf7a9dc8ce0cffbdb42935e5563429cd914a735dbb859`

因此 January Canon 不是 prose 文件自授；live state 必须采用该 formal decision。

## 4. 一次性 Standing Delegation 草案（供作者一次性决定）

### `ELBA_WORLD_MAIN_GOVERNANCE_STANDING_DELEGATION_v1.0`
**Status:** `DRAFT_FOR_PROJECT_AUTHOR_DECISION`

若接受，Project Author standing-delegates Main Governance 在既有冻结宪制内自主执行：
- 接受常规 technical / archival checkpoint；
- 在 frozen qualified infrastructure 上签发单月 scoped run authority；
- 审核 Work evidence；
- 处理 non-material anomaly；
- 生成 Freeze candidate；
- 在**无开放 authorial choice、无 material anomaly、无 Core/realization change**时执行 routine scoped Canon freeze；
- 生成 Canonical Timeline 与正式史学正文；
- 更新轻量 live-state / registry；
- 为下一月生成 scoped authority，但不得自动执行 future run。

必须升级 Project Author：
- Foundational Canon / authorial world structure；
- HWS Core / official realization / seed / model-form material change；
- unresolved material historical ambiguity；
- major Canon interpretation choice；
- reroll / replacement proposal；
- project constitution / delegation scope change；
- 必须本人执行的外部动作。

如果作者不愿委托 routine Canon freeze，则只保留“Canon freeze”作为单一月度 author gate；其余技术/档案 gate 仍不得转嫁给作者。

**本草案尚未因生成而生效。**

## 5. 长期方法论

> HWS 和治理系统的任务，是让历史可信、可追溯、不可作弊；它们不是项目最终产品。长期工作流必须把工程复杂性压到后台，把经过认证的历史、Canonical Timeline 和高质量史学文本送到作者面前。作者只应被真正不可替代的作者选择或必须亲自执行的操作打断。
