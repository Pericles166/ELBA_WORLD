# FOUNDATIONAL_CANON_1890_BOUNDARY_STATE_v1.0

**项目：** 厄尔巴岛世界  
**文件性质：** Authoritative Day-0 Boundary State / Foundational Canon 技术冻结快照  
**版本：** 1.0  
**状态：** `ACTIVE / FROZEN TECHNICAL BASELINE`  
**Capability qualification：** `NOT_QUALIFIED`  
**状态时点：** `1890-12-31 23:59:59`（Day 0）  
**HWS Day 1：** `1891-01-01 00:00:00`  
**建立日期：** 2026-08-13  
**直接上游：**
- `FOUNDATIONAL_CANON_1814_1890_v1.0`
- `FOUNDATIONAL_CANON_EXTRACTION_ADJUDICATION_v1.0`

**下游：** Europe-1890 Capability Pack  
**当前HWS Core：** HWS 3.4.1  
**Canonical Freeze Gate：** `DISABLED_PENDING_EUROPE_1890_CAPABILITY_PACK`

---

# 0. 文件地位与“完整”的含义

本文件是1814—1890 Foundational Canon的**技术性Day-0冻结快照**。它把已经冻结的历史事实编译为可供后续历史能力工程使用的状态结构。

本文件的“完整”指：

1. 状态模型覆盖 actor、person、office、institution、authority、territory、treaty/commitment、diplomatic relation、military、demographic/economic、uncertainty、provenance 和 negative constraints；
2. 所有当前已经获得Canon资格的1890状态均有明确落点；
3. 所有当前材料不足的必要字段均被显式保留为UNKNOWN / OPEN_EVIDENCE，而不是被省略或虚构；
4. 所有现实历史继承项均须标记是否已完成分叉外溢验证；
5. 所有1891-01-01以后旧worldline内容均被排除。

因此，本文件可以是**完整的冻结点状态文件**，但仍然不是一个已经完成数据校准和HWS adapter qualification的 Europe-1890 Capability Pack。结构完整不等于历史能力已经qualified。

---

# 1. Authority 与优先级

状态来源优先级：

1. `AUTHOR_LOCKED`
2. `FOUNDATIONAL_CANON_1814_1890_v1.0`
3. `FOUNDATIONAL_CANON_EXTRACTION_ADJUDICATION_v1.0`
4. 1814—1890范围内的legacy worldline / 国家 / 军事文件，仅在与1—3不冲突时提供provenance与候选数据
5. 现实历史继承资料，仅适用于未发生明确分叉、且经过分叉外溢验证的字段

以下材料没有覆盖本文件的authority：

- 旧HWS 3.0.2 / 3.1的1891—1918 trajectory；
- 1918-02-28旧冻结状态；
- 1892以后厄尔巴宪制与军制；
- 现实1890的German Empire / Austria-Hungary默认模板；
- 任何bootstrap、benchmark、smoke、ROM representative或非Canonical realization。

---

# 2. 状态标签

| 标签 | 含义 |
|---|---|
| `AUTHOR_LOCKED` | 作者直接确认，不能由Capability Pack修改 |
| `FROZEN_CANON` | 1814—1890正式硬Canon |
| `FROZEN_HISTORICAL_ANCHOR` | 分叉起点或稳定物理/历史锚点 |
| `PROVISIONAL_QUANTITATIVE` | 有价值的旧重建数值，必须后续校准 |
| `OPEN_EVIDENCE` | 必要字段，但现有材料不足 |
| `REALITY_INHERITANCE_PENDING_VALIDATION` | 可从现实史候选继承，但尚未完成分叉外溢验证 |
| `INTERPRETIVE_ONLY` | 解释，不作为state事实 |
| `EXCLUDED_POST_1890_LEGACY` | Day 1以后旧世界线内容 |
| `INVALID_TEMPLATE` | 与Foundational Canon冲突的现实历史模板 |

---

# 3. Snapshot Header

```yaml
snapshot_id: ELBA_WORLD_DAY0_1890_12_31_V1
snapshot_time: "1890-12-31T23:59:59"
day_index: 0
next_day_time: "1891-01-01T00:00:00"
next_day_index: 1
historical_generation_authority_after_snapshot: HWS
hws_core_baseline: HWS_3.4.1
canonical_freeze_gate: DISABLED_PENDING_EUROPE_1890_CAPABILITY_PACK
rom_trajectory_accuracy: NOT_QUALIFIED
boundary_state_capability_qualification: NOT_QUALIFIED
foundational_canon_status: ACTIVE_FROZEN_BASELINE
```

---

# 4. World-System Invariants

以下约束在任何下游数据集、ontology、adapter或realization中均不得被违反：

| ID | Day-0 invariant | 状态 |
|---|---|---|
| INV-001 | 1890-12-31是人工Foundational Canon最终时点 | `AUTHOR_LOCKED` |
| INV-002 | 1891-01-01开始后续历史由HWS产生 | `AUTHOR_LOCKED` |
| INV-003 | 不存在现实1871型统一German Empire | `FROZEN_CANON` |
| INV-004 | 不存在现实1867型Austria-Hungary | `FROZEN_CANON` |
| INV-005 | 不存在覆盖整个意大利半岛的现实式统一萨伏依意大利国家 | `FROZEN_CANON` |
| INV-006 | 法国第二帝国仍存续，拿破仑五世在位 | `FROZEN_CANON` |
| INV-007 | 厄尔巴拿破仑二世仍在位 | `FROZEN_CANON` |
| INV-008 | USA与CSA并存 | `FROZEN_CANON` |
| INV-009 | 墨西哥第二帝国存续 | `FROZEN_CANON` |
| INV-010 | 巴西帝国已经崩溃，但正式“巴西合众国”尚未于1891建立 | `FROZEN_CANON` |
| INV-011 | 两顶王冠战争已经结束，翁贝托一世已放弃西班牙王位 | `FROZEN_CANON` |
| INV-012 | 任何1891+旧worldline事件不得预置为Day-0承诺、计划或未来事实 | `AUTHOR_LOCKED` |

