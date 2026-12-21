# ELBA_WORLD OFFICIAL HISTORICAL TRANCHE PRODUCTION LOOP v1.0

**状态：ACTIVE CURRENT PRODUCTION SOP**  
**Author decision:** `ELBA_WORLD_PROJECT_AUTHOR_TRANCHE_WORKFLOW_DECISION_v1.0.json` / `5b936557be36b6a3d7511ec7a74a80ba815fc732a7ee9a477824ea5a3a4f80ac`  
**Standing delegation addendum:** `ELBA_WORLD_MAIN_GOVERNANCE_STANDING_DELEGATION_ADDENDUM_v1.1.json` / `90d98016f479ba74e28b04ba8690b52adc253c056305618388c73e3985c4c844`

## 1. 核心原则

`MONTH` 继续是 HWS 的原子执行单位；`OFFICIAL_HISTORICAL_TRANCHE` 成为 Project Author 的常规交互单位。

这意味着一个 tranche 仍严格执行：

`month 1 -> immutable checkpoint -> month 2 -> immutable checkpoint -> ...`

但中间不要求 Project Author 上传、批准、重新导入 authority 或等待 Main Governance。

## 2. Tranche authority

一个 tranche authority 必须：
- 有明确 start/end month、start boundary 与 hard-stop boundary；
- 绑定当前冻结 Canon checkpoint；
- 绑定 active standing delegation + 本 addendum；
- 限定有限月份数量；
- 禁止 automatic retry、reroll、outcome selection、Canon self-grant；
- 要求每个内部月份派生唯一 child authority / child job；
- 一个 child month 只允许一次实际 invocation；
- 禁止跨越 tranche end。

第一次 production rollout 最多6个月；第一次 tranche 经 postrun qualification 后，Main Governance 可在基础设施无实质变化时签发最长12个月 routine tranche。

## 3. 执行

Project Author/local user 只进行一次明确启动。

Tranche Controller 对每个月：
1. 验证前一 checkpoint identity；
2. 从 parent authority + 前一实际 checkpoint **确定性派生** child month authority/job；
3. 调用现有 qualified `hwsctl 1.1.0 run-job`；
4. 接受且仅接受单次成功 invocation；
5. 验证 checkpoint chain；
6. 若通过，自动进入 tranche 内下一个月。

Routine warning 不停止 tranche。技术/完整性/authority错误立即停止；不 retry。

## 4. Canon

Tranche 内实际输出的地位是：

`IMMUTABLE_OFFICIAL_ACTUAL_OUTPUT_PENDING_TRANCHE_FREEZE_GATE`

它们不能 reroll，也不在中途自行成为 Canon。

Tranche 完成后，Main Governance 一次性审计整条链。允许：
- 整批通过；
- 合格前缀 Freeze；
- 从最早 material issue 起 quarantine dependent tail。

不得因为后续结果“不好看”而选择性冻结或替换月份。

## 5. AI Review / EHS

GUI 在 tranche 成功结束时只生成 **一份 compact tranche AI Review**。它包含：
- parent + child authority chain；
- 每月 RESULT / invocation / small trace evidence；
- final cumulative raw output；
- month boundary/index；
- 每月 event delta slices。

Main Governance 一次性完成：
- replay / authority / semantic / quantitative / robustness audit；
- Freeze/Canon；
- Author Canon Brief；
- EHS delta / Research Agenda；
- deep historiographical trigger review。

`GENERAL_HISTORY` 不按 tranche 强制生成；仍由 EHS maturity 决定。

## 6. Author attention discipline

正常 production 的目标交互是：

`一次启动 -> 一次上传 -> 一次 Canon 导入`

只有真正 reserved author issue 才打断 Project Author。
