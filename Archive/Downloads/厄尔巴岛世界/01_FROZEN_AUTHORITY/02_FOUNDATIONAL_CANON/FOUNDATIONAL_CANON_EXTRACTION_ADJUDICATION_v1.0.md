# FOUNDATIONAL_CANON_EXTRACTION_ADJUDICATION_v1.0

**项目：** 厄尔巴岛世界  
**文件性质：** Foundational Canon 抽取与裁决登记 / Canon Governance Record  
**版本：** 1.0  
**状态：** BASELINE COMPLETE  
**裁决日期：** 2026-08-12  
**Foundational Canon 时间边界：** 1814-01-01—1890-12-31  
**Day 0：** 1890-12-31  
**HWS-generated history Day 1：** 1891-01-01  

---

## 0. 目的

本文件把现有 legacy worldline、厄尔巴国家报告、军事档案与作者级裁决重新分层，形成可供 Europe-1890 Capability Pack 和后续 HWS 3.4.1 campaign 使用的 Foundational Canon 基线。

本文件不把旧 HWS 3.0.2 / 3.1 的 1891—1918 trajectory 重新确认为当前主线。1891-01-01 以后历史仍须由当前 HWS 主线按正式 realization、Detailed Trace、审计、鲁棒性分析与 Freeze Gate 规则产生。

---

## 1. 裁决状态代码

| 状态 | 含义 |
|---|---|
| `AUTHOR_LOCKED` | 作者直接确认，最高优先级 Foundational Canon 事实 |
| `FROZEN_HISTORICAL_ANCHOR` | 现实史料锚点，在 1814 分叉时作为初始事实使用 |
| `FROZEN_CANON` | 经本次抽取裁决正式纳入 1814—1890 Foundational Canon |
| `PROVISIONAL_QUANTITATIVE` | 旧 HWS / 重建数值，可保留为 1890 Pack 候选输入，但尚不得视为不可更改精确值 |
| `OPEN_EVIDENCE` | 世界观需要该字段，但现有材料不足以确定精确内容；必须保持 UNKNOWN / interval / evidence-needed |
| `INTERPRETIVE_ONLY` | 旧文本中的历史解释、后见性评价或因果概括，不单独冻结为状态变量 |
| `EXCLUDED_POST_1890_LEGACY` | 1891-01-01 以后旧世界线内容，仅存档，不约束当前主线 |

---

## 2. Foundational Premises 与时间治理

| ID | 裁决 | 状态 |
|---|---|---|
| FP-01 | 拿破仑一世留在厄尔巴，不返回法国；不发生百日王朝，现实滑铁卢链因此不发生 | `AUTHOR_LOCKED` |
| FP-02 | 拿破仑二世不早逝，并继承厄尔巴政治实体与波拿巴王朝在厄尔巴的统治 | `AUTHOR_LOCKED` |
| FP-03 | 约阿希姆·缪拉没有在 1815 年遭现实历史中的最终覆灭；那不勒斯缪拉王朝延续 | `AUTHOR_LOCKED` |
| GOV-01 | 1814—1890 全部属于人工 Foundational Canon | `AUTHOR_LOCKED` |
| GOV-02 | 1890-12-31 为 Foundational Canon Day 0 最终冻结日 | `AUTHOR_LOCKED` |
| GOV-03 | 1891-01-01 为 HWS-generated history Day 1 | `AUTHOR_LOCKED` |
| GOV-04 | 旧 HWS 3.0.2 / 3.1 的 1891—1918 trajectory 不约束当前主线 | `AUTHOR_LOCKED` |
| GOV-05 | 对未发生明确分叉且未受已知反事实因果链实质改变的领域，现实历史可作为默认历史背景；但 Europe/World Capability Pack 必须检查分叉外溢效应，不能机械复制现实 1890 状态 | `FROZEN_CANON_GOVERNANCE_RULE` |

---

## 3. 1814 初始历史锚点

以下事实作为现实历史锚点进入分叉起点；其后演化才由 Foundational Canon 决定。