---

# 5. Actor Registry

## 5.1 Canon-divergent sovereign / quasi-sovereign actors

| Actor ID | 名称 / 工作名 | 类型 | Day-0状态 | 关键约束 |
|---|---|---|---|---|
| `ELB` | 厄尔巴王国 | sovereign_microstate | `FROZEN_CANON` | 拿破仑二世在位；永久武装中立；厄尔巴本岛主权；无外国永久驻军/基地 |
| `FRA_2E` | 法兰西第二帝国 | great_power_empire | `FROZEN_CANON` | 拿破仑五世在位；1870现实式崩溃未发生 |
| `PRU` | 普鲁士王国 | sovereign_kingdom | `FROZEN_CANON` | 1867战败；无西里西亚、无莱茵—鲁尔；失去统一德国主导权 |
| `AUT` | 奥地利帝国 | composite_empire | `FROZEN_CANON` | 1868佩斯安排；不是Austria-Hungary；维也纳中央权力较现实二元制更强 |
| `GER_CONF` | 1867后重组德意志邦联体系 | confederal_system | `FROZEN_CANON` | 奥地利主导；精确机构与成员权属待证据化 |
| `RHE_SYS` | 莱茵—鲁尔政治体系 | sovereign_or_confederal_system_unknown | `FROZEN_CANON` | 脱离普鲁士；法国强烈影响；法国未直接吞并 |
| `BAV` | 巴伐利亚 | member_state | `FROZEN_CANON` | 继续存在；处于奥地利主导德意志体系 |
| `SAX` | 萨克森 | member_state | `FROZEN_CANON` | 继续存在；处于奥地利主导德意志体系 |
| `WUR` | 符腾堡 | member_state | `FROZEN_CANON` | 继续存在；处于奥地利主导德意志体系 |
| `HAN` | 汉诺威 | member_state | `FROZEN_CANON` | 继续存在；处于奥地利主导德意志体系 |
| `ITA_CONF` | 意大利邦联 | confederal_system | `FROZEN_CANON` | 1861形成；非统一意大利国家 |
| `SAV_ITA` | 萨伏依北中部意大利国家 | sovereign_member_state | `FROZEN_CANON` | 翁贝托一世保有其意大利王位；1890已放弃西班牙王位 |
| `MUR_SOUTH` | 缪拉那不勒斯—西西里国家 | sovereign_member_state | `FROZEN_CANON` | 缪拉王朝存续；1848后进一步宪政化 |
| `PAP` | 教皇国 | sovereign_member_state | `FROZEN_CANON` | 1861后继续存在于意大利多国体系 |
| `ESP` | 西班牙王国 | sovereign_kingdom | `FROZEN_CANON` | 两顶王冠联合已解除；1890末具体新君主/摄政未知 |
| `USA` | 美利坚合众国 | sovereign_republic | `FROZEN_CANON` | 首都费城；失去南方和密西西比河下游；华盛顿州不属USA |
| `CSA` | 美利坚联盟国 | sovereign_republic | `FROZEN_CANON` | 1863后独立；首都里士满 |
| `MEX_EMP` | 墨西哥第二帝国 | sovereign_empire | `FROZEN_CANON` | 马克西米连王朝存续并已显著本土化 |
| `BRA_TRANS` | 巴西共和过渡政权 | transitional_state | `FROZEN_CANON` | 帝制已终结；1890东北叛乱临时妥协；正式“巴西合众国”尚未建立 |
| `EGY` | 埃及 | subordinated_polity | `FROZEN_CANON` | 英法实质控制财政与军事政治；精确法理权限待证据化 |
| `MAH_SDN` | 马赫迪苏丹国 | sovereign_or_de_facto_state | `FROZEN_CANON` | 1885建立，定都恩图曼 |
| `BIH_PROT` | 波斯尼亚保护体制 | protectorate_structure | `FROZEN_CANON` | 奥地利保护；奥斯曼保留形式宗主权 |

## 5.2 Reality-inheritance actors requiring divergence validation

下列政治实体在Foundational Canon中没有被取消，但本文件**不填入其现实1890完整状态**，因为必须先检查分叉外溢：

| Actor ID | 实体 | 状态 |
|---|---|---|
| `GBR` | 大不列颠及爱尔兰联合王国 / 大英帝国 | `REALITY_INHERITANCE_PENDING_VALIDATION` |
| `RUS` | 俄罗斯帝国 | `REALITY_INHERITANCE_PENDING_VALIDATION` |
| `OTT` | 奥斯曼帝国 | `REALITY_INHERITANCE_PENDING_VALIDATION`；其巴尔干、埃及、波斯尼亚关系已发生Canon分叉 |
| `SRB` | 塞尔维亚 | `REALITY_INHERITANCE_PENDING_VALIDATION`；1878地位已Canon化 |
| `ROU` | 罗马尼亚 | `REALITY_INHERITANCE_PENDING_VALIDATION`；1878地位已Canon化 |
| `BEL` | 比利时 | `REALITY_INHERITANCE_PENDING_VALIDATION` |
| `NLD` | 荷兰 | `REALITY_INHERITANCE_PENDING_VALIDATION` |
| `CHE` | 瑞士 | `REALITY_INHERITANCE_PENDING_VALIDATION` |
| `PRT` | 葡萄牙 | `REALITY_INHERITANCE_PENDING_VALIDATION` |
| `ARG` | 阿根廷 | `REALITY_INHERITANCE_PENDING_VALIDATION`；已卷入1889—1890巴西危机 |
| `GBR_CAN` | 英属加拿大 | `REALITY_INHERITANCE_PENDING_VALIDATION`；明确获得华盛顿州 |

