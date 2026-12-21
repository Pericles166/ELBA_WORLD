# 厄尔巴岛世界：正式推演前基线总档案
## ELBA_WORLD_PRE_SIMULATION_BASELINE_v1.0

**状态：** PRE_SIMULATION_BASELINE_COMPLETE_PENDING_AUTHOR_ACCEPTANCE  
**世界时间：** 1890-12-31T23:59:59  
**1891+：** NOT_STARTED  
**Day-1 Launch：** NOT_GRANTED

---

# 厄尔巴岛世界项目总纲 / Project Constitution v1.0

**文件性质：** Pre-Simulation Governance Synthesis / 项目治理总纲  
**基线：** `ELBA_WORLD_PRE_SIMULATION_BASELINE_v1.0`  
**状态：** `COMPLETE_PENDING_AUTHOR_BASELINE_ACCEPTANCE`  
**历史边界：** `1890-12-31T23:59:59` → Day 0；`1891-01-01T00:00:00` → Day 1  

## 1. 项目目的

“厄尔巴岛世界”是一项长期架空历史研究与历史生成工程。项目将1814—1890视为人工奠基历史，将1891年以后视为开放历史。1814—1890的任务是明确世界如何形成、哪些事实已经发生、哪些未知必须保留；1891以后则由经过资格审查的HWS运行机制、Europe-1890 Capability Pack与正式actual realization共同生成，并在审计、回放、鲁棒性与Freeze Gate通过后决定是否进入Canonical Timeline。

项目目标不是让模拟器复述作者预写的未来，也不是以现实历史为默认模板拟合另一条1914或1918轨迹。项目追求的是：在明确的反事实前提、可追溯证据、显式不确定性、制度约束和行为者有限认知条件下，让后续历史成为真正的开放问题。

## 2. 基础时间宪制

1. `1814—1890-12-31`：Foundational Canon，由作者与正式Canon治理负责。
2. `1890-12-31T23:59:59`：Day 0技术冻结时点。
3. `1891-01-01T00:00:00`：Day 1；只有作者明确授予`DAY-1 LAUNCH AUTHORIZED`后，实际项目时钟才可推进。
4. 旧HWS 3.0.2 / 3.1生成的1891—1918轨迹属于历史档案，不构成当前主线约束。
5. benchmark、bootstrap、synthetic ensemble、ROM representative、stress run均不是actual project realization。

## 3. 三项基础反事实

- FP-01：拿破仑一世留在厄尔巴，不发生历史上的百日王朝—滑铁卢链条。
- FP-02：拿破仑二世存活并继承厄尔巴王位。
- FP-03：若阿尚·缪拉避免1815年历史结局，缪拉王朝在那不勒斯—南意大利存续。

以上三项是项目思想起点；1814—1890的具体Canon不由三项前提简单机械推出，而由正式Foundational Canon与后续作者裁决共同确定。

## 4. Authority原则

项目遵循“作者决定、Canon、技术状态、模拟内核、Capability、realization、运行结果”分层治理。任何下游工程产物都不得静默改写上游Canon。

当前正式权威链的核心层次为：

1. 项目作者的明确治理决定与正式acceptance/authorization记录；
2. `FOUNDATIONAL_CANON_EXTRACTION_ADJUDICATION_v1.0`；
3. `FOUNDATIONAL_CANON_1814_1890_v1.0`；
4. `FOUNDATIONAL_CANON_1890_BOUNDARY_STATE_v1.0`与`AUTHORIAL_WORLD_STRUCTURE_RESOLUTION_1890_v1.0`；
5. HWS 3.5.0的治理接受记录及其精确sealed Core；
6. Europe-1890 Capability Pack v1.3.0的Campaign Qualification Acceptance及其精确sealed Pack；
7. Day-0 Actual Realization的precommit、Execution Identity、input hash tree与Day-1 Launch Package；
8. 本Pre-Simulation Baseline作为上述对象的归档性治理综合；
9. superseded版本、旧世界线、旧HWS与失败候选只保留archive/provenance角色。

若不同层级出现冲突，下游不得通过“运行需要”自行修复上游。真正的Canon冲突必须升级治理。

## 5. Evidence与Authorial Decision分离

现实历史证据、项目Authority与模型派生值必须保持来源类型分离。作者选择某个架空制度结构，并不使该结构成为“独立历史证据”；现实史料也不得自动决定在重大分叉后已改变的国家结构。

证据链原则为：

