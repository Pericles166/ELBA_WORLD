# EHS ARCHITECTURE AND DATA BOUNDARIES v1.0

## 1. 位置
EHS 是 ELBA_WORLD 总架构第十层内部的独立史学子系统。第1—9层继续负责世界构建、执行与 Canon；EHS 只消费已获得相应资格的上游信息。

## 2. 逻辑子层

10A. **Canonical Reality Interface** — 只读接收 Canon 与 Canonical Timeline；保留事实资格，不赋予史家知识资格。  
10B. **Historical Observability / Source Ecology** — 描述事实可能留下什么痕迹、谁能观察、怎样记录、传播、保存/毁损、何时开放。  
10C. **Evidence Horizon Reconstruction** — 在指定 historiographical present 下形成史家可获取证据集合。  
10D. **Research Agenda** — 维护问题、过程、事件研究线索；允许 dormant / watching / active。  
10E. **Historian-Analyst** — 形成 claims、source criticism、rival interpretations、机制与尺度分析。  
10F. **Horizon & Actor-Horizon Review** — 后见/行动者视野双重约束；执行 Horizon Sensitivity。  
10G. **Historiographical Red-Team** — 攻击解释。  
10H. **Synthesis Adjudication** — 决定 Chronicle / Analytical / Mature Synthesis / No Synthesis。  
10I. **Writer Firewall** — 只输出批准的 synthesis packet。  
10J. **Literary Composition** — 写作。  
10K. **Literary Editorial Review** — 独立反 AI / 文学质量编辑。  
10L. **Revision & Historiography Registry** — 保存 edition、horizon、supersession，不删除旧解释。

## 3. 四类数据域

### O-domain: Ontology / Canonical Reality
允许：Canon fact、event chain identity、qualified historical-semantic constraints。  
禁止直接交给 Writer。

### E-domain: Evidence / Historical Knowledge
只允许经 Source Ecology + evidence horizon 得到的材料。每一项必须有获取渠道、时间、证据强度、精度和可能偏差说明。

### A-domain: Analysis / Historiography
Historical questions、claims、rival interpretations、causal/process reasoning、periodization、horizon sensitivity、Red-Team。

### N-domain: Narrative
只允许经过 synthesis adjudication 后明确批准的历史命题、上下文、细节和叙事限制。

O → E → A → N 只允许按契约下行；禁止 N 反向修改 Canon，禁止 O 绕过 E/A 直接进入 N。

## 4. Writer Firewall
Writer 输入 packet 只允许：
- synthesis_id / edition / subject scope；
- historiographical thesis；
- selected claims；
- narrative-approved evidence-backed detail；
- actor-context statements approved for prose；
- narrative precision for quantitative material；
- causal relationships with allowed strength；
- periodization used by this synthesis；
- exclusions / forbidden claims；
- literary profile。

Writer packet 禁止字段语义：`raw_state`, `raw_events`, `rng`, `seed`, `latent_preference`, `actor_perception_truth`, `robustness_branch`, `controller`, `fail_closed`, `sha256_inventory`, `proposal_count_dump`, `all_canon_facts`。

## 5. 访问模型
- Historian-Analyst：可在隔离工作区查看 O-domain，但必须生成 E/A-domain artifacts；不能把 O-domain 原样转交 Writer。
- Red-Team：可查看研究 dossier 与必要的 O/E-domain 证据以挑战解释。
- Writer：只能查看 N-domain synthesis packet。
- Literary Editor：可查看 Writer draft + N-domain packet；默认不查看 raw HWS。
- Project Author：可按需访问任何项目档案，但日常不承担史学筛选。

## 6. EHS 与 HWS 3.5.0
EHS v1.0 不改变任何 simulation primitive。EHS 对 Source Ecology 的首版实现是**史学可观察性模型/研究接口**，不是把每份档案生成过程植入 HWS。

未来若某项 source-production 机制必须内生影响世界（如战争焚毁档案、保密法改变可访问性、统计机构改革改变行政能力），优先评估 Capability Pack 是否能表达；只有通用机制确实缺失才提出 HWS Core change。

## 7. Fail states
以下情况禁止进入 Writer：
- no historical question；
- evidence horizon 未声明；
- claim 依赖 model-only truth；
- causal thesis 无 rival interpretation review；
- period boundary 仅来自 calendar convenience；
- high horizon sensitivity 且未说明为何仍适合写作；
- Red-Team material objection 未解决；
- synthesis status 不是 `MATURE_SYNTHESIS`（除非产品明确是 Chronicle/Analytical History）。