这些actor的存在可以作为1890世界背景，但领导人、机构、人口、财政、军事和殖民数据必须在Capability Pack Evidence Base中重新验证。

---

# 6. Person / Office Registry

只登记当前资料已经足以锁定的Day-0人物；其余职位保持UNKNOWN。

| Person ID | 人物 | Day-0 Office | Actor | 状态 |
|---|---|---|---|---|
| `P_ELB_NAP2` | 拿破仑二世 | King of Elba / 厄尔巴国王 | `ELB` | `FROZEN_CANON` |
| `P_FRA_NAP5` | 拿破仑五世（维克多·波拿巴） | Emperor of the French / 法国皇帝 | `FRA_2E` | `FROZEN_CANON` |
| `P_SAV_UMB1` | 翁贝托一世 | 萨伏依北中部意大利国家君主；已不再兼任西班牙国王 | `SAV_ITA` | `FROZEN_CANON` |
| `P_MEX_MAX1` | 马克西米连一世 | 墨西哥皇帝 | `MEX_EMP` | `FROZEN_CANON` |
| `P_BRA_FONSECA` | 丰塞卡元帅 | 巴西共和过渡政权核心领导人 | `BRA_TRANS` | `FROZEN_CANON` |
| `P_ESP_HEAD_1890` | UNKNOWN | 西班牙王冠持有人 / 摄政安排 | `ESP` | `OPEN_EVIDENCE` |
| `P_ELB_PM_1890` | UNKNOWN | 厄尔巴政府首脑/首席部长 | `ELB` | `OPEN_EVIDENCE` |
| `P_PRU_HEAD_1890` | UNKNOWN_IN_CURRENT_CANON_SOURCESET | 普鲁士国王 | `PRU` | `REALITY_INHERITANCE_PENDING_VALIDATION` |
| `P_AUT_HEAD_1890` | UNKNOWN_IN_CURRENT_CANON_SOURCESET | 奥地利皇帝 | `AUT` | `REALITY_INHERITANCE_PENDING_VALIDATION` |
| `P_RUS_HEAD_1890` | UNKNOWN_IN_CURRENT_CANON_SOURCESET | 俄罗斯皇帝 | `RUS` | `REALITY_INHERITANCE_PENDING_VALIDATION` |
| `P_GBR_HEAD_1890` | UNKNOWN_IN_CURRENT_CANON_SOURCESET | 英国国家元首 | `GBR` | `REALITY_INHERITANCE_PENDING_VALIDATION` |
| `P_OTT_HEAD_1890` | UNKNOWN_IN_CURRENT_CANON_SOURCESET | 奥斯曼君主 | `OTT` | `REALITY_INHERITANCE_PENDING_VALIDATION` |

这里的UNKNOWN不是历史无知声明，而是**当前Foundational Canon source set尚未完成该字段的分叉外溢验证**。Capability Pack不得用模型记忆静默填充。

---

# 7. Institution Registry

## 7.1 厄尔巴

| Institution ID | 机构 | Day-0状态 |
|---|---|---|
| `ELB_CROWN` | 厄尔巴王室 / 王权 | `FROZEN_CANON`：拿破仑二世在位 |
| `ELB_GOV` | 国家行政机构 | `FROZEN_CANON`存在；1890具体内阁结构`OPEN_EVIDENCE` |
| `ELB_PARL` | 议会/代表机关 | pre-1892制度存在性具有强连续性线索；具体院制、席次、权限`OPEN_EVIDENCE` |
| `ELB_ARMY` | 皇家陆上武装 | `FROZEN_CANON`：国家化武装中立军 |
| `ELB_COASTAL_DEF` | 要塞/岸防体系 | `FROZEN_CANON`：港口和海岸防御存在 |
| `ELB_MARITIME` | 小型海上巡逻/港防力量 | `FROZEN_CANON`定性；1890舰艇序列`OPEN_EVIDENCE` |
| `ELB_LOCAL_ADMIN` | 市镇/地方行政 | `OPEN_EVIDENCE`具体结构 |

**禁止：** 把1892年后的成熟责任内阁、部长副署和后期议会规则倒灌进1890。

## 7.2 德意志体系

| Institution ID | 机构 | Day-0状态 |
|---|---|---|
| `GER_CONF_COMMON` | 重组德意志邦联共同机关 | `OPEN_EVIDENCE` |
| `PRU_GOV` | 普鲁士王国政府 | `FROZEN_CANON`存在；精确1890机构待验证 |
| `RHE_COMMON` | 莱茵政治体系共同机关 | `OPEN_EVIDENCE` |
| `AUT_GER_LEAD` | 奥地利对重组德意志体系的主导机制 | `FROZEN_CANON`存在；法律结构`OPEN_EVIDENCE` |

**INVALID_TEMPLATE：** Kaiser / Reichskanzler / Reichstag / Bundesrat 的现实1871帝国组合不得作为整个德意志地区的默认机构。

## 7.3 意大利体系

| Institution ID | 机构 | Day-0状态 |
|---|---|---|
| `ITA_CONF_COMMON` | 意大利邦联共同机关 | `OPEN_EVIDENCE` |
| `SAV_GOV` | 萨伏依北中部国家政府 | `FROZEN_CANON`存在；精确结构待验证 |
| `MUR_GOV` | 缪拉南意大利政府 | `FROZEN_CANON`存在且1848后宪政化；精确1890结构待验证 |
| `PAP_GOV` | 教皇国政权机构 | `FROZEN_CANON`存在；精确1890结构待验证 |
| `ELB_ITA_LINK` | 厄尔巴与意大利邦联的特殊关联机制 | `OPEN_EVIDENCE` |

---

# 8. Authority Graph — 当前可冻结边界

本文件只冻结已经有依据的**权限边界**，不虚构机构内部完整图。

## 8.1 厄尔巴