`source → claim → provenance → evidence strength → conflict resolution → uncertainty → model variable → HWS state`

## 6. Reality Inheritance

现实1890资料只能作为候选继承。每项候选必须经历分叉影响审查，并进入：

`KEEP / MODIFY / REJECT / UNKNOWN`

现实世界存在德国帝国、奥匈帝国或统一意大利，并不能使这些结构自动出现在本项目1890状态中。继承资格来自因果连续性与证据，而不是年份相同。

## 7. UNKNOWN与不确定性

UNKNOWN是合法历史状态。缺失值不得静默成为0；interval不得无理由exactify；actor不知道的事实不得复制为actor belief。允许使用：exact qualified、interval、distribution、discrete state set、derived model与actor-local epistemic state。

正式运行需要具体输入时，只能依据事先qualification的分布、模型与precommit规则进行actual realization；不得为了“让剧情合理”重新选值。

## 8. HWS Core与Capability Pack分工

HWS 3.5.0是通用历史模拟内核，状态为`FROZEN AUTHORITATIVE CORE`，精确SHA-256：

`75a1eb96b2d0f3443e969dd1689abb960b4f925bcc16d34c99e41340c3f723af`

Europe-1890 Capability Pack v1.3.0是1890世界的专用历史能力层，状态为`CAMPAIGN_QUALIFIED`，精确SHA-256：

`114b8f2037a1194f2886c769df7efde7c890e14c2770341283a2a1b2b793055d`

Core负责通用机制，Pack负责本世界的历史状态、证据、制度、actor、参数不确定性、空间、外交、军力、经济、perception与适配。不得为了适应Core局限而改写世界；只有通用语义确实无法表达时，才允许提出Core change。

## 9. Actual Realization纪律

Actual Realization是正式历史实验的唯一初始实例，不是代表性run、medoid或作者挑选的“最好结果”。本项目正式seed已由不可变artifact身份预先导出：

`209f9ad86f254624378d1f416394f26fe702f6e4a3bd86ac03c685b80f490620`

禁止seed shopping、parameter shopping、model-form shopping与future peek。正式Day-0 actual realization已materialize，但尚未运行任何Day-1 tick。

## 10. 运行结果与Canon

模拟发生不等于Canon生效。正式运行结果必须经过：

`Actual Realization → Detailed Trace → deterministic replay → Independent Audit → Robustness → Freeze Gate`

只有通过Freeze Gate的结果才进入Canonical Timeline。失败、试验、benchmark和未冻结realization全部保留档案身份，不拥有Canonical authority。

## 11. 变更与版本纪律

- sealed artifact以精确bytes和SHA-256识别；状态提升通过独立治理记录完成，不通过重新打包“改一个状态词”。
- deprecated/superseded不等于删除；Archive不等于Authority。
- 已冻结Foundational Canon、Day-0 hard state、HWS Core、Campaign-Qualified Pack和正式prelaunch realization不得在后续运行中静默修改。
- 若必须修改，必须形成新版本、明确supersession关系并重新经过相应gate。

## 12. 当前最终边界

截至本基线建立时：

- Europe-1890 Capability Pack v1.3.0：`CAMPAIGN_QUALIFIED`；
- Day-0 Actual Realization：`MATERIALIZED_AND_VALIDATED`；
- Day-1 Launch Package：`READY`；
- Actual project tick/event：`0 / 0`；
- 1891+：`NOT_STARTED`；
- Day-1 Launch Authorization：`NOT_GRANTED`；
- Canonical Freeze：`DISABLED`。

本总纲不得被解释为Day-1授权。


---

# 厄尔巴岛世界正式推演前基线总档案
## ELBA_WORLD_PRE_SIMULATION_BASELINE_v1.0

**文件性质：** Pre-Simulation Baseline Dossier  
**生成日期：** 2026-08-14  
**状态：** `COMPLETE_PENDING_AUTHOR_BASELINE_ACCEPTANCE`  
**当前世界时间：** `1890-12-31T23:59:59`  
**Day-1 Launch：** `NOT_GRANTED`  

## 1. 本档案冻结的是什么

本档案记录1891年正式历史第一次运行以前，项目已经知道、决定、qualification并materialize的全部关键状态。它的意义是建立一个不可与后验模拟结果混淆的“实验前事实面”。未来任何人都可以据此核验：1891发生以前，作者没有预先知道后续轨迹，也没有通过挑seed、调参数或查看未来结果选择一条满意历史。

