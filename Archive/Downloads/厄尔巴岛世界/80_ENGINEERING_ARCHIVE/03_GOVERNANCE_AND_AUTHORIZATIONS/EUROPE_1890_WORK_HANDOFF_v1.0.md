# EUROPE_1890_WORK_HANDOFF_v1.0

**Project:** 厄尔巴岛世界  
**Target environment:** ChatGPT Work in the private account Project  
**Handoff date:** 2026-08-13  
**Entry work package:** `EP-1 — Historical Evidence Base`  
**Prerequisite:** Private-account Takeover Update Validation = PASS

---

## 1. Mission

在不改变Foundational Canon的前提下，建设并资格化Europe-1890 Capability Pack，使HWS 3.4.1最终能够在`1891-01-01 Day 1`启动正式actual realization。

当前不授权1891+ simulation。

---

## 2. Mandatory upstream authority

Work必须先读取：

1. `PROJECT_CANON_CONTEXT.md`
2. `PROJECT_STATE_2026-08-13.md`
3. `FOUNDATIONAL_CANON_EXTRACTION_ADJUDICATION_v1.0.md`
4. `FOUNDATIONAL_CANON_1814_1890_v1.0.md`
5. `FOUNDATIONAL_CANON_1890_BOUNDARY_STATE_v1.0.md`
6. `FOUNDATIONAL_CANON_1890_BOUNDARY_STATE_v1.0.json`
7. `EUROPE_1890_ROADMAP_v2.0.md`
8. `EUROPE_1890_EP0_ARCHITECTURE_QUALIFICATION_v1.0.md`
9. `EUROPE_1890_EP0_ARCHITECTURE_QUALIFICATION_v1.0.json`
10. `HWS_3.4.1_FINAL_ACCEPTANCE.json`
11. `CONTROLLED_TERMINOLOGY.md`

写作任务另读：
12. `HISTORICAL_PROSE_STYLE_STANDARD_v1.0.md`

legacy三件套只作为source/provenance，不得覆盖上述authority。

---

## 3. Work权限边界

Work可以：
- 搜索、比较和组织历史证据；
- 建source registry / claim ledger；
- 解析OPEN_EVIDENCE；
- 校准PROVISIONAL_QUANTITATIVE；
- 进行reality-inheritance review；
- 构建ontology、authority graph、treaty system、economy、military、spatial data；
- 建HWS mappings/adapters/tests；
- 做calibration和red-team；
- 生成版本化artifact与审计记录。

Work不可以：
- 修改三项基础反事实；
- 改变1890-12-31硬Canon；
- 把1891+ legacy trajectory预置进Day 0；
- 把现实German Empire / Austria-Hungary模板灌入本世界；
- 把UNKNOWN静默补成确定值；
- 自行升级HWS Core；
- 在Pack qualification前启动Canonical simulation。

如果发现硬Canon矛盾，输出`CANON ESCALATION REQUIRED`并停止相关分支，交回作者/主Chat裁决。

---

## 4. EP-1 immediate objective

不要全欧洲一次性批量收集数据。

第一阶段交付必须是EP-1 bootstrap：

### Schemas
- `source.schema.json`
- `claim.schema.json`
- `uncertainty.schema.json`
- `entity_identity.schema.json`
- `provenance.schema.json`
- `reality_inheritance_review.schema.json`

### Empty baselines
- source registry
- claim ledger
- uncertainty registry
- reality-inheritance review ledger

### Evidence acquisition plans
- `VS-1 Elba 1890 End-to-End Reference Slice`
- `VS-2 Central European Sovereignty Complex`

### Pilot ingestion
只选择少量高价值claims证明完整链条能运行：
`source → claim → evidence strength → conflict → uncertainty → model field`

在pilot通过前，不做大规模自动采集。

---

## 5. VS-1 priorities

优先证据问题：

- 1890厄尔巴王权、政府、议会、司法；
- 1868永久中立保证的精确签署方/文本；
- 1890人口候选约30,200的证据与区间；
- 矿业—港口—航运经济；
- 1889—1890动员约3,800—3,900的证据；
- 港防、岸防、巡逻力量；
- 厄尔巴与意大利邦联的法律关系。

防污染：
- 1892宪章不得倒灌；
- 1918财政/军制/企业不得倒灌；
- provisional不能直接变exact。

---

## 6. VS-2 priorities

核心对象：
`AUT / PRU / GER_CONF / RHE_SYS / FRA_2E / BAV / SAX / WUR / HAN`

优先证据问题：

- 1867《布鲁塞尔条约》后的精确territorial settlement；
- 重组德意志邦联成员与共同机关；
- 奥地利的领导权限；
- 普鲁士与邦联的关系；
- 莱茵—鲁尔政治体系的主权结构；
- 法国影响的法律/政治性质；
- 军权、铁路、关税、财政、外交权限；
- 1868佩斯安排及奥地利—匈牙利authority graph。

防污染：
- no German Empire import；
- no Austria-Hungary import；
- influence ≠ sovereignty；
- leadership ≠ ownership；
- 1891俄普合作不得倒推1890政策。

---

## 7. Evidence discipline

优先：
1. 同时代官方一手来源；
2. 同时代统计/行政出版物；
3. 档案或critical primary edition；
4. 高质量现代学术专著/论文；
5. 专业参考工具。

不得直接把：
- unsourced web summary；
- model memory；
- legacy HWS reconstructed scalar
作为qualified historical evidence。

现实历史资料只能通过reality-inheritance protocol进入。

---

## 8. Required reporting at each Work checkpoint

每个checkpoint至少报告：

- 当前EP；
- 完成的artifact；
- source count；
- claim count；
- unresolved conflict count；
- UNKNOWN count；
- provisional count；
- reality-inheritance KEEP/MODIFY/REJECT/UNKNOWN统计；
- Canon conflicts；
- qualification matrix变化；
- tests；
- blockers；
- next step。

不要只给自然语言“进展良好”。

---

## 9. Stop conditions

遇到以下任何情况必须停止相关推进：

- Canon hard-state conflict；
- 需要作者决定新的反事实；
- 需要改变Day 0；
- HWS 3.4.1接口出现真实blocking defect；
- 关键证据无法区分现实历史与本世界状态；
- schema需要破坏EP-0 contract才能继续。

---

## 10. Initial Work instruction

开始时执行：

> Read the authoritative project files listed in this handoff. Confirm the current Canon hierarchy and that EP-0 is already complete. Do not simulate 1891+. Begin EP-1 only by building the six required schemas, empty registries, and evidence-acquisition plans for VS-1 and VS-2. Run static validation on those artifacts and report all unresolved design questions before ingesting historical evidence at scale.

