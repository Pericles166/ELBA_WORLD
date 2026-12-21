# EHS ENGINEERING IMPLEMENTATION AUDIT v1.0

## 1. 设计目标
把理论变成**数据权限、产品契约、工作流阻断和可审计失效状态**，而不是把哲学名词写成 prompt 装饰。

## 2. 理论 → 工程控制映射

| 理论/纪律 | 工程控制 |
|---|---|
| Canon truth ≠ historian knowledge | O/E domain separation；Source Ecology required |
| situated historian | research record requires historiographical present/horizon |
| actor horizon | actor_horizon_check + model-only latent firewall |
| retrospective knowledge | explicit retrospective horizon; later Canon beyond horizon rejected |
| question-driven history | no research dossier without research_question_id |
| selectivity | selected_claims required; no all_canon_facts in writer packet |
| absence meaningful only conditionally | absence_claim requires expected mechanism/risk reference |
| precision discipline | ontic/evidential/narrative precision fields |
| causal discipline | mechanism + rival explanation fields |
| periodization not Canon | periodization tagged HISTORIOGRAPHICAL, revisable |
| Horizon Sensitivity | comparative horizon memo, reasoned status not score |
| no final history | edition/supersession registry |
| AI intermediate text ≠ finding | proposal status default; promotion requires adjudication |
| literature separate | writer packet + Literary Editorial Review |

## 3. Machine contracts
`schemas/` 定义七类核心 records。`reference/ehs_validate.py` 额外执行跨 schema 纪律：
- MATURE synthesis 必须有 Red-Team PASS；
- Writer packet 禁止 raw/latent/robustness/controller fields；
- evidence 不能以 MODEL_ONLY 支持 public historical claim；
- research question 必须声明 horizons；
- maturity 禁止 numeric score。

## 4. v1.0 不做什么
- 不自动生成史料；
- 不让 LLM 自己伪造 archives；
- 不自动决定“某月就是一个时期”；
- 不自动给成熟度打分；
- 不运行 HWS；
- 不改 Canon；
- 不批准 March。

## 5. Qualification scope
EHS v1.0 是 downstream methodology/control system，因此进行的是：
- schema validation；
- positive/negative policy tests；
- Writer Firewall tests；
- package manifest integrity；
- HWS non-interference assessment。

它不需要 Windows numerical requalification 或 HWS Core qualification。

## 6. 下一阶段（不自动执行）
- 建立真正的 Europe-1890 Source Ecology baseline；
- 选择首批 research questions 的 evidence model；
- 未来在 GUI 增加 Historiography 页面；
- 只有证实 world-internal source systems 需内生模拟时，才提出 Capability/HWS change。