| ID | 事实 | 状态 |
|---|---|---|
| HA-1814-01 | 《枫丹白露条约》赋予拿破仑厄尔巴主权性地位 | `FROZEN_HISTORICAL_ANCHOR` |
| HA-1814-02 | 条约允许拿破仑保留约 400 名志愿卫队人员 | `FROZEN_HISTORICAL_ANCHOR` |
| HA-1814-03 | 德鲁奥、康布罗纳等人进入厄尔巴军政体系 | `FROZEN_HISTORICAL_ANCHOR` |
| HA-1814-04 | 607 名旧近卫步兵构成 Bataillon Napoléon 的核心 | `FROZEN_HISTORICAL_ANCHOR` |
| HA-1814-05 | 波兰骑兵存在 108 正式骑兵 / 约 118 全分队的双口径 | `FROZEN_HISTORICAL_ANCHOR` |
| HA-1814-06 | 21 名近卫水兵、Larabit 工程任务、Inconstant 等早期舰艇与既有厄尔巴工事体系存在 | `FROZEN_HISTORICAL_ANCHOR` |
| HA-1814-07 | 1814 早期对 Pianosa / Palmaiola 的前出设防属于军事行动，不自动构成后世长期主权领土 | `FROZEN_CANON` |

---

## 4. 厄尔巴王国：1814—1890

| ID | 事实 | 状态 |
|---|---|---|
| ELB-01 | 拿破仑一世在厄尔巴继续实际统治，并逐步把流亡领地转化为可持续政治实体 | `FROZEN_CANON` |
| ELB-02 | 拿破仑一世于 1821 年在厄尔巴去世 | `FROZEN_CANON` |
| ELB-03 | 1821 年后拿破仑二世继位；未成年期存在摄政安排，约 1830 年代进入成熟亲政阶段 | `FROZEN_CANON` |
| ELB-04 | 1821 年军队重新向拿破仑二世宣誓，军队由个人随从逐步国家化、王朝化 | `FROZEN_CANON` |
| ELB-05 | 拿破仑二世时代形成长期国家战略：永久中立、自有防务、不接受外国永久驻军、不以法国皇位复辟为国家目标 | `FROZEN_CANON` |
| ELB-06 | 厄尔巴波拿巴王室与法国波拿巴政权形成两个独立主权政治中心；厄尔巴正式放弃把法国皇位作为现实政治目标 | `FROZEN_CANON` |
| ELB-07 | 1868 前后波尔图费拉约保证安排进一步国际化厄尔巴永久中立：不得被吞并、不得驻扎外国常备军，同时保留有限自主防务 | `FROZEN_CANON` |
| ELB-08 | 厄尔巴成熟主权领土以厄尔巴本岛为核心；Pianosa、Montecristo、Capraia 等不纳入 1890 王国主权领土 | `FROZEN_CANON` |
| ELB-09 | 厄尔巴是武装中立国家，军队核心任务为国土、港口、海岸、王室/宪制机关安全和中立法执行；不存在大国式远征军或远洋海军目标 | `FROZEN_CANON` |
| ELB-10 | 1848、1859、1866—1867、1889—1890 等危机中，厄尔巴保持不参与大陆战争的基本路线 | `FROZEN_CANON` |
| ELB-11 | 1889—1890 两顶王冠之战期间，厄尔巴拒绝法国把波尔图费拉约作为进攻意大利的军事基地 | `FROZEN_CANON` |
| ELB-12 | 1890-12-31 时拿破仑二世仍在世并在位；其去世与厄尔巴下一任君主继位发生于 1892，因此属于 Day 0 之后 | `FROZEN_CANON` |
| ELB-13 | 1892 宪章修订、责任内阁成熟化及其后具体宪制安排不得向前回填至 1890 | `EXCLUDED_POST_1890_LEGACY` |
| ELB-14 | 1890 精确宪法条文、议会席次、部长副署范围、司法制度细目等尚未得到足够的 1890 前专门证据 | `OPEN_EVIDENCE` |

---

## 5. 意大利政治体系与缪拉王朝