```text
ELB sovereignty
├─ Head of State: Napoleon II [FROZEN]
├─ Territorial jurisdiction: Elba Island [FROZEN]
├─ Neutrality enforcement responsibility: domestic institutions [FROZEN]
├─ Armed self-defense right: retained [FROZEN]
├─ Foreign permanent garrison/base: prohibited [FROZEN]
├─ Expeditionary-war mandate: absent as standing national doctrine [FROZEN]
└─ Internal allocation of Crown / ministers / parliament / courts: OPEN_EVIDENCE
```

## 8.2 德意志

```text
PRU [sovereign kingdom]
  └─ DOES NOT possess: Silesia; Rhine-Ruhr; imperial authority over a unified Germany

AUT
  ├─ sovereign empire
  ├─ controls Silesia
  └─ leads reorganized German confederal system

GER_CONF
  └─ common authority distribution: OPEN_EVIDENCE

RHE_SYS
  ├─ outside Prussian sovereignty
  ├─ under strong French influence
  └─ exact sovereignty/common institutions: OPEN_EVIDENCE

FRA_2E
  └─ strong influence over RHE_SYS; no direct annexation of Cologne/Essen/Aachen [FROZEN]
```

## 8.3 意大利

```text
ITA_CONF
├─ SAV_ITA
├─ MUR_SOUTH
├─ PAP
├─ ELB [special neutral association]
└─ exact common powers: OPEN_EVIDENCE
```

## 8.4 奥地利—匈牙利关系

```text
AUT imperial center
├─ stronger central authority than historical 1867 dualism [FROZEN]
├─ Hungary: high autonomy [FROZEN]
└─ exact fiscal / military / foreign / legislative allocation: OPEN_EVIDENCE
```

## 8.5 波斯尼亚

```text
BIH_PROT
├─ protective/control relation -> AUT [FROZEN]
└─ formal suzerainty -> OTT [FROZEN]
exact administrative/military/fiscal authority = OPEN_EVIDENCE
```

## 8.6 埃及

```text
EGY
├─ substantial fiscal-political-military control -> GBR + FRA [FROZEN]
└─ exact legal sovereignty / Ottoman residual rights / Anglo-French allocation = OPEN_EVIDENCE
```

---

# 9. Territorial Graph

## 9.1 Hard territorial edges

| Edge ID | Controller / sovereign | Territory | Relation | 状态 |
|---|---|---|---|---|
| `T-ELB-01` | `ELB` | Elba Island | sovereign territory | `FROZEN_CANON` |
| `T-ELB-02` | NOT `ELB` | Pianosa | excluded from 1890 Elban sovereignty | `FROZEN_CANON` |
| `T-ELB-03` | NOT `ELB` | Montecristo | excluded from 1890 Elban sovereignty | `FROZEN_CANON` |
| `T-ELB-04` | NOT `ELB` | Capraia | excluded from 1890 Elban sovereignty | `FROZEN_CANON` |
| `T-AUT-01` | `AUT` | Silesia | transferred after 1867 | `FROZEN_CANON` |
| `T-PRU-01` | NOT `PRU` | Silesia | excluded from Prussian sovereignty | `FROZEN_CANON` |
| `T-PRU-02` | NOT `PRU` | Rhine-Ruhr | excluded from Prussian sovereignty | `FROZEN_CANON` |
| `T-RHE-01` | `RHE_SYS` | Rhine-Ruhr political region | political control / sovereignty exact form unknown | `FROZEN_CANON` + `OPEN_EVIDENCE` |
| `T-FRA-01` | NOT `FRA_2E` | Cologne/Essen/Aachen direct sovereignty | direct annexation prohibited by Canon | `FROZEN_CANON` |
| `T-USA-01` | `GBR_CAN` | Washington State / Washington territory in legacy wording | transferred after 1863 | `FROZEN_CANON` |
| `T-USA-02` | NOT `USA` | CSA constituent South | independent CSA sovereignty | `FROZEN_CANON` |
| `T-BIH-01` | `AUT` protective control + `OTT` formal suzerainty | Bosnia | layered authority | `FROZEN_CANON` |

## 9.2 Map topology requiring validation

- USA/CSA的完整州级边界必须从legacy map descriptions重新编码并拓扑检查；
- Washington State / territory的1890法律称谓与边界需Evidence Base确认；
- Rhine-Ruhr体系的精确外缘需重新建图；
- 1867后普鲁士、汉诺威及中德各邦精确边界需验证；
- 意大利邦联成员国及边界需建立1890 GIS/topology；
- 马赫迪苏丹国实际控制线需建立区间/contested map；
- 巴西东北1889—1890叛乱的控制线在Day 0只允许表示为“临时妥协后的不确定控制”，不得引用1891+旧内战结果。

---

# 10. Treaty / Guarantee / Commitment Registry