本档案不是新的Foundational Canon版本，不修改1890硬状态，也不授予Day-1 Launch。

## 2. 核心身份

| 对象 | 状态 | SHA-256 / Identity |
|---|---|---|
| Foundational Canon 1814—1890 v1.0 | FROZEN | `be8da5b16524a3fc4da8a4d1fbb7c69218a97903049bc0e4e4afa33db55303e6` |
| Day-0 Boundary State v1.0 (MD) | FROZEN | `f0ad1a9f9b9a1b46b65bf51ff5a030d7aa6183afabf75ec466f4a26df235427c` |
| Day-0 Boundary State v1.0 (JSON) | FROZEN | `f1f8c840843ca1e25ae7531ae6e59b4b0f188d749d258ebe74e8f2ba961144e1` |
| Authorial World Structure Resolution v1.0 | AUTHOR_LOCKED | `8abc8698be3a341a2c6ca3f5674fa27f34fff4c243b4849b73de270aed1377b6` |
| HWS Core 3.5.0 | FROZEN AUTHORITATIVE CORE | `75a1eb96b2d0f3443e969dd1689abb960b4f925bcc16d34c99e41340c3f723af` |
| Europe-1890 Capability Pack v1.3.0 | CAMPAIGN_QUALIFIED | `114b8f2037a1194f2886c769df7efde7c890e14c2770341283a2a1b2b793055d` |
| Campaign Qualification Acceptance | ACCEPTED | `ecc430c3c19d86261f85e1f6210f3e38e45778e7075c8e91bd4230797da6c458` |
| Day-1 Launch Package v1.0.0 | READY / NOT AUTHORIZED | `344ef5235b3479c7a695cf6de988725434b91bf4778455f6703b469788912f0b` |
| Main Governance Pre-Launch Review | PASS | `745272f90fa0bdf33437cfcae2e97f6b96bb34da2b3577b900210fe18da5bc3d` |
| Authoritative Actual-Realization Seed | FROZEN | `209f9ad86f254624378d1f416394f26fe702f6e4a3bd86ac03c685b80f490620` |
| Execution Identity | FROZEN PRELAUNCH IDENTITY | `2188fdb0d87e4a55d713416586762e03009e57583f07846cf056254070a67356` |
| Realization Input Hash Tree Root | FROZEN | `88fcd68e429937fb0102b6798fb49565fa159e860ed031decdb437fc159b514a` |

## 3. 世界历史边界

Foundational Canon覆盖1814—1890-12-31。1890-12-31 23:59:59是Day 0。1891-01-01 00:00:00是Day 1。

三项基础反事实为：拿破仑一世留在厄尔巴、拿破仑二世存活并继承、缪拉王朝在南意大利存续。至1890末，本世界已经形成区别于现实历史的欧洲与大西洋体系：不存在现实1871式统一德意志帝国，不存在现实1867式奥匈二元国家；意大利仍是邦联/多国体系；法国第二帝国存续；厄尔巴由拿破仑二世统治并维持永久武装中立；美国与CSA并存；墨西哥第二帝国存续；巴西处于帝国崩溃后的共和过渡与东北危机余波中。

旧1891—1918世界线，包括旧HWS 3.0.2/3.1的战争、同盟、制度演进与1918状态，只作为archive保存，不限制当前正式未来。

## 4. 1890制度性作者裁决

为避免现实历史模板或模型默认机制替作者决定架空结构，项目以`AUTHORIAL_WORLD_STRUCTURE_RESOLUTION_1890_v1.0`锁定四组关键Day-0结构：

- Central Europe：GER_CONF为奥地利永久主席的主权国家邦联；普鲁士是重大主权成员但不具固有领导权；RHE_SYS在邦联外；奥地利帝国保持国际主权，匈牙利为高自治内部王国。
- Italian Confederation：Savoy Italy、Murat South与Papal States为正式成员；Elba与San Marino为关联成员；厄尔巴永久中立不因邦联义务而被消灭。
- Elba：1890为Crown-led dualistic constitutional monarchy，处于1892责任内阁改革之前；Crown、部长副署、Representative Chamber、预算税收、军事和紧急权权限明确分离。
- Spain：Emanuele Filiberto di Savoia-Aosta为成年在位国王；实行西班牙本国宪制体系、部长副署与两院Cortes；不预写1890以后结盟或内阁演化。

## 5. HWS 3.5.0与Europe-1890 Capability

