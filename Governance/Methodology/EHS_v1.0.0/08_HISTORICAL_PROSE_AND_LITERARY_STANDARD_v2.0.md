# HISTORICAL PROSE AND LITERARY STANDARD v2.0

**状态：** ACTIVE CURRENT PROSE & LITERARY STANDARD  
**Supersedes:** `HISTORICAL_PROSE_STYLE_STANDARD_v1.0` in current methodology scope；v1.0 原 bytes 保留。

## 0. 根本修正
v1.0 把任务表述为“事实/Canon确定后如何转写”。v2.0 明确：**Writer 不从 Canon 开始。** Writer 只在 EHS 已形成 research question、historiographical thesis、selected claims 与 narrative-approved details 后工作。

> 史学决定为什么写、写什么；文学决定怎样让这种理解值得被读。

## 1. Writer 输入纪律
允许输入：EHS synthesis packet。  
禁止：raw HWS、全部 Canon dump、latent state、技术审计、proposal count、robustness branch、SHA、治理过程。

如果 Writer 觉得“材料不够写”，不得自己回上游找数据凑字；应返回 `INSUFFICIENT_NARRATIVE_MATERIAL_FOR_THIS_FORM`。

## 2. 文学目标
正式通史应具有：
- 判断力而非方法论碎碎念；
- 选择能力而非数据全收录；
- 不同尺度之间的自然推进；
- 具体历史对象的重量，而非抽象名词堆叠；
- 长短句、段落密度、信息释放随对象变化；
- 允许停顿、略写、跳过；
- 结尾来自历史关系真正达到阶段性闭合，不强造金句。

## 3. 禁止“后台思考泄漏”
除非史学争议本身是正文对象，避免：
- “更稳妥的描述是”；
- “现有材料不足以…”反复出现；
- “能够确认的是…”作为常用段首；
- “这并不意味着…”作为自动保险句；
- MODEL/Canon/governance 元语言。

不确定性应通过句子强度、范围、动词和具体证据自然体现，而不是每段展示 epistemic scratchpad。

## 4. AI 文体指纹（高级审查）
Literary Editor 必须主动识别：
- 每段 `claim → qualification → caution → summary`；
- 标题结构过度对称；
- 每节强制总结；
- 每段最后一句抽象升华；
- 句长/段长异常均匀；
- 重复“连续性/分化/秩序/调整/尺度/边界”等抽象词替代具体历史；
- 为了显得谨慎而解释读者已经知道的事情；
- 为了显得有深度而制造“平静但并非静止”“历史的截面”之类空洞转折；
- 不敢删掉无关事实；
- 开头先概括整篇、结尾再复述整篇的模型式双重摘要；
- 过分依赖二元句式（不是A而是B、并非X而是Y）；
- 无自然叙述动力时强造“转折/伏笔/节奏”。

## 5. Absence 与负事实
默认不写普通“没有战争/没有危机/未被侵犯”。只有当 absence 是问题的一部分，例如战争高度可能却被机制阻止，才写，并解释为何“没有发生”本身需要解释。

## 6. 数字与量化史
数字出现需满足至少一项：
- 改变尺度感；
- 支撑关键比较；
- 是争议核心；
- 允许读者理解结构变化；
- 具史料可信度且精度适当。

不满足则删。Narrative precision 服从史料与论证，不服从 HWS 内部位数。

## 7. 人物、制度、场景
- 不虚构心理、对话、天气、动作细节；
- 有证据时可使用具体人物语言、决策和场景；
- 制度不是“国家机器继续运转”的抽象盒子，应写它如何塑造真实行动；
- 人物通过连续行动与证据显形，不通过 HWS 参数人格化。

## 8. 文章结构
不要求固定四节、固定月度标题、固定总分总。结构可以按：
- event sequence；
- problem development；
- competing centers of action；
- structure → conjuncture → event；
- thematic braid；
- biography/process intersection。

章节标题是史学解释的一部分，不是模板槽位。

## 9. General History 的声音
低可见度、成熟、直接、有判断；不是作者自我表演，也不是“AI谨慎声明机”。允许复杂句和高信息密度，但避免行政报告式名词化。

## 10. 两阶段编辑
### Historiographical acceptance（写作前）
确保 synthesis 本身成立。

### Literary Editorial Review（写作后）
编辑只判断文字质量与忠实表达：
- 是否像真正完成的历史文章；
- 是否有 AI 纹理；
- 是否可以删三分之一而变好；
- 是否在该详写处详写、该略写处略写；
- 是否拥有自然节奏和篇章气量。

编辑可判：`PASS / REWRITE / RESTRUCTURE / RETURN_TO_HISTORIOGRAPHY`。

## 11. 最高原则
1. 史学不成熟，不写成熟通史。
2. 没有问题，不强制作文。
3. 真实不等于值得写。
4. 精确不等于严谨。
5. 谨慎不等于把谨慎过程写给读者。
6. 文学性不扩大事实权限。
7. 写得“像历史”不等于完成了历史研究。