| ID | 事实 | 状态 |
|---|---|---|
| ITA-01 | 约阿希姆·缪拉在 1815 年避免最终覆灭并保住那不勒斯王位；缪拉王朝延续 | `AUTHOR_LOCKED` |
| ITA-02 | 缪拉王朝逐步摆脱单纯法国卫星政权性质，形成具有本地王朝利益的南意大利国家 | `FROZEN_CANON` |
| ITA-03 | 1848 西西里危机后，南意大利在缪拉王朝下朝较稳定的宪政联合国家发展 | `FROZEN_CANON` |
| ITA-04 | 1859 法国—萨丁尼亚/皮埃蒙特对奥战争发生，但法国不支持萨伏依完整吞并整个意大利半岛 | `FROZEN_CANON` |
| ITA-05 | 1861 年形成意大利邦联；萨伏依北中部国家、缪拉那不勒斯—西西里、教皇国继续存在；厄尔巴以永久中立、特殊关联成员身份加入邦联体系 | `FROZEN_CANON` |
| ITA-06 | 1890 的意大利不是现实历史中的统一意大利王国；意大利民族政治长期并存萨伏依统一、缪拉联邦/邦联、共和民族主义等路线 | `FROZEN_CANON` |
| ITA-07 | 各邦联机构的精确法律权限、共同财政、军权、外交权限与成员列表需要为 1890 Pack 专门重建 | `OPEN_EVIDENCE` |

---

## 6. 北美与墨西哥

| ID | 事实 | 状态 |
|---|---|---|
| NAM-01 | 1861 年美国内战爆发 | `FROZEN_CANON` |
| NAM-02 | Trent 危机之后，1861 年末发生 Sieren 号事件；英国随后于 1862 年对美利坚合众国开战，法国随后参战 | `FROZEN_CANON` |
| NAM-03 | 英法介入打破原有内战均势；英国自加拿大方向参战、皇家海军打破南方封锁并反向压迫联邦海岸 | `FROZEN_CANON` |
| NAM-04 | 1863 年英军与邦联军攻入华盛顿；同年秋联邦接受谈判，年底停战事实上承认美利坚联盟国独立 | `FROZEN_CANON` |
| NAM-05 | 战后美利坚合众国继续存在但首都迁至费城；失去南方与密西西比河下游出海口 | `FROZEN_CANON` |
| NAM-06 | 美利坚联盟国以里士满为首都并成为独立主权国家 | `FROZEN_CANON` |
| NAM-07 | legacy 文本对南北战后州/亚州级边界给出了明确描述；这些描述保留为 Canon 地图约束，但必须在 Europe/World capability 建图时进行拓扑一致性校验，不得静默改写 | `FROZEN_CANON` + map validation |
| NAM-08 | 华盛顿州在战后被割让给英属加拿大；美国太平洋西北出海面被压缩至俄勒冈方向 | `FROZEN_CANON` |
| MEX-01 | 马克西米连一世于 1864 年成为墨西哥皇帝；由于美国战败，现实历史中美国施加的致命外部压力不复存在 | `FROZEN_CANON` |
| MEX-02 | 墨西哥第二帝国存续；1867 前后经历保守派冲突并扩大本土政治基础 | `FROZEN_CANON` |
| MEX-03 | 约 1872 年马克西米连政权完成对墨西哥主要地区的有效控制并显著本土化 | `FROZEN_CANON` |


---

## 7. 巴西：1889—1890 Day 0 前的最后分叉

| ID | 事实 | 状态 |
|---|---|---|
| BRA-01 | 1889-11-15 丰塞卡元帅联合共和派军官发动政变，佩德罗二世被废黜，巴西帝国崩溃，皇室流亡欧洲 | `FROZEN_CANON` |
| BRA-02 | 政变同时，累西腓为中心的东北分离主义力量发动武装叛乱；保皇派、共和政府、累西腓同盟一度形成三方冲突，随后主要战争收缩为共和政府与累西腓同盟的对抗 | `FROZEN_CANON` |
| BRA-03 | 累西腓同盟得到法国与美利坚联盟国支持；共和派得到英国与阿根廷支持 | `FROZEN_CANON` |
| BRA-04 | 1890 年累西腓同盟与共和政府达成临时妥协，北方叛军形式上归顺，叛乱第一阶段结束 | `FROZEN_CANON` |
| BRA-05 | 1891 年 1 月正式成立“巴西合众国”及其后再次内战、赤道联邦和 1896 分裂均属于 Day 1 之后旧 trajectory，不得预置 | `EXCLUDED_POST_1890_LEGACY` |
| BRA-06 | 因此 1890-12-31 的巴西边界状态是：帝制已终结，共和过渡政府存在，东北叛乱处于临时妥协/形式归顺状态；未来共和国正式制度化尚未发生 | `FROZEN_CANON` |