HWS 3.5.0的关键意义是把架空世界的制度语义交给通用模拟内核表达，而不是让世界设定迁就旧内核。其引入exact rational compound thresholds、成员数+权重联合门槛、affected-member affirmative consent、临时授权的exact-day expiry/ratification与可回放程序报告。

Europe-1890 Capability Pack经过EP-0—EP-10及后续Campaign Qualification Closure，最终v1.3.0成为`CAMPAIGN_QUALIFIED`。其资格面覆盖历史证据、ontology、外交、经济财政工业、军力、铁路港口供应、HWS integration、校准、red-team、动态参数/model forms、agency、institutional fidelity与actor perception。

## 6. v1.0 → v1.3资格演化

- v1.0.0：形成EP-10工程Release Candidate，但仍有living governance freshness、Day-0 executable initialization和外交/空间执行能力不足。
- v1.1.0：完成6,336个campaign-required executable fields、64-node transport、supply与外交operational abstractions，形成可执行静态Day-0；随后主治理发现动态参数/model form仍过度依赖Core defaults、actor行为同质、制度runtime与perception绑定不足。
- v1.2.0：完成77参数不确定性资格、10 model-form adjudication、agency与perception动态层；主治理继续复现三项hardening缺陷：ELB/ESP副署未真正要求affirmative consent、第一轮perception会为大量未初始化pair从true state生成认知、actor modal差异部分由roster/index jitter制造。
- v1.3.0：三项缺陷全部关闭。所有14,679 foreign actor-target pairs获得显式epistemic class；副署成为真正affirmative requirement；actor priors改为regime/actor-kind family + evidence shift + realization-level residual，不依赖roster index。随后正式获得`CAMPAIGN_QUALIFIED`。

## 7. Day-0 Actual Realization

Campaign Qualification以后，项目没有立即运行1891，而是先执行Day-0 Actual Realization Preparation。正式seed由HWS Core SHA、Capability Pack SHA与Campaign Qualification Acceptance SHA通过预先固定字符串和SHA-256导出，只有一个候选：

`209f9ad86f254624378d1f416394f26fe702f6e4a3bd86ac03c685b80f490620`

该seed没有截断，作为完整256-bit big-endian integer使用。precommit明确禁止seed shopping、parameter shopping、model-form shopping和post-Day0 outcome inspection。

Day-0 materialization产生：

- 77个parameter draws；
- 10个model-form selections；
- 585个actor residual draws；
- 7个group latents；
- future runtime draws：0。

固定Day-0硬状态不重抽，actor-local epistemic state不被真值替换，未来战争、危机、技术、死亡等随机过程不在Day 0预抽。

正式actual realization SHA-256：

`7516a2079050c2e5044c00bf2afc9209f162bea9cf28e07233d2632de5340ecd`

realized overlay SHA-256：

`cb11cf30a666a116867b2a5b92db9f5b48a22a67ad8d2eaa12d6abfb67a2875d`

## 8. Execution Identity与可复现性

正式Execution Identity：

`2188fdb0d87e4a55d713416586762e03009e57583f07846cf056254070a67356`

其绑定HWS 3.5.0、Capability Pack v1.3.0、Campaign Qualification Acceptance、Day-0 preparation authorization、realization policy precommit、seed、realized overlay、actor perception、launch config、campaign adapters与input hash tree。机器hostname、账号、wall-clock和本地路径不参与历史结果身份。

Input Hash Tree root：

`88fcd68e429937fb0102b6798fb49565fa159e860ed031decdb437fc159b514a`

Prelaunch checkpoint SHA-256：

`f60269a7a3ab045e9b28fb5cd0ea3ae1cdb4ab95ddc829b7effb53deb38204c0`

Launch config SHA-256：

`e4e5ff329789c18abc6f026b704d7363c8e2d8141e882f642ac4e83a42788b9e`

## 9. Pre-Launch验证

Day-1 Launch Package完成以下工程证据：

- package 42/42成员路径、bytes与SHA验证；
- mandatory prelaunch checks 21/21通过；
- negative controls 6/6 fail-closed；
- independent checks 12/12通过；
- Day-0 deterministic materialization byte-identical；
- native checkpoint restore回到相同Day-0 state；
- unauthorized launch probe在输出创建前fail closed；
- actual project ticks/events = 0/0；
- events at/after 1891-01-01 = 0；
- future outcomes inspected = false。

Main Governance Pre-Launch Review结论为PASS，release-blocking defect为0。

## 10. 仍然存在的“不确定”