| Treaty ID | 年份 | 工作名 | 相关actor | Day-0有效内容 | 状态 |
|---|---:|---|---|---|---|
| `TR-1814-FONT` | 1814 | 《枫丹白露条约》厄尔巴安排 | ELB / European powers | 厄尔巴主权安排构成建国法律起点 | `FROZEN_HISTORICAL_ANCHOR` |
| `TR-1861-ITA` | 1861 | 意大利邦联成立安排 | ITA_CONF members | 多国邦联形成；厄尔巴特殊中立关联 | `FROZEN_CANON`; exact articles `OPEN_EVIDENCE` |
| `TR-1863-NA` | 1863 | 北美停战/和平安排 | USA / CSA / GBR / FRA | USA接受谈判；CSA独立；战后边界改变 | `FROZEN_CANON`; treaty name/articles `OPEN_EVIDENCE` |
| `TR-1867-BRU` | 1867 | 《布鲁塞尔条约》 | PRU / AUT / FRA / German actors | 普鲁士战败后的德意志重构；西里西亚转奥；莱茵脱普 | `FROZEN_CANON` |
| `TR-1868-PEST` | 1868 | 佩斯宪政安排 | AUT / Hungary | 匈牙利高自治；无现实二元制 | `FROZEN_CANON`; exact authority articles `OPEN_EVIDENCE` |
| `TR-1868-PORTO` | 1868 ca. | 波尔图费拉约永久中立保证 | ELB / guarantor powers unknown in exact list | 不吞并；无外国永久驻军/基地；保留自主防务；厄尔巴自执中立 | `FROZEN_CANON`; exact signatories/text `OPEN_EVIDENCE` |
| `TR-1878-BER` | 1878 | 柏林安排 | major powers / Balkan actors | Serbia/Romania status; Bosnia Austrian protection/Ottoman formal suzerainty | `FROZEN_CANON` |
| `TR-1890-CROWNS` | 1890 | 两顶王冠战争结束安排 | FRA / SAV_ITA / ESP | 翁贝托放弃西班牙王位；王冠联合结束 | `FROZEN_CANON`; treaty name/articles `OPEN_EVIDENCE` |
| `TR-1890-BRA` | 1890 | 巴西共和政府—累西腓同盟临时妥协 | BRA_TRANS / Recife forces | 第一阶段冲突暂时结束、形式归顺 | `FROZEN_CANON`; exact terms `OPEN_EVIDENCE` |

## 10.1 Explicitly absent on Day 0

以下承诺**不存在于Day 0**：

- 1891柯尼斯堡俄普防御合作；
- 1893法奥防御协定；
- 1902英国—萨伏依意大利海军谅解；
- 任何由旧1914—1918大战结果倒推的联盟义务。

---

# 11. Diplomatic / Strategic Relation Registry

| Relation ID | A | B / system | 状态 |
|---|---|---|---|
| `REL-EUR-PV` | France | Austria | 1867以后共同构成巴黎—维也纳大陆均势核心；不是1893正式法奥协定的预置 |
| `REL-FRA-RHE` | France | Rhine system | strong influence, no direct annexation |
| `REL-AUT-GER` | Austria | reorganized German system | leading role |
| `REL-PRU-REV` | Prussia | 1867 settlement | loss of dominance is hard state; specific 1890 revisionist policy intensity `OPEN_EVIDENCE` |
| `REL-ELB-ALL` | Elba | belligerent great powers | permanent armed neutrality; equal port restrictions |
| `REL-ELB-FRA` | Elba | France | independent sovereign Bonapartist polities; no French throne claim as Elban state policy |
| `REL-EGY-GBR` | Egypt | Britain | substantial control |
| `REL-EGY-FRA` | Egypt | France | substantial control |
| `REL-BIH-AUT` | Bosnia | Austria | protector/control relation |
| `REL-BIH-OTT` | Bosnia | Ottoman Empire | formal suzerainty |
| `REL-BRA-REC-FRA` | Recife bloc | France | external support during 1889—1890 crisis |
| `REL-BRA-REC-CSA` | Recife bloc | CSA | external support |
| `REL-BRA-GOV-GBR` | Brazilian republican government | Britain | external support |
| `REL-BRA-GOV-ARG` | Brazilian republican government | Argentina | external support |

任何“英国已形成反法奥集团”“俄罗斯已与普鲁士结盟”等描述均属于1891+旧trajectory，不得进入Day 0。

---

# 12. Elba State Detail

## 12.1 Identity

```yaml
actor_id: ELB
state_name: Kingdom of Elba
regime_family: hereditary_Bonapartist_monarchy
head_of_state: Napoleon_II
sovereignty: full
territorial_core: Elba_Island
foreign_policy_doctrine: permanent_armed_neutrality
foreign_permanent_bases: prohibited
foreign_permanent_garrisons: prohibited
french_throne_restoration_as_state_goal: false
italian_confederation_relation: special_neutral_association
```

`regime_family`仅描述王朝国家形态；1890精确宪法分权不得从1892以后制度反推。

## 12.2 Territory and geography

- 主权核心：厄尔巴本岛；
- Pianosa、Montecristo、Capraia不属1890厄尔巴主权；
- 波尔图费拉约是国家最重要港口和军政中心；
- Porto Longone / Porto Azzurro方向为东部关键港防区；
- Falcone、Stella、Linguella、San Giacomo、Focardo等历史工事构成长期岸防遗产；
- 岛屿面积、海岸线、道路、矿山和港湾的精确GIS数据进入Capability Pack前须做现实地理继承验证。

## 12.3 Population and society

| 字段 | Day-0值 | 状态 |
|---|---:|---|
| 常住人口 | ~30,200 | `PROVISIONAL_QUANTITATIVE` |
| 文化主体 | 托斯卡纳—厄尔巴意大利文化人口 | `FROZEN_CANON` qualitative |
| 法国文化影响 | 王室、军事礼仪、外交和部分精英层长期存在 | `FROZEN_CANON` qualitative |
| 1890语言比例 | UNKNOWN | `OPEN_EVIDENCE` |
| 年龄结构 | UNKNOWN | `OPEN_EVIDENCE` |
| 外国居民比例 | UNKNOWN | `OPEN_EVIDENCE` |

30,200只能作为强候选，不得在EP-4校准前视为人口普查式精确真值。

## 12.4 Economy

硬Canon只冻结以下结构：

- 小型开放经济；
- 矿业—港口—航运为核心；
- 铁矿是关键产业；
- 岛内缺煤且大型淡水资源有限；
- 不应存在与地理资源条件不相称的完整大型重型钢铁工业。

以下均为`OPEN_EVIDENCE`：

- 1890铁矿产量；
- GDP / national income；
- 财政收入与支出；
- 海关收入；
- 矿权制度的1890精确法律文本；
- 银行体系；
- 货币制度与金银平价的1890具体机制；
- 企业名录和就业人数；
- 贸易伙伴与贸易量。