---

## 8. 德意志与中欧政治秩序

| ID | 事实 | 状态 |
|---|---|---|
| GER-01 | 1866—1867 第一次德意志战争没有复制现实七周战争结局；战争扩大为欧洲均势战争 | `FROZEN_CANON` |
| GER-02 | 1867 年秋普鲁士战败，但普鲁士王国与霍亨索伦王朝继续存在 | `FROZEN_CANON` |
| GER-03 | 1867 年《布鲁塞尔条约》使普鲁士失去统一德国的现实主导地位 | `FROZEN_CANON` |
| GER-04 | 西里西亚转归奥地利 | `FROZEN_CANON` |
| GER-05 | 莱茵—鲁尔进入法国强烈影响下的莱茵政治体系；法国并未直接吞并科隆、埃森、亚琛等地 | `FROZEN_CANON` |
| GER-06 | 巴伐利亚、萨克森、符腾堡、汉诺威等国家继续存在，并处于奥地利主导的重组德意志邦联体系中 | `FROZEN_CANON` |
| GER-07 | 1890-12-31 不存在现实历史 1871 年成立的统一 German Empire | `FROZEN_CANON` |
| GER-08 | “German Empire 1890”不得作为 Europe-1890 Pack 的历史实体模板 | `DERIVED_GOVERNANCE_CONSTRAINT` |
| GER-09 | 德意志邦联共同机关、成员国精确名单、莱茵体系法律地位、普鲁士与邦联关系、共同军权/外交权/铁路权等需要专门证据化 | `OPEN_EVIDENCE` |

| ID | 事实 | 状态 |
|---|---|---|
| AUT-01 | 奥地利作为 1866—1867 战争胜利者之一，不建立现实历史 1867 年奥匈二元帝国 | `FROZEN_CANON` |
| AUT-02 | 1868 年佩斯宪政安排扩大匈牙利自治，但维也纳保有较完整的帝国中央结构 | `FROZEN_CANON` |
| AUT-03 | 1890-12-31 不应把国家实体编码成现实历史意义的 Austria-Hungary | `FROZEN_CANON` |
| AUT-04 | 帝国中央与匈牙利、波希米亚、加利西亚、南斯拉夫地区的精确 1890 authority graph 尚需专门 evidence work | `OPEN_EVIDENCE` |

---

## 9. 巴黎—维也纳秩序、法国王朝与西班牙

| ID | 事实 | 状态 |
|---|---|---|
| EUR-01 | 1867 后形成巴黎—维也纳秩序，核心均势原则包括阻止普鲁士统一德国、阻止萨伏依完整统一意大利、限制俄罗斯在巴尔干取得决定性霸权，同时避免法国直接吞并莱茵 | `FROZEN_CANON` |
| FRA-01 | 没有现实 1870 普法战争式第二帝国崩溃；法国第二帝国延续 | `FROZEN_CANON` |
| FRA-02 | 拿破仑三世约于 1873 年去世，拿破仑四世继位 | `FROZEN_CANON` |
| FRA-03 | 拿破仑四世约于 1882 年无存活男性继承人去世；维克多·波拿巴通过制度化继承程序成为拿破仑五世 | `FROZEN_CANON` |
| ESP-01 | 1868 西班牙革命后阿马德奥一世成为西班牙国王；在本世界线中于 1871 年遭刺杀 | `FROZEN_CANON` |
| ESP-02 | 1879 年翁贝托一世通过政变取得西班牙王位，形成意大利—西班牙王冠联合；两国并未合并为单一国家 | `FROZEN_CANON` |
| ESP-03 | 1889—1890 两顶王冠之战爆发，法国目标是迫使王冠联合解体而非吞并北意大利 | `FROZEN_CANON` |
| ESP-04 | 1890 年翁贝托一世放弃西班牙王位，西班牙王位回到萨伏依另一支系，王冠联合终结 | `FROZEN_CANON` |
| ESP-05 | 西班牙 1890 年末具体新君主姓名、摄政/内阁/军制状态如现有材料不足，应保持 evidence-needed，不由 1891+ 旧世界线倒推 | `OPEN_EVIDENCE` |