Pre-Simulation Baseline并不声称1890世界已经没有未知。项目允许并保留：证据不足的历史细节、actor-local belief uncertainty、qualified parameter distributions、未来runtime stochastic processes以及不影响启动资格的OPEN_EVIDENCE/冲突。项目完成的标准是未知被正确分类和约束，而不是人为把未知消灭。

## 11. 当前绝对停止线

本基线建立时：

`actual_project_tick_count = 0`  
`actual_project_event_count = 0`  
`simulation_1891_plus = NOT_STARTED`  
`launch_authorization = NOT_GRANTED`  
`canonical_freeze = DISABLED`

任何正式1891运行必须在本基线被作者接受/冻结后，通过单独的`DAY-1 LAUNCH AUTHORIZED`治理记录启动。


---

# 厄尔巴岛世界系统架构
## HWS 3.5.0 × Europe-1890 Capability × Actual Realization

**版本：** v1.0  
**基线：** `ELBA_WORLD_PRE_SIMULATION_BASELINE_v1.0`

## 1. 七层架构

项目可以按七层理解：

1. **Foundational Canon Layer**：1814—1890已经发生的历史与禁止项。
2. **Evidence / Provenance Layer**：source、claim、evidence strength、conflict、uncertainty、reality inheritance。
3. **World Capability Layer**：政治制度、外交、经济、财政、工业、军力、空间、交通、补给、actor与perception。
4. **HWS Core Layer**：通用因果机制、调度、随机网关、制度程序、trace、replay/checkpoint。
5. **Actual Realization Layer**：在不查看未来的前提下，将qualified uncertainty实例化为本次正式实验唯一初始实例。
6. **Execution / Trace Layer**：Day-1以后正式Detailed运行、事件、状态转移、checkpoint与replay。
7. **Canon Governance Layer**：Independent Audit、Robustness、Freeze Gate与Canonical Timeline。

## 2. 数据流

```text
Foundational Canon / Authorial Resolution
                ↓
      Evidence + Reality Inheritance
                ↓
       Europe-1890 Capability Pack
                ↓
            HWS 3.5.0 Core
                ↓
    Day-0 Actual Realization Precommit
                ↓
     Seed + Draw Trace + ExecutionID
                ↓
       Pre-Launch Checkpoint / Config
                ↓
        [AUTHOR DAY-1 LAUNCH GATE]
                ↓
      HWS Detailed Actual Realization
                ↓
Trace → Replay → Audit → Robustness → Freeze
```

## 3. Canon与Capability的边界

Foundational Canon告诉系统“1890-12-31世界已经是什么”；Capability Pack告诉系统“这个世界在政治、经济、军事、空间和认知上怎样具备可运行能力”；HWS告诉系统“这些状态在一般机制下怎样变化”。任何Capability或HWS方便性都不得向上游倒灌成Canon事实。

## 4. Actor与Institution

项目区分person、office、institution、actor与authority edge。actor的行为参数不由国家名字或列表顺序制造差异，而由role/regime family、证据约束的country shift与realization-level residual组成。制度程序以正式authority结构约束：例如厄尔巴Crown + ministerial countersignature + Chamber，西班牙King + PM + bicameral Cortes，GER_CONF复合门槛与affected-member consent。

## 5. True State与Perceived State

系统把structural true state与actor-local epistemic state分离。所有campaign-material foreign actor-target pairs均有显式epistemic class；不允许缺失pair在第一轮更新中自动读取target true state。`INACCESSIBLE`只有在合格information path/event存在时才能变化。

## 6. RNG与不确定性

Prelaunch RNG使用语义地址而非遍历顺序；future runtime使用HWS冻结的RNG gateway。正式顶层seed为：

`209f9ad86f254624378d1f416394f26fe702f6e4a3bd86ac03c685b80f490620`

Day-0只抽取需要“一次性实例化”的parameter、model form、actor residual与group latent；未来随机过程保留到实际运行时按语义地址产生。

## 7. Execution Identity

Execution Identity `2188fdb0d87e4a55d713416586762e03009e57583f07846cf056254070a67356` 是正式历史实验的技术身份证。它使未来Detailed Trace与replay能够证明“使用的是哪一个Core、哪一个Pack、哪一个seed、哪一个overlay和哪一组adapter”。

## 8. Launch Guard

当前Launch Config为`READY_BUT_NOT_AUTHORIZED`。没有独立作者授权，launcher必须在Core construction / output creation前fail closed。该门槛用于保证工程“准备完成”与治理“允许开始”是两个不同状态。