1918企业表和1918财政值不得倒推。

## 12.5 Military

硬Canon：

- 国家化、王朝化的武装中立军；
- 任务：领土防御、港口/海岸控制、王室与宪制机关安全、中立法执行；
- 无大国式远征军目标；
- 无足以改变西地中海均势的大型海军；
- 保留Bataillon Napoléon、Drouot炮兵、Larabit工兵、波兰骑兵/王室传统等历史谱系；
- 1889—1890实施十九世纪最大规模之一的中立动员；
- 拒绝法国把波尔图费拉约作为进攻意大利基地；
- 港口限制交战舰艇停留、补给和招募活动。

候选数值：

| 字段 | 候选值 | 状态 |
|---|---:|---|
| 1889—1890进入现役/轮换警戒规模 | ~3,800—3,900 | `PROVISIONAL_QUANTITATIVE` |
| 1866—1867总动员 | ~3,100 | `PROVISIONAL_QUANTITATIVE` |
| 1816常备军 | ~954 | `PROVISIONAL_QUANTITATIVE` |

1890具体常备军人数、单位人数、制式步枪、炮位、舰艇序列、弹药、预备役制度、指挥链均为`OPEN_EVIDENCE`。1900—1914装备不得倒灌。

## 12.6 Political institutions

硬状态：

- 王朝国家连续存在；
- 拿破仑二世仍在位；
- 国家行政与代表/宪制机关存在；
- 1868以后军队和中立执行受国家法律/制度约束。

未知：

- 1890宪法文本；
- 王权与内阁权限；
- 首相/首席部长；
- 议会院制、席次和选举权；
- 预算权；
- 条约批准程序；
- 法院体系；
- 地方自治权限。

这些字段将成为Europe-1890 EP-2的高优先级任务。

---

# 13. Major European System State

## 13.1 France

```yaml
actor: FRA_2E
regime: Second_Empire
head_of_state: Napoleon_V
great_power_status: true
1870_historical_collapse_occurred: false
direct_annexation_of_rhine_industrial_core: false
paris_vienna_order_role: core_pole
```

精确1890法国宪制、政府首脑、议会、财政、军队、殖民地与工业数据：`REALITY_INHERITANCE_PENDING_VALIDATION`或`OPEN_EVIDENCE`，不得直接复制现实第三共和国1890模板。

## 13.2 Prussia / German system

```yaml
actor: PRU
state_type: Kingdom
survives_1890: true
silesia_control: false
rhine_ruhr_control: false
unified_germany_leadership: false
german_empire_exists: false
```

`GER_CONF`与`RHE_SYS`必须作为独立ontology对象建模。现实德意志帝国的Kaiser/Reichstag/Bundesrat/Reichskanzler结构不适用。

## 13.3 Austria

```yaml
actor: AUT
state_type: composite_empire
historical_austria_hungary_dualism: false
hungarian_autonomy: high
vienna_central_authority: stronger_than_historical_1867_dualism
silesia_control: true
german_system_role: leading_power
```

精确权力图：`OPEN_EVIDENCE`。

## 13.4 Italian system

```yaml
unified_italy_kingdom_exists: false
italian_confederation_exists: true
savoy_north_central_state_exists: true
murat_south_exists: true
papal_states_exist: true
elba_special_neutral_association: true
```

1890邦联机构和共同权力：`OPEN_EVIDENCE`。

## 13.5 Spain

```yaml
crown_union_with_umberto: ended
umberto_is_spanish_king: false
crown_returned_to_other_savoy_branch: true
exact_monarch_or_regency: UNKNOWN
```

---

# 14. Extra-European Divergent State

## 14.1 North America

```yaml
USA:
  exists: true
  capital: Philadelphia
  southern_secession_reversed: false
  mississippi_lower_outlet_control: false
CSA:
  exists: true
  capital: Richmond
  sovereignty: recognized_after_1863_settlement
British_Canada:
  washington_state_or_territory_control: true
Mexico:
  regime: Second_Empire
  emperor: Maximilian_I
  durable_by_1890: true
```

完整USA/CSA州界必须在territorial graph阶段重新验证。

## 14.2 Brazil

```yaml
empire_exists: false
Pedro_II_in_power: false
republican_transition_government: true
recife_northeast_crisis:
  phase: temporary_compromise
  formal_submission: true
  durable_resolution: UNKNOWN
"United_States_of_Brazil_formally_established": false
```

1891+巴西共和国正式建立、再次内战和后续分裂全部排除。

---

# 15. Military Capability Registry — Day 0 qualification status

除厄尔巴定性状态外，欧洲大国1890军力尚未完成本项目证据化，因此：

| Actor/System | Day-0军事存在 | 1890 capability data |
|---|---|---|
| ELB | `FROZEN_CANON` | `PARTIAL / PROVISIONAL` |
| FRA_2E | `FROZEN_CANON`大国军力存在 | `OPEN_EVIDENCE` |
| PRU | `FROZEN_CANON`国家军力存在 | `OPEN_EVIDENCE` |
| AUT | `FROZEN_CANON`帝国军力存在 | `OPEN_EVIDENCE` |
| GER_CONF | 共同军事机制 | `OPEN_EVIDENCE` |
| RHE_SYS | 防务机制 | `OPEN_EVIDENCE` |
| SAV_ITA | 军力存在 | `OPEN_EVIDENCE` |
| MUR_SOUTH | 军力存在 | `OPEN_EVIDENCE` |
| ESP | 军力存在 | `OPEN_EVIDENCE` |
| GBR | 军力存在 | `REALITY_INHERITANCE_PENDING_VALIDATION` |
| RUS | 军力存在 | `REALITY_INHERITANCE_PENDING_VALIDATION` |
| OTT | 军力存在 | `REALITY_INHERITANCE_PENDING_VALIDATION` |
| USA / CSA / MEX_EMP | 军力存在 | `OPEN_EVIDENCE` |
| BRA_TRANS | 过渡/内战后军力存在 | `OPEN_EVIDENCE` |