---

## 10. 近东、巴尔干、埃及与苏丹

| ID | 事实 | 状态 |
|---|---|---|
| NE-01 | 1877—1878 近东战争以俄罗斯被迫妥协结束 | `FROZEN_CANON` |
| NE-02 | 1878 柏林安排确认塞尔维亚、罗马尼亚的国际地位，同时奥斯曼在巴尔干的实际控制削弱 | `FROZEN_CANON` |
| NE-03 | 波斯尼亚置于奥地利保护之下，奥斯曼仅保留形式宗主权 | `FROZEN_CANON` |
| EGY-01 | 1882 年英国出兵埃及，法国随后介入；至 1883 年初英法实质控制埃及财政与军事政治 | `FROZEN_CANON` |
| SDN-01 | 1882 年马赫迪起义扩大；1885 年 2 月建立马赫迪苏丹国，定都恩图曼 | `FROZEN_CANON` |
| NE-04 | 1890 年埃及、苏丹、奥斯曼、奥地利保护下波斯尼亚之间的具体法律/军事/财政权限须在 Capability Pack 中分层编码 | `OPEN_EVIDENCE` |

---

## 11. 1890 厄尔巴定量与结构性边界数据

| ID | 项目 | 裁决 |
|---|---|---|
| Q-ELB-POP | 1890 常住人口约 30,200 | `PROVISIONAL_QUANTITATIVE`；保留为强候选，不作为不可修订精确值，须通过人口史、财政、住房、军力、矿业守恒联合审计 |
| Q-ELB-MOB66 | 1866—1867 中立动员约 3,100；长期在营约 2,400—2,600 | `PROVISIONAL_QUANTITATIVE` |
| Q-ELB-MOB90 | 1889—1890 中立动员约 3,800—3,900 | `PROVISIONAL_QUANTITATIVE` |
| Q-ELB-1816ARMY | 1816 常备军约 954 及其逐单位人数 | `PROVISIONAL_QUANTITATIVE`；保留军制形态，不锁死个位数级人数 |
| STR-ELB-ECON | 1890 前厄尔巴已形成矿业—港口—航运主导的小型开放经济；铁矿是关键产业，缺乏煤炭与大型淡水使完整大型钢铁工业不合理 | `FROZEN_CANON` qualitative |
| STR-ELB-SOC | 社会主体为托斯卡纳—厄尔巴意大利文化人口，法国宫廷/军事文化在王室和精英层长期具有影响 | `FROZEN_CANON` qualitative；1890 精确比例 `OPEN_EVIDENCE` |
| STR-ELB-MIL | 军队保留拿破仑营、德鲁奥炮兵、Larabit 工兵、波兰骑兵/王室传统等谱系，同时完成从帝国残余向中立国家军队的转化 | `FROZEN_CANON` qualitative |

---

## 12. 明确排除项

以下内容不得进入 1890-12-31 Day 0，除非其存在独立的 1890 前证据：