## 9. Canonization路径

正式推演输出首先只是actual realization history。只有经过完整trace、可重复replay、独立审计、鲁棒性分析和Freeze Gate，才允许写入Canonical Timeline。这样既保留随机历史的开放性，也保留项目史学的可审计性。


---

# 厄尔巴岛世界工程史与方法论
## 从旧世界线到可审计历史生成系统

**版本：** v1.0  
**定位：** 项目工程档案，不替代Canon事实文件。

## 1. 初始阶段：丰富世界线与早期模拟

项目早期已经拥有1814三项分叉、厄尔巴拿破仑王朝、缪拉南意大利、另一条德意志—奥地利秩序以及延伸到1918的旧世界线，也存在HWS 3.0.2 / 3.1等模拟成果。其主要不足并非“内容太少”，而是作者预写历史、旧模拟输出、世界设定、定量状态和当前主线authority没有完全分离。1891—1918既像未来Canon，又像旧模拟轨迹，容易产生反向污染。

## 2. 方法论重构：1890成为真正边界

项目随后确立最关键的治理原则：1814—1890是人工Foundational Canon；1891-01-01以后不再由作者预写。旧1891—1918完整轨迹全部降为archive。此举把项目从“维护一条已写好的架空年表”转换为“建设一个能产生开放历史的实验系统”。

随之形成Extraction & Adjudication、Foundational Canon与Day-0 Boundary State。UNKNOWN被正式保留；现实历史数据必须通过Reality Inheritance审查；1892以后制度与1918装备不得倒灌1890。

## 3. Europe-1890 Capability Program

Roadmap v2将能力建设拆为EP-0—EP-10：Architecture & Qualification、Historical Evidence、Political/Institutional Ontology、Diplomacy、Economic/Fiscal/Industrial、Military、Spatial/Operational、HWS Integration、Calibration、Red-Team/Audit与Release Gate。

两个vertical slice具有方法论作用：VS-1用厄尔巴验证“不填UNKNOWN、不把1892制度倒灌”；VS-2用中欧复杂主权体系检验HWS能否表达真正的制度语义。

## 4. 作者裁决从证据层分离

EP-2暴露出一些问题无法由现实史料决定：GER_CONF究竟是什么、AUT/HUN权限怎样、RHE_SYS是否主权、Italy Confederation权限、Elba 1890宪制、Spain王位。项目没有让模型根据“历史合理性”偷偷替作者选择，而是生成`AUTHORIAL_WORLD_STRUCTURE_RESOLUTION_1890_v1.0`，并要求这些选择进入project-authority provenance，而不是冒充独立历史证据。

## 5. HWS 3.4.1 blocker与3.5.0

当GER_CONF正式接入HWS 3.4.1时，世界结构第一次反过来检验模拟内核。3.4.1不能同时表达weighted threshold + member-count threshold、动态affected-member affirmative consent和exact-day emergency expiry/ratification。项目选择升级通用Core，而没有修改GER_CONF去迁就程序。

HWS 3.5.0因此加入compound institutional semantics，并在独立工程与治理审查后成为`FROZEN AUTHORITATIVE CORE`。这形成了重要原则：**world model defines simulator requirements; simulator convenience does not define world history.**

## 6. Candidate v1.0：工程RC不等于Campaign Ready

EP-1—EP-10完成后出现v1.0.0 Release Candidate。包的工程完整性通过，但主治理发现living authority文档仍保留旧HWS 3.4.1/旧EP队列，同时Day-0 numeric executable interfaces几乎没有建立，外交对象也未真正可执行。于是RC没有被误当作Campaign Qualification。

由此形成两条经验：

- validator不仅要检查文件是否一致，还要检查“living governance是否语义新鲜”；
- fail-closed是正确安全状态，但“全部blocked”不是campaign completion。

## 7. Candidate v1.1：静态世界可执行

v1.1完成6,336个campaign-required fields，建立64-node transport、relative supply、外交operational abstractions与HWS静态state。此时Day-0已经能装入机器，但主治理继续追问“推动状态变化的机制和actor是否也具备历史资格”。

检查发现77参数、10 model forms仍大面积等于Core defaults；government/military/opposition profile过于同质；ELB/ESP/AUT-HUN等runtime制度与authorial authority之间仍有差距；actor perceptions不足。

## 8. Candidate v1.2：动态资格建立