本表明确阻止Boundary State被误读成“已经具备1891战争模拟能力”。

---

# 16. Demographic / Fiscal / Industrial Registry — qualification status

除厄尔巴人口候选值和少数定性结构外，1890人口、财政、工业、资源和贸易数据尚未被系统性证据化。

```yaml
economy_capability_status: NOT_BUILT
fiscal_capability_status: NOT_BUILT
industrial_capability_status: NOT_BUILT
demographic_capability_status: NOT_BUILT
rail_network_status: NOT_BUILT
port_network_status: NOT_BUILT
supply_network_status: NOT_BUILT
```

这不是Boundary State缺失，而是**明确冻结“这些字段目前未知，禁止模型自行补齐”**。

---

# 17. Crisis / Open-Question Registry at Day 0

本文件不预置1891+事件，但允许记录1890-12-31时客观存在的未决结构。

| ID | Day-0未决问题 | 状态 |
|---|---|---|
| `CQ-ELB-CONST` | 厄尔巴1890宪制权限分配尚未证据化 | `OPEN_EVIDENCE` |
| `CQ-GER-STRUCT` | 德意志邦联、莱茵体系、普鲁士之间具体法权 | `OPEN_EVIDENCE` |
| `CQ-AUT-HUN` | 奥地利中央—匈牙利自治的精确authority graph | `OPEN_EVIDENCE` |
| `CQ-ITA-CONF` | 意大利邦联共同机关与成员权力 | `OPEN_EVIDENCE` |
| `CQ-ESP-SETTLEMENT` | 西班牙战争后具体王位/摄政制度 | `OPEN_EVIDENCE` |
| `CQ-BRA` | 巴西东北临时妥协是否持久 | `OPEN_FUTURE`; 不得引用1891+旧trajectory |
| `CQ-EGY` | 英法对埃及控制的精确法律分工 | `OPEN_EVIDENCE` |
| `CQ-BIH` | 波斯尼亚保护体制的精确治理权限 | `OPEN_EVIDENCE` |
| `CQ-MAHDI` | 马赫迪苏丹国实际控制边界 | `OPEN_EVIDENCE` |
| `CQ-PRU-POSTWAR` | 普鲁士国内对1867秩序的政策偏好/修约强度 | `OPEN_EVIDENCE`；不得用1891旧轨迹倒推 |
| `CQ-RUS-EUR` | 俄罗斯对巴黎—维也纳秩序的1890具体政策 | `OPEN_EVIDENCE`；不得预置1891俄普合作 |

---

# 18. Negative State / Anti-Contamination Registry

以下状态在Day 0必须为`FALSE / ABSENT / NOT_YET_OCCURRED`：

```yaml
German_Empire_1871_model: false
Austria_Hungary_1867_dual_state_model: false
Unified_Savoy_Italy_over_entire_peninsula: false
Umberto_I_as_King_of_Spain_at_Day0: false
Brazil_United_States_formally_established: false
Elba_1892_charter_revision_in_force: false
Elba_post_1892_responsible_cabinet_rules_in_force: false
Konigsberg_Russo_Prussian_defense_cooperation_1891: false
Franco_Austrian_defense_treaty_1893: false
British_Savoy_naval_entente_1902: false
Austria_formal_annexation_of_Bosnia_1908: false
Legacy_1914_war_trajectory_precommitted: false
Legacy_1917_1918_Portoferrraio_peace_precommitted: false
```

---

# 19. Reality-Inheritance Validation Queue

下列领域允许使用现实1890史料作为候选证据，但必须完成“分叉外溢审查”后才能写入Capability Pack：

1. 英国本土宪制、政府、财政、军队与殖民体系；
2. 俄罗斯帝国政府、军队、铁路、财政和巴尔干政策；
3. 奥斯曼帝国除已明确分叉区域外的制度与军政；
4. 比利时、荷兰、瑞士、葡萄牙、斯堪的纳维亚国家；
5. 塞尔维亚、罗马尼亚、保加利亚等巴尔干国家；
6. 各国人口、铁路、港口、工业、贸易与技术水平；
7. 殖民边界和海外外交关系；
8. 现实1890人物是否仍在同一office。

验证原则：

> “未出现明确分叉”只能产生候选继承，不能自动产生已验证状态。

---

# 20. Provenance Mapping

主要上游文件：

| Source ID | 文件 | 权限 |
|---|---|---|
| `SRC-FC10` | `FOUNDATIONAL_CANON_1814_1890_v1.0` | primary authoritative Canon |
| `SRC-EA10` | `FOUNDATIONAL_CANON_EXTRACTION_ADJUDICATION_v1.0` | primary adjudication / evidence-status authority |
| `SRC-WL-LEG` | `厄尔巴岛世界线_1814-1918年2月_史学文学.md` | legacy source; only 1814—1890 under adjudication |
| `SRC-ELB-STATE-LEG` | `厄尔巴王国国家详述_1918-02-28冻结点.md` | legacy source; 1890候选值/连续性线索，不得倒灌1918状态 |
| `SRC-ELB-MIL-LEG` | `厄尔巴王国军事力量档案_1814-1918年2月.md` | legacy H/W/R military source |
| `SRC-AUTHOR` | 2026-08-12作者裁决 | FP-01/02/03，1890-12-31 Day 0，1891-01-01 Day 1 |

关键claim映射：