| 排除项 | 裁决 |
|---|---|
| 1891 正式成立巴西合众国、1891 年末后续东北叛乱、1893—1896 巴西分裂 trajectory | `EXCLUDED_POST_1890_LEGACY` |
| 1891 柯尼斯堡俄普防御合作 | `EXCLUDED_POST_1890_LEGACY` |
| 1893 法奥防御协定 | `EXCLUDED_POST_1890_LEGACY` |
| 1902 英国—萨伏依意大利海军谅解 | `EXCLUDED_POST_1890_LEGACY` |
| 1908 波斯尼亚正式并入奥地利 | `EXCLUDED_POST_1890_LEGACY` |
| 1914—1918 全部旧大战 trajectory | `EXCLUDED_POST_1890_LEGACY` |
| 1917—1918 波尔图费拉约停战/和平体系 | `EXCLUDED_POST_1890_LEGACY` |
| 1918 HWS 3.0.2 国家、财政、军力、企业、装备等定稿值 | `EXCLUDED_POST_1890_LEGACY`，只能作为后续档案/参考，不得回填 |
| 1892 厄尔巴宪章修订及此后责任内阁具体制度 | `EXCLUDED_POST_1890_LEGACY` |
| legacy 文本中“后来导致 1914/1917 某结果”的后见解释 | `INTERPRETIVE_ONLY` |
| Europe-1890 Roadmap 中的现实 `German Empire 1890` / `Austria-Hungary 1890` 默认模板 | `INVALIDATED_FOR_CAPABILITY_PACK` |

---

## 13. 1890-12-31 / Day 0 最低边界状态

截至 1890-12-31，至少以下状态必须被任何 Europe-1890 Capability Pack 保持为硬约束：

| 域 | Day 0 硬约束 |
|---|---|
| 厄尔巴 | 拿破仑二世仍在位；永久武装中立；主权领土为厄尔巴本岛；无外国永久驻军/基地；已形成稳定王朝国家与国家化军队 |
| 法国 | 第二帝国仍存；拿破仑五世在位；法国是大陆主要强权 |
| 意大利 | 不存在统一萨伏依意大利国家覆盖整个半岛；存在意大利邦联、多王朝/多国家结构；缪拉南意大利王朝存续 |
| 西班牙 | 1889—1890 王冠联合战争已结束；翁贝托一世已放弃西班牙王位；西班牙王冠归萨伏依另一支系 |
| 德意志 | 不存在统一 German Empire；普鲁士王国存续但已失去鲁尔和西里西亚及统一德国主导权；奥地利主导重组德意志邦联；莱茵—鲁尔处于法国强烈影响的独立政治体系 |
| 奥地利 | 不是现实 Austria-Hungary；存在 1868 佩斯安排下的更集中帝国结构与匈牙利高自治 |
| 北美 | 美利坚合众国与美利坚联盟国并存；合众国首都在费城；墨西哥第二帝国存续并本土化 |
| 巴西 | 巴西帝国已于 1889 崩溃；共和过渡政府存在；1890 与累西腓同盟形成临时妥协，正式“巴西合众国”尚未于 1891 建立 |
| 近东 | 奥斯曼仍存；波斯尼亚在奥地利保护、奥斯曼形式宗主权结构下；埃及受英法实质控制；马赫迪苏丹国存续 |
| 时间治理 | 任何 1891-01-01 以后事件不得从旧 1890—1918 世界线自动带入 |

---

## 14. 本次裁决的完成条件

本次 `FOUNDATIONAL CANON EXTRACTION & ADJUDICATION` 已完成其治理任务：

1. 三项基础反事实已得到作者级明确确认；
2. Day 0 / Day 1 时间边界已明确；
3. 1814—1890 legacy 世界线中的宏观事件、制度分叉和国际结构（包括 1889—1890 巴西危机）已完成纳入/排除裁决；
4. H/W/R 与 Foundational Canon 的关系已重分层；
5. 旧 HWS 1891—1918 输出已与当前主线彻底隔离；
6. 1890 定量重建值已从“硬 Canon”中剥离为可审计候选；
7. 1892 以后制度细节已禁止倒灌至 1890；
8. `German Empire 1890` 与 `Austria-Hungary 1890` 现实模板已被正式判定为不适用于 Capability Pack；
9. 剩余缺口均属于 evidence / ontology / quantitative calibration 工作，而非 Foundational Canon 作者级歧义。

---

## 15. 下一阶段接口

本文件完成后，项目可进入 `FOUNDATIONAL_CANON_1890_BOUNDARY_STATE` 建设：将上述硬约束转换为机器可读的 1890-12-31 state inventory、actor registry、institution registry、territorial graph、treaty/commitment registry 和 uncertainty ledger。

该步骤是 Europe-1890 Capability Pack 的前置输入整理，不等于启动 1891+ HWS simulation，也不打开 Canonical Freeze。