v1.2构建583项dynamic qualification surface，覆盖77参数、10 model forms、192 primary actors、233 perception states、authority graph与campaign adapters，并完成synthetic non-project dynamics与robustness测试。

主治理又用具体反例发现三项语义缺陷：部长副署只是参与而非affirmative consent；大量未初始化foreign pair在第一轮perception update从true state产生；actor modal profile存在alphabetical/index jitter。三项都能在真实v1.2 bytes上复现，因此被定义为targeted hardening，而不是“继续泛化优化”。

## 9. Candidate v1.3：定向硬化与Campaign Qualification

v1.3真正关闭三项缺陷：ELB/ESP副署变为必需affirmative procedure；14,679 foreign actor-target pairs完整分类，第一轮不再创建未经授权的新pair；actor priors改为roster-invariant hierarchical family prior。新增validator在v1.3上6/6通过，在exact v1.2上0/6通过，证明测试能区分缺陷版本与修复版本。

主治理最终建议授予Campaign Qualification，作者随后通过独立acceptance record把`CAMPAIGN_QUALIFIED`授予精确SHA `114b8f2037a1194f2886c769df7efde7c890e14c2770341283a2a1b2b793055d` 的v1.3 artifact，而不是授予某个账号或模型实例。

## 10. Day-0 Actual Realization Preparation

Campaign Qualified之后仍未运行1891。项目先预提交realization policy，把seed从不可变Core/Pack/Acceptance SHA中确定，明确禁止future peek与seed shopping，再materialize一次性parameter/model/actor uncertainty，保留actor epistemic state与future runtime stochastic processes。

这一阶段形成正式Actual Realization、ExecutionID、input hash tree、prelaunch checkpoint与launch config，并通过21/21 mandatory、6/6 negative、12/12 independent checks。

## 11. Pre-Launch Freeze Point

Day-1 Launch Package v1.0.0已经READY，Main Governance Pre-Launch Review为PASS，但launch authority仍是`NOT_GRANTED`。因此项目在正式历史发生前建立本`ELBA_WORLD_PRE_SIMULATION_BASELINE_v1.0`。

这是重要档案分界：此前的工作是建设历史实验；此后的工作将是运行、观察、审计并在Freeze Gate后写入Canon。

## 12. 可复用的大型项目经验

### 12.1 Authority与Artifact分离
决定“什么有权”与“文件里写了什么”分开。状态提升通过acceptance sidecar绑定不可变SHA，不为改状态重新打包。

### 12.2 UNKNOWN不是失败
未知若被显式登记、带不确定性和执行语义，可以是合格状态；真正危险的是隐藏默认值。

### 12.3 Negative Control比“全绿”更有信息
一个validator若无法让旧缺陷版本失败，它的绿灯价值有限。v1.3对exact v1.2的6/6 expected-failure是典型例子。

### 12.4 Anti-Loop治理
普通工程问题由Work自治修复；只有Canon冲突、真正Core blocker、不可约作者选择或最终release gate才返回主治理。这样避免多人/多账号手工传话和反复patch。

### 12.5 Archive不等于Authority
旧世界线、旧HWS、旧candidate全部保存，因为它们记录工程史、失败模式和来源；但它们不再拥有current authority。

### 12.6 先冻结实验，再观察结果
Realization policy、seed与Execution Identity在1891运行前确定，防止后验挑选。项目由此保留真正的开放历史性质。


---

# 厄尔巴岛世界档案、版本与Canon治理政策 v1.0

## 1. 目标

本政策用于保证未来几十次realization、HWS升级、Capability扩展和Canon冻结以后，项目仍能回答四个问题：某文件当时是什么；它是否拥有authority；它为什么被取代；某条历史究竟来自作者、证据、模型还是正式冻结的actual realization。

## 2. 四种状态

- `CURRENT_AUTHORITY`：当前主线具有正式治理权的artifact。
- `SEALED_DEPENDENCY`：作为当前authority运行依赖、不得静默修改的精确bytes。
- `SUPERSEDED_ARCHIVE`：曾经有效或曾作为candidate使用，现已被新版本取代。
- `NON_CANONICAL_REALIZATION_ARCHIVE`：实际运行或实验结果，但未通过Freeze Gate。

Archive不能通过“文件较新”“修改时间更新”重新获得authority。

## 3. 版本规则

同一个版本号必须绑定同一组bytes。若内容改变，必须形成新版本；若只是治理状态改变，则保留原artifact，通过独立acceptance/authorization record绑定其SHA。

## 4. 运行档案