- Elba neutrality / territory / Napoleon II Day 0 → `SRC-FC10`
- German system / no German Empire → `SRC-FC10` + `SRC-EA10`
- no Austria-Hungary → `SRC-FC10` + `SRC-EA10`
- Italy confederation / Murat survival → `SRC-FC10`
- USA/CSA/Mexico divergence → `SRC-FC10`
- Brazil 1889—1890 state → `SRC-FC10` + `SRC-EA10`
- Elba ~30,200 population candidate → `SRC-EA10` + `SRC-ELB-STATE-LEG`
- Elba 1889—1890 ~3,800—3,900 mobilization candidate → `SRC-EA10` + `SRC-ELB-MIL-LEG`

---

# 21. Validation Rules

本Boundary State必须通过以下静态约束：

1. `snapshot_time < 1891-01-01T00:00:00`；
2. 不得存在actor `German Empire`；
3. 不得存在actor `Austria-Hungary`；
4. 不得把`SAV_ITA`写成覆盖整个意大利半岛的统一国家；
5. `ELB.head_of_state == Napoleon II`；
6. `FRA_2E.head_of_state == Napoleon V`；
7. `ESP`不得由Umberto I继续持有西班牙王冠；
8. `BRA_TRANS`不得标记为1891正式“巴西合众国”；
9. `ELB`不得使用1892后宪章/责任内阁作为Day-0硬结构；
10. 任何`PROVISIONAL_QUANTITATIVE`不得被下游schema转换为无置信标签的exact scalar；
11. 任何`OPEN_EVIDENCE`不得在adapter中被默认零值或默认现实值替换；
12. 1891+ legacy事件不得出现在Day-0 treaty/commitment/action queue；
13. reality-inheritance字段在validation前不得标记`FROZEN_CANON`；
14. Capability Pack不得修改本文件硬Canon；若发现冲突必须回到Canon版本治理。

---

# 22. Completion / Readiness Matrix

| 层 | 状态 | 说明 |
|---|---|---|
| Foundational premises | `COMPLETE / FROZEN` | 三项作者级反事实已锁定 |
| 1814—1890 macrohistory | `COMPLETE / FROZEN` | 正式Foundational Canon已建立 |
| Day-0 schema coverage | `COMPLETE / FROZEN` | 本文件完成 |
| Divergent actor skeleton | `COMPLETE / FROZEN` | 关键分叉actor已登记 |
| Core territorial constraints | `COMPLETE / FROZEN` | 宏观边界已登记 |
| Treaty/guarantee skeleton | `COMPLETE / FROZEN` | 关键安排已登记；部分条文/签署方待证据化 |
| Elba 1890 qualitative state | `COMPLETE / FROZEN` | 政治、外交、经济、军制定性约束已锁定 |
| Elba exact 1890 institutions | `OPEN_EVIDENCE` | EP-2前置任务 |
| Elba exact quantitative state | `PROVISIONAL / OPEN` | EP-4/5校准任务 |
| German institutional ontology | `OPEN_EVIDENCE` | 必须重建，现实German Empire模板无效 |
| Austrian authority graph | `OPEN_EVIDENCE` | 必须重建 |
| Italian confederal ontology | `OPEN_EVIDENCE` | 必须重建 |
| Europe-wide evidence base | `NOT_BUILT` | Europe-1890 Pack EP-1 |
| Economic/fiscal/industrial datasets | `NOT_BUILT` | EP-4 |
| Military capability datasets | `NOT_BUILT` | EP-5 |
| Spatial/rail/port/supply datasets | `NOT_BUILT` | EP-6 |
| HWS adapters | `NOT_BUILT` | EP-7 |
| Historical calibration | `NOT_BUILT` | EP-8 |
| Red-team / independent audit | `NOT_BUILT` | EP-9 |
| Europe-1890 release qualification | `NOT_QUALIFIED` | EP-10 |
| 1891+ Canonical simulation | `PROHIBITED_FOR_NOW` | 等待Pack qualification |

---

# 23. Boundary-State Governance

本文件冻结的是**Day-0事实、已知未知和禁止项**。它不冻结未来概率，也不决定1891年以后哪个actor将采取何种行动。

Europe-1890 Capability Pack可以：

- 增加证据；
- 把`OPEN_EVIDENCE`解析为有provenance的结构；
- 把`PROVISIONAL_QUANTITATIVE`校准为区间/分布/qualified scalar；
- 完成real-world inheritance validation；
- 建立HWS ontology、authority graph、adapters和tests。

Europe-1890 Capability Pack不可以：

- 修改三项基础反事实；
- 改变1890-12-31硬Canon；
- 把1891+旧trajectory重新写入Day 0；
- 用现实1890 German Empire / Austria-Hungary覆盖本世界结构；
- 为了让HWS“能跑”而把UNKNOWN静默填成确定值。

如果Capability engineering发现Foundational Canon内部存在真正矛盾，必须发布Boundary State / Foundational Canon勘误或新版本，不得在Pack内部偷偷修补。

---

# 24. Version Declaration

`FOUNDATIONAL_CANON_1890_BOUNDARY_STATE_v1.0`

**Status:** `ACTIVE / FROZEN TECHNICAL BASELINE`  
**Snapshot:** `1890-12-31T23:59:59`  
**Day 1:** `1891-01-01T00:00:00`  
**Capability qualification:** `NOT_QUALIFIED`  
**Canonical Freeze Gate:** `DISABLED_PENDING_EUROPE_1890_CAPABILITY_PACK`

本文件完成后，Foundational Canon层的依赖链为：

```text
FOUNDATIONAL_CANON_EXTRACTION_ADJUDICATION_v1.0
        ↓
FOUNDATIONAL_CANON_1814_1890_v1.0
        ↓
FOUNDATIONAL_CANON_1890_BOUNDARY_STATE_v1.0
        ↓
Europe-1890 Capability Pack
        ↓
HWS 3.4.1 Day-1 Actual Realization
```

**下一正式工作节点：** 根据本Boundary State重新建立/修订 Europe-1890 Capability Pack roadmap，然后进入EP-0 Architecture & Qualification Specification。尚不启动1891+ simulation。