未来每一次正式actual realization必须拥有独立目录/包，至少保存：ExecutionID、输入manifest、seed/RNG contract、Detailed Trace、checkpoint、replay report、independent audit、robustness、Freeze decision。只有Freeze decision为ACCEPT的结果进入Canonical Timeline。

## 5. Canon变更

Foundational Canon原则上冻结。发现真正矛盾或证据导致必须纠正时，不得在Capability Pack或simulation state中偷偷改动；必须创建Canon勘误/新版本并重新验证所有下游依赖。

## 6. 本基线的未来地位

一旦作者正式接受`ELBA_WORLD_PRE_SIMULATION_BASELINE_v1.0`，本包将永久表示第一次正式1891运行之前的项目状态。未来不得用模拟结果回写或重建本包。即使后续出现v1.1、v2.0项目档案，本v1.0仍作为原始pre-simulation freeze保存。


# ADR索引

- **ADR-001 — 1890-12-31作为人工Canon最终边界**：决定：1814—1890由Foundational Canon治理，1891-01-01起历史开放给HWS actual realization。
- **ADR-002 — 旧1891—1918世界线降为Archive**：决定：旧HWS 3.0.2/3.1及1918 legacy state只保留来源、比较和工程史角色。
- **ADR-003 — 采用Reality Inheritance而非现实历史默认继承**：决定：现实候选必须经过divergence-impact review进入KEEP/MODIFY/REJECT/UNKNOWN。
- **ADR-004 — UNKNOWN与fail-closed**：决定：缺失状态显式UNKNOWN/interval/distribution；不得missing→0或provisional→exact。
- **ADR-005 — HWS Core与Europe Capability Pack分离**：决定：Core只提供通用机制，Europe-1890专用历史知识与adapter位于Capability Pack。
- **ADR-006 — Authorial Decision与Historical Evidence分离**：决定：作者锁定的架空结构进入project-authority provenance，不冒充独立历史证据。
- **ADR-007 — HWS 3.5.0升级以支持compound institution semantics**：决定：为GER_CONF等结构加入exact conjunctive thresholds、member-count、affected-member consent与temporary authorization lifecycle。
- **ADR-008 — Sealed bytes与Governance Acceptance分离**：决定：候选包通过后不重打包改状态；acceptance record绑定既有SHA。
- **ADR-009 — Campaign Qualification不是EP-10完成的同义词**：决定：只有静态初始化、外交空间、动态参数/model form、agency、institution、perception与robustness等campaign surface关闭后才授予资格。
- **ADR-010 — Actor Perception与True State分离**：决定：actor-local epistemic state必须显式建模，未观察外国状态不得在第一轮更新中直接读取truth。
- **ADR-011 — 禁止Seed Shopping与Future Peek**：决定：official seed在运行前由不可变artifact身份导出；禁止看1891+结果后重选seed/参数/model form。
- **ADR-012 — Actual Realization与Benchmark/Ensemble分离**：决定：synthetic、stress、ROM、medoid、benchmark永远不是正式actual project realization。
- **ADR-013 — Pre-Launch Freeze Point与独立Day-1授权**：决定：Launch Package READY后强制停机；建立Pre-Simulation Baseline，再由作者单独授权Day-1。
- **ADR-014 — 模拟输出需Freeze Gate后才成为Canon**：决定：Actual Realization结果必须经历Detailed Trace、replay、independent audit、robustness与Freeze。
- **ADR-015 — Deprecated不删除，Archive不等于Authority**：决定：旧版本、失败candidate和旧worldline永久保存，但通过authority registry显式标注superseded。

# 基线核验摘要

- HWS 3.5.0 SHA-256：`75a1eb96b2d0f3443e969dd1689abb960b4f925bcc16d34c99e41340c3f723af`
- Capability Pack v1.3.0 SHA-256：`114b8f2037a1194f2886c769df7efde7c890e14c2770341283a2a1b2b793055d`
- Day-1 Launch Package v1.0.0 SHA-256：`344ef5235b3479c7a695cf6de988725434b91bf4778455f6703b469788912f0b`
- Actual realization seed：`209f9ad86f254624378d1f416394f26fe702f6e4a3bd86ac03c685b80f490620`
- Execution Identity：`2188fdb0d87e4a55d713416586762e03009e57583f07846cf056254070a67356`
- Actual project ticks/events：`0 / 0`
- Day-1 Launch：`NOT_GRANTED`
- Canonical Freeze：`DISABLED`
