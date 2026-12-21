# ELBA WORLD V3 Epistemological Foundation Review

**文件名：** `ELBA_WORLD_V3_EPISTEMOLOGICAL_FOUNDATION_REVIEW_v1.0.md`  
**版本：** 1.0  
**日期：** 2026-08-21  
**文档性质：** 认识论、方法论与架构哲学基础评审  
**状态：** Research Review / Non-Implementation / Non-Canon  
**适用对象：** ELBA WORLD V3 及其历史世界系统（HWS）、治理与史学产品层  

> **权限与边界声明**  
> 本文不设计实现、不修改工程、不提出代码方案，也不创设新的 Foundational Canon。本文综合学术文献、典型项目实践与已审阅的 ELBA 项目权威材料，提出一套可供后续作者与治理程序审议的认识论基础。本文中的“ELBA 提案”只有在被项目权威明确接受后，才可能成为约束。

## 判定标签

全文使用三个标签，避免把文献共识、学界争论和项目提案混为一谈：

- **[E｜学界基线]**：在相关领域已形成稳定、广泛使用的观点或方法；不表示没有异议。
- **[D｜争议问题]**：学界存在持续、实质性的理论或实证分歧。
- **[P｜ELBA 提案]**：本评审依据 ELBA 目标提出的规范性适配；不是学界共识，也不是现行 Canon。

## 研究范围与方法

本评审覆盖历史解释、因果性、反事实与叙事；global history、world history 与 world-systems analysis；Annales 与多重历史时间；cliodynamics 与复杂系统；agent-based modeling（ABM）及分辨率；数字人文、历史数据库与 computational history；以及 AI 作为史学认识参与者的问题。方法上采用概念分析、跨学科文献综合、典型项目比较和 ELBA 内部约束一致性检查。重点参照的实践包括 Seshat Global History Databank、World Historical Gazetteer、CIDOC CRM、W3C PROV、TEI、Sugarscape、Artificial Anasazi、Living with Machines、Transkribus 与 Ithaca。

---

# 1 Executive Summary

## 1.1 总结论

**[P] 一个系统只有在成为“可持续地产生历史、留下不完备痕迹、并允许有约束的事后解释的社会—物质世界”时，才达到“历史世界”的最低充分条件。** 它不能只是一套设定、一个事件随机发生器、一座历史数据库、一条因果模型或一台叙事生成器。历史世界首先必须能够发生有继承性的变化；其次，行动者必须在有限知识下行动；再次，变化必须通过可追溯的因果路径发生；最后，已经发生的世界、当时人所知的世界、留下来的记录和后来史家所解释的世界必须保持不可消除的区分。

本文将“历史世界”定义为：

> **一个具有时间继承、关系性空间、多层行动者、制度与物质约束、有限信息、内生变化、显式外部接口、多重时间尺度、偶然性、观察损失和可审计史学解释能力的人工社会—物质系统。**

这里的“世界”不是覆盖所有地点、所有人物和所有事物的无限细节，而是**对研究范围内一切具有重大因果后果的关系、边界输入和反馈保持责任**。这里的“历史”也不是事件清单，而是不可逆继承、路径依赖、行动、结构、偶然性、证据缺失与回顾性解释共同构成的过程。

## 1.2 历史世界的八项最低充分条件（回答 A）

八项条件必须联合满足；它们是资格门槛，不是“越多越好”的性能指标。

| 编号 | 最低充分条件 | 不满足时系统退化为 |
|---|---|---|
| MSC-1 | **时间继承与不可逆性**：先前状态约束后续可达状态；承诺、损耗、记忆、声誉、人口与制度改变会留下后果。 | 无历史的静态设定或可随时重置的沙盘 |
| MSC-2 | **关系性、多层本体**：人、组织、制度、人口、物质能力、空间、网络与环境之间存在可变关系。 | 实体目录或国家属性表 |
| MSC-3 | **情境化行动能力**：行动者基于其所能感知、相信和误解的世界作出选择，而非读取全局真值。 | 全知优化器或作者木偶 |
| MSC-4 | **作用域内的因果生成与闭合**：重大变化由先前状态、行动、制度、物质约束、随机过程或显式外部输入产生。 | 无来源的事件生成器或作者驱动剧情 |
| MSC-5 | **多重时间尺度与跨尺度反馈**：事件、局势周期和长时段结构能够相互限制并相互改变。 | 单一 tick 的机械编年或不变结构论 |
| MSC-6 | **关系性的世界性**：跨边界流动、依赖、冲击与断联均可产生后果；国家不是自足容器。 | 并列的国家沙盒，而非世界 |
| MSC-7 | **真实偶然性与受约束反事实**：未来不是从起点逻辑地预写；存在不止一条历史上可行的路径，但路径受既有条件约束。 | 目的论重演或任意“如果”小说 |
| MSC-8 | **世界—观察—证据—解释分层**：发生之事、当事人认知、留下的记录与后来叙述相分离，并保留来源、不确定性与沉默。 | 把模型输出直接冒充史实的合成编年史 |

这八项条件中的“最低”意味着：不要求把每个个体、每一日或每一种商品显式化；“充分”意味着：一旦八项均满足，系统已具有产生历史世界的基本认识论资格，随后才讨论覆盖度、逼真度、解释力和史学质量的等级。

## 1.3 A—F 的直接结论

| 问题 | 结论 |
|---|---|
| **A. 最低充分条件是什么？** | MSC-1 至 MSC-8 联合构成最低充分条件。事件数量、文本长度、地图面积或变量数量都不是资格标准。 |
| **B. 哪些实体必须存在，哪些可抽象？** | 必须存在的是具有独立因果作用、记忆、权限、信息过滤、跨尺度中介或反事实差异的实体类别；没有上述作用的对象可聚合，但须保存其对外接口、分布差异、不确定性和守恒后果。 |
| **C. 什么叫因果闭合？** | 不是“世界里没有外部”，而是“没有未声明的重大原因和未结算的重大后果”。外部冲击可以存在，但必须经声明的边界接口进入，并允许反馈。 |
| **D. 如何确定分辨率？** | 分辨率是时间、空间、行动者、制度、物质、信息、因果和观察等维度组成的向量；选择能保留目标机制与结果差异的**最低因果充分分辨率**，且不得超过证据支持上限。 |
| **E. 国家／社会／制度是否是动态历史主体？** | 国家和组织在满足集体行动条件时可以是动态主体；制度通常是规则与约束，不应自动人格化；“社会”“阶级”“民族”通常是人口、关系或认同场，只有形成代表、决策和动员机制时才取得有限主体性。 |
| **F. 模拟、观察、解释如何结合？** | 模拟生成假设之下的后果；观察把世界经过行动者、记录制度和档案保存的过滤转化为痕迹；解释以证据、机制、反事实与叙事组织这些痕迹。三者循环约束，但不得互相冒充。 |

## 1.4 学术基线、争议与 ELBA 适配

**[E]** 当代历史哲学通常不再把历史解释简化为单一普遍定律，而是综合机制、背景条件、人的行动、结构、反事实和叙事；全球史把关系、连接与共同转型置于国家容器之前；Annales 传统要求同时处理事件、局势和长时段；数字人文要求来源与数据建模可追溯；成熟 ABM 方法强调模型目的、透明描述、验证与聚合风险。[Daniel Little 对历史解释的概述](https://plato.stanford.edu/entries/history/)、[Braudel 1958](https://www.persee.fr/doc/ahess_0395-2649_1958_num_13_4_2781)、[CIDOC CRM](https://cidoc-crm.org/)、[W3C PROV-O](https://www.w3.org/TR/prov-o/)、[Grimm 等人的 ODD 更新](https://www.jasss.org/23/2/7.html)共同支持这一复合基线。

**[D]** 争论集中在：历史解释是否需要一般规律；反事实究竟是检验工具还是叙事修辞；宏观规律能否带来预测；国家或群体能否真正行动；模型结果能否构成世界证据；叙事是否发现还是构造意义；AI 能否成为知识主体。Cliodynamics 是成熟研究计划，但“历史具有强预测定律”并非共识；ABM 的生成充分性也不等于因果唯一性或历史真实性。

**[P]** 本评审提出三项核心 ELBA 适配：第一，使用**作用域—接口型历史因果闭合**，而非宇宙式封闭；第二，以**最低因果充分分辨率／证据上限**共同治理抽象；第三，把 EHS 暂定为一种有证据边界、受问责、可使用 AI 的回顾性史学主体，而非全知叙述器。

---

# 2 Historical World Ontology

## 2.1 “历史世界”与邻近对象的边界

**[E]** 模型、数据库、档案和叙事都可以承载关于过去的知识，但它们并不因此成为过去本身。Morgan 与 Morrison 将模型理解为理论与世界之间具有相对自主性的“中介工具”；Drucker 则以 *capta* 提醒数字人文学者，数据是被选择、取得和构造的，而不是未经中介的自然事实。[Models as Mediators](https://www.cambridge.org/core/books/models-as-mediators/FBB3EA4AECAF824AD6F1E6C650CAE3AE)、[Drucker 2011](https://www.digitalhumanities.org/dhq/vol/5/1/000091/000091.html)。

| 对象 | 能做什么 | 为什么还不是历史世界 |
|---|---|---|
| 世界设定／lore bible | 规定人物、地点、制度和背景 | 通常没有持续的内生变化与不可逆继承 |
| 历史数据库 | 组织事件、人物、地点、来源与关系 | 保存的是陈述和痕迹，不会因自身行动而继续产生历史 |
| 事件生成器 | 产生有日期的事件流 | 若事件没有因果祖先、反馈和行动者视角，只是随机编年 |
| 社会模型／ABM | 展示规则如何生成模式 | 若没有历史证据层、观察损失和史学解释层，是人工社会模型而非完整历史世界 |
| 叙事生成器 | 形成连贯故事和回顾性意义 | 连贯性可能掩盖事实缺口、因果跳跃和作者干预 |
| **历史世界** | 产生有继承、有限知识、跨尺度因果与可留痕的变化 | 同时允许后来主体基于不完备证据提出可争论的解释 |

因此，**世界的存在论资格先于故事质量**。一篇优美编年不能补偿没有世界过程；同样，一个复杂过程模型也不能替代史学认识论。

## 2.2 四个不可合并的层面

**[P]** ELBA 应把下列四层视为历史世界的本体—认识论基本分界，而不是同一事实表的不同显示方式：

1. **世界过程层（what happened）**：人工世界实际发生的状态改变、行动、过程和关系后果。它可以包含不能被任何当时人完整知道的状态，但这不授权史学文本逐项公开内部“真值”。
2. **行动者认知层（what could be believed）**：当时人的感知、传闻、误判、秘密、估计与不可知。行动只能由这一层与行动者的能力、偏好和制度位置共同解释。
3. **记录与证据层（what left traces）**：文书、统计、新闻、物质遗存、证词、缺失和档案保存制度所留下的可用痕迹。记录是被生产、选择、破坏和保存的历史对象。
4. **史学解释层（what may responsibly be claimed）**：后来主体基于证据、问题意识、概念、比较和反事实提出的事实判断、因果解释与叙事。

这一区分与 Marc Bloch 把历史研究理解为对痕迹的批判性询问、Carlo Ginzburg 的“征候／线索范式”、Trouillot 对历史生产中沉默的分析，以及 Danto 对回顾性“叙事句”的讨论相容。[Bloch, *The Historian's Craft*](https://books.google.com/books/about/The_Historian_s_Craft.html?id=YZdCcT_1Z8YC)、[Ginzburg, “Clues”](https://www.jstor.org/stable/656747)、[Trouillot, *Silencing the Past*](https://www.lib.uchicago.edu/collex/exhibits/history-on-the-edges-michel-rolph-trouillots-caribbean/silencing-the-past/)、[Danto, “Narrative Sentences”](https://www.jstor.org/stable/2504460)。

**[P]** 对 ELBA 而言，这意味着：`UNKNOWN` 不是零，不是“尚待方便填充的真值”；行动者信念不是真实状态；作者决定不是历史证据；模拟内部的精确值也不自动成为可叙述的历史事实。这些原则与既有项目材料中的 Reality Inheritance、UNKNOWN/fail-closed、Actor Perception ≠ True State、Authorial Decision ≠ Historical Evidence 相一致。

## 2.3 必须存在的实体类别（回答 B）

“必须存在”指本体中必须有该种功能，不指每个成员都必须逐一实例化。

| 实体类别 | 最低必要功能 | 是否必须显式到个体层 |
|---|---|---|
| **时间与状态继承** | 顺序、持续、期限、节律、不可逆损耗、路径依赖 | 必须；但时间步长可异质 |
| **地点、领土、通道与边界** | 距离、可达性、管辖、生态差异、跨界接口 | 只显式到足以改变机制的空间单位 |
| **个人行动者** | 感知、判断、承诺、欺骗、学习、行动与死亡 | 仅当个人选择不可由角色或群体分布替代时必须个体化 |
| **组织／集体行动者** | 决策程序、代表、资源控制、命令链、组织记忆 | 具有独立行动能力者必须显式；不能用国家标签代替内部组织 |
| **制度** | 资格、规则、程序、权利、义务、制裁和合法性 | 关键规则与程序必须显式；制度本身通常不等于行动者 |
| **人口、阶层、共同体与认同** | 分布差异、再生产、动员潜力、冲突与合作基础 | 可按群组／分布抽象；不得无机制地拟人化为“社会想要” |
| **物质能力与环境** | 人口、财政、粮食、能源、技术、军力、基础设施、疾病、气候与地理约束 | 可按存量、流量或约束抽象，但重大稀缺与损耗必须结算 |
| **关系与流** | 贸易、信贷、迁移、信息、外交、胁迫、亲属、传播与依赖 | 必须；世界性主要存在于关系而非实体总量中 |
| **信息与信念** | 谁在何时可知什么，以何种可靠度知道 | 对重大决策必须显式区分真值、观察与信念 |
| **事件与过程** | 状态改变及其持续机制，而非仅有标签 | 必须区分瞬时事件、延续过程与慢变量 |
| **记录、来源、证据与沉默** | 痕迹的生产、来源、可靠性、不确定性、缺失与保存史 | 对可进入史学断言的内容必须存在 |
| **观察者／史学主体** | 问题选择、证据批判、解释、叙事和问责 | 必须与世界过程及当时行动者分离 |

## 2.4 何时可以抽象

**[E]** ABM 与复杂系统研究不存在“细节越多越真实”的一般定理。Epstein 的生成社会科学主张询问微观规则能否生成宏观模式；Grimm 等人的 pattern-oriented modeling 则要求用多个层级的观察模式约束模型。二者都不支持无目的地复制全部现实细节。[Epstein 1999](https://cdanfort.w3.uvm.edu/csc-reading-group/epstein-complexity-1999.pdf)、[Grimm 等 2005](https://www.jacobweiner.dk/download/grimm-et-al-2005.pdf)。

**[P]** 一个对象只要满足下列任一条件，就原则上应当在相应分辨率上显式存在：

- 它能独立改变其他实体的可达选择或结果分布；
- 它携带无法由当前聚合状态恢复的记忆或路径依赖；
- 它控制权限、资源、信息或合法性，并能改变决策；
- 它连接两个尺度，使局部行动产生宏观后果或宏观约束进入局部；
- 在历史上合理的反事实改变下，它会使重要结论发生分类性变化；
- 它留下可供观察或史学解释辨认的差异。

否则可以抽象为群组、分布、存量、流量、规则、边界条件或随机过程，但抽象必须保存四种东西：**对外因果接口、关键异质性、守恒／结算关系和不确定性**。若抽象删除了其中任何一项，它就不再是压缩，而是因果失真。

## 2.5 全球性不是面积，而是关系责任

**[E]** Global history 的核心贡献不是要求每个地区具有同样细密的叙述，而是反对把国家当作天然、自足的解释容器，转向连接、流动、共同转型、比较和跨界因果。Conrad 将其概括为一种强调全球整合与结构性转型的视角；*Rethinking Global History* 又提醒研究者同时处理连接与断联、开放与封闭以及研究尺度本身的建构。[Conrad, *What Is Global History?* 评述](https://academic.oup.com/ahr/article-abstract/122/4/1180/4320247)、[Osterhammel 与 Gänger 编，*Rethinking Global History*](https://www.cambridge.org/core/services/aop-cambridge-core/content/view/1D010F83188D4571D56C7DD411B9194A/9781009444040AR.pdf/Rethinking_Global_History.pdf?event-type=FTLA)、[“Openness and Closure”](https://www.cambridge.org/core/books/rethinking-global-history/openness-and-closure/999C18BB3C79D6447DC94FAE10B24B75)。

**[E]** World history 通常指向跨文明、跨区域和长时段的人类历史研究与教学对象，global history 更常被用来强调连接、纠缠与全球化过程的方法视角；两者边界在实践中高度重叠，并无普遍接受的严格分界。[Patrick Manning 对 world history 的概述](https://worldhistoryconnected.press.uillinois.edu/1.1/manning.html)。Werner 与 Zimmermann 的 *histoire croisée* 进一步指出，比较单位、尺度和类别会在相互交织中发生改变，研究者必须反思自己建构对象的方式。[Werner & Zimmermann](https://is.muni.cz/el/1421/jaro2012/FAV195/um/33393320/33393324/Histoire_croisee-Werner-Zimmermann.pdf)。

**[D]** Wallerstein 的 world-systems analysis 以核心、半边缘、边缘和世界经济的结构位置解释长期不平等，影响深远，但其总体化、结构决定倾向与尺度选择长期有争议。[Wallerstein, *World-Systems Analysis*](https://read.dukeupress.edu/books/book/1881/World-Systems-AnalysisAn-Introduction)。

**[P]** ELBA 不应把“核心／边缘”等理论标签写成本体常量；它们应当是对可变关系、交换条件、强制能力与依赖结构的分析性判断。一个欧洲聚焦的历史世界仍可具有世界性，前提是：所有会实质影响欧洲进程的域外关系均通过可追溯接口进入；欧洲行为的域外后果能够反馈；断联、封锁和无联系本身也被视为历史状态。没有这种责任，所谓“全球”只是地图外延。

## 2.6 多重历史时间

**[E]** Braudel 区分短促事件、局势／周期和长时段结构，目的不是以结构取消事件，而是反对用单一节奏解释一切。Koselleck 的“时间沉积”同样强调不同历史时间层并存。[Braudel 1958](https://www.persee.fr/doc/ahess_0395-2649_1958_num_13_4_2781)、[Koselleck, *Sediments of Time* 导言](https://www.sup.org/books/theory-and-philosophy/sediments-time/excerpt/introduction)。

**[P]** 历史世界必须允许至少三类时间彼此作用：

- **事件时间**：命令、战斗、死亡、选举、危机、签约和消息到达；
- **局势时间**：商业周期、财政压力、联盟重组、代际政治和中期制度适应；
- **结构时间**：人口制度、交通地理、国家能力、生态约束、阶级构成和长期认同。

结构必须能缓慢改变，事件也必须能在特定条件下重组结构；否则一边会退化为新闻流，另一边会退化为没有行动者的结构宿命论。

---

# 3 Causal Closure Theory

## 3.1 术语澄清：不是物理主义的“因果闭合”

**[E]** 在心灵哲学中，“物理域的因果闭合”通常指每个物理事件都有物理解释或充分物理原因。[Stanford Encyclopedia of Philosophy 的术语说明](https://plato.stanford.edu/entries/anomalous-monism/c-laws-of-nature.html)。这一形而上学命题不适合直接移植到历史世界：社会因果包含理由、规则、意义、物质条件、偶然过程和多层机制；人工世界也必然有建模边界。

**[P]** 本评审因此提出一个专门术语：

> **历史因果闭合（historical causal closure）**：对于声明的世界范围、时间范围和重大性阈值内的每一个重大状态改变，系统都能给出一条合格的因果谱系，使其源于此前状态、情境化行动、制度程序、物质／环境约束、明确的随机过程，或通过声明边界进入的外部输入；同时，其重大后果与反馈不会无说明地消失。

最短表达是：**没有未声明的重大原因，也没有未结算的重大后果。**

## 3.2 形式化但非工程化的定义

设研究域为 $D$，时间范围为 $T$，重大性阈值为 $\mu$。对每个达到 $\mu$ 的状态改变 $\Delta S$，至少应存在以下一种或数种有证据与模型资格的来源：

\[
\Delta S_t \Leftarrow \{S_{<t},\ A_t(B_t),\ I_t,\ M_t,\ \Omega_t,\ X_t^{boundary}\}
\]

其中：

- $S_{<t}$：此前世界状态与路径依赖；
- $A_t(B_t)$：行动者在其信念／感知 $B_t$ 下的行动；
- $I_t$：制度规则、权限和程序；
- $M_t$：物质、环境、人口和技术条件；
- $\Omega_t$：明确承认的随机或不可约不确定过程；
- $X_t^{boundary}$：经声明接口进入的外部输入。

这只是认识论判准，不指定数据结构或计算方式。关键不在于列出一个原因，而在于说明：该原因如何在当时可用的信息、制度和物质约束下产生变化；变化又如何进入后续状态。

## 3.3 五个闭合要求

| 要求 | 含义 | 典型失败 |
|---|---|---|
| **谱系闭合** | 重大事件有前因、机制与条件，不是孤儿事件。 | “突然爆发危机”而无压力、行动或触发 |
| **边界闭合** | 外生因素可存在，但入口、时点、强度、未知度与可反馈性明确。 | 域外战争只在剧情需要时出现 |
| **后果闭合** | 重大行动改变资源、关系、信念、制度或未来选择；代价不会消失。 | 战争无财政、人口、声誉或联盟余波 |
| **信息闭合** | 行动原因只能使用行动者当时可得的信息；后来事实不能逆流。 | 角色依据未来结果作出“正确”选择 |
| **治理闭合** | 实际历史的选择不依赖作者临时干预、seed shopping、未来窥视或未经资格化的默认值。 | 先挑理想结局，再补写原因 |

前四项是世界过程的因果要求；第五项是人工历史世界特有的生产正当性要求。第五项不能证明历史为真，却能排除最直接的作者污染。

## 3.4 “开放世界中的闭合”

**[P]** 因果闭合不要求模拟宇宙。一个限定在 1890 年代欧洲的世界，可以把季风、海外商品价格、移民网络、殖民战争或技术扩散部分视为外部过程，只要它们通过定义清楚的关系进入，影响不会任意出现，欧洲的行动也能对相关外部关系形成合理反馈。这可称为**经声明接口的开放闭合**。

因此，“外生”不是“免于解释”。外生输入至少需要：来源域、进入渠道、时间结构、作用对象、不确定性、与内部变量的相互作用，以及是否允许反向影响。若一个外部因素频繁决定内部结果，却没有这些属性，它实际上是隐藏作者。

## 3.5 历史因果的多元结构

**[E]** Hempel 曾以一般规律和初始条件构造历史解释的覆盖律模型；其工作奠定了现代争论，但历史学家和历史哲学家并未接受“所有好解释都必须演绎自普遍定律”。[Hempel 1942](https://www.pdcnet.org/jphil/content/jphil_1942_0039_0002_0035_0048)。后来研究更常组合：

- **机制解释**：哪些行动、程序与传导环节把原因连接到结果；
- **行动／理由解释**：行动者为何在其认知与位置下这样做；
- **结构解释**：人口、制度、阶层、环境和世界关系如何限制选择；
- **概率解释**：条件如何改变结果发生的可能性，而非决定结果；
- **反事实解释**：若改变某项条件，结果是否会不同；
- **叙事解释**：如何把异质事件配置成有时间方向和意义的整体。

Woodward 的干预主义把因果解释与“若改变 X，Y 会怎样”的稳定关系相连；过程追踪则强调把证据与机制链条结合。二者有助于 ELBA 检查因果，但不能消除史家对问题、尺度和对照的选择。[Woodward 的研究说明](https://www.jameswoodward.org/research-interests)、[Collier 2011, “Understanding Process Tracing”](https://polisci.berkeley.edu/sites/default/files/people/u3827/Understanding%20Process%20Tracing.pdf)、[Mahoney 2012](https://journals.sagepub.com/doi/abs/10.1177/0049124112437709)。

**[D]** 历史原因究竟是规律、机制、理由、叙事关系还是 INUS 条件（不足但必要的部分，属于非必要但充分的条件组合），没有单一答案。ELBA 不应提前裁定一种因果形而上学，而应要求每个重大解释说明其所用因果语法及证据负担。[Mackie 的 INUS 条件讨论](https://www.cambridge.org/core/books/causal-processes-and-their-warrant/inus-conditions/F8316184B257F74011E52B71C5B7F072)。

## 3.6 反事实的资格

**[E]** Weber 的“客观可能性／适当因果”以思想上的删除和改变来评估事件的因果意义；Fearon 则系统讨论反事实在因果假说检验中的作用。[Weber 条目](https://plato.stanford.edu/entries/weber/)、[Fearon 1991](https://www.cambridge.org/core/journals/world-politics/article/counterfactuals-and-hypothesis-testing-in-political-science/1DE902D41097CEF599E73F84A47BBE4)。反事实是历史因果不可回避的组成，却也极易被任意化。

**[P]** ELBA 中合格的反事实至少满足：

1. **前件清楚**：明确改变了什么，何时改变，什么保持不变；
2. **历史可行**：改变在当时行动者、制度与物质条件下并非纯粹魔法；
3. **邻近性纪律**：不为得到期望结果而连带改变无关条件；
4. **机制可追踪**：差异经可说明的路径传播，而非直接跳到结论；
5. **知识守恒**：行动者不因研究者知道结局而获得未来信息；
6. **分支隔离**：反事实、校准运行、基准集合与 Actual Realization 明确区分；
7. **结论谦抑**：反事实支持因果判断，不证明唯一原因或必然结局。

ELBA 的三项 Foundational Counterfactual——Napoleon I 留在厄尔巴、Napoleon II 存活并继承、Murat 未在 1815 年最终覆灭且那不勒斯王朝延续——可以构成世界的宪制前提；它们不构成对 1815 年后任意偏离的许可证。每一项后续分歧仍需满足 Reality Inheritance 和因果谱系。

## 3.7 因果闭合不是什么

**[P]** 历史因果闭合明确不等于：

- **决定论**：随机性、未决选择和多条可行路径都可存在；
- **完整复制现实**：只要求重大因果责任，不要求无限细节；
- **单层还原论**：理由、制度、组织、物质与结构可同时具有解释作用；
- **模型真实性证明**：闭合只排除因果孤儿，不证明机制在真实历史中正确；
- **预测能力**：能解释既有轨迹不等于能精确预测未来；
- **史家全知**：世界存在某一状态不表示史家有证据知道它；
- **叙事封闭**：完整故事感不应压制未决问题、多重解释和档案沉默。

## 3.8 因果闭合的反证式审查

对于任何重大结论，可用七个问题寻找失败，而不是用“看起来合理”确认成功：

1. 它是否是没有合格前因的孤儿事件？
2. 是否有作者决定、通用默认值或剧情需要伪装成历史原因？
3. 行动者是否利用了当时不可获得的信息？
4. 外部因素是否绕过声明接口进入？
5. 重大行动的物质、制度、关系或认知后果是否无故消失？
6. 因果链是否从宏观标签直接跳到个人行动，或反之，而没有中介？
7. 在最邻近的合格反事实下，所宣称的原因是否根本不改变结果？

任何一项为“是”，都至少意味着因果资格未建立；这不必然证明结论为假，但足以阻止把它升级为强因果断言。

---
# 4 Resolution Governance

## 4.1 分辨率是向量，不是单值（回答 D）

**[E]** 社会模拟的适当细节取决于问题、机制、数据和验证目的。KISS（keep it simple）与 KIDS（keep it descriptive）代表不同建模倾向；相关讨论没有得出“最简单”或“最写实”在所有情形下恒优的结论。[Edmonds 与 Moss 的 KIDS 讨论](https://link.springer.com/chapter/10.1007/978-3-540-32243-6_11)、[Edmonds 2019 对简约性的反思](https://www.jasss.org/22/3/6.html)。

**[P]** 历史世界的分辨率至少包含八个相互关联的维度：

| 维度 | 核心问题 | 过粗时丢失什么 | 过细时制造什么 |
|---|---|---|---|
| **时间** | 决策、传播、结算和慢变量以何种节律变化？ | 次序、延迟、窗口、突发与累积 | 虚假的日级／时级精确度 |
| **空间** | 距离、边界、通道、中心—腹地和生态差异如何起作用？ | 地方异质性、扩散、边界效应 | 任意划区和 MAUP 放大 |
| **行动者** | 哪些个人、角色、组织或群组真正作出不同选择？ | 精英竞争、少数否决、异质偏好 | 大量无证据“个性”与噪声 |
| **制度** | 哪些资格、程序、权限和非正式规范中介行动？ | 谁能决定、如何执行、为何失败 | 把未知程序伪装成精密规则 |
| **物质／部门** | 哪些存量、流量、技术和瓶颈限制可行性？ | 稀缺、替代、物流与分配冲突 | 不可辨识的细分部门 |
| **信息／认知** | 谁能看到什么，以何种延迟和可靠度看到？ | 误判、秘密、学习、宣传 | 无来源的精确主观概率 |
| **因果／机制** | 哪些中介步骤决定结果？ | 从宏观标签跳到结果 | 机制堆砌、重复因果 |
| **观察／史学** | 哪些变化会留下何种痕迹，史家能以何种尺度论证？ | 档案沉默、测量误差、叙述选择 | 把不可观察内部值当史实 |

因此，任何“世界分辨率”都应写成向量 $R=(R_t,R_s,R_a,R_i,R_m,R_b,R_c,R_o)$，而不是用一个总体等级表示。不同地区、时期、机制和行动者可以有异质分辨率，但跨尺度接口必须保持一致。

## 4.2 最低因果充分分辨率与证据上限

**[P]** 分辨率选择受两个边界共同约束：

- **因果下限 $R_{causal}$**：再粗一层就会改变重要机制、权限、信息差、跨尺度反馈或结果分类的最低细度；
- **证据上限 $R_{evidence}$**：历史资料、可靠类比和可审计理论能够支持的最高细度。

合格选择应满足概念上的夹逼关系：

\[
R_{causal} \preceq R^{*} \preceq R_{evidence}
\]

其中 $R^{*}$ 是**最低因果充分分辨率**。由于 $R$ 是向量，这不是简单数值比较，而是逐维判断。若某一维出现 $R_{causal} \not\preceq R_{evidence}$，说明回答该问题所需的区分超过证据能力。正确处置是降低断言强度、扩大不确定性、改换问题或暂停资格化；不能用通用默认值、文学补全或随机扰动冒充历史知识。

这一原则与数字人文关于 *capta*、来源批判和不确定性的要求相容，也从 Seshat 数据争议中得到直接教训：Beheim 等人指出，把大量缺失值编码为“不存在”会改变宏观结论；缺失处理不是清洗细节，而是理论决定。[Beheim 等 2021](https://dash.harvard.edu/bitstreams/38e4b887-9cc4-4e3b-b347-5905ff1b321d/download)。

## 4.3 分辨率治理的七步判准

以下是认识论审查顺序，不是实现流程。

1. **问题与对照**：先声明要解释、区分或观察什么，以及与什么反事实／比较对象相对。
2. **机制识别**：列出可能改变结论的行动、制度、物质、关系与信息机制。
3. **必要区分测试**：询问哪些异质性一经聚合就会改变可达行动、因果方向或结果类别。
4. **时间—空间配准**：为每个机制识别其自身节律和作用范围，避免以单一 tick／单一地图层统治一切。
5. **证据封顶**：标出每项细节是直接证据、估计、宽先验、类比还是不可达；精度不得高于证据。
6. **跨尺度与多模式检查**：用事件、周期、结构以及多个观察模式同时约束，而不是只拟合一个总量。
7. **聚合稳健性检查**：有意识地粗化／改变分区；若核心结论无理由翻转，原分辨率未获资格或结果不稳健。

**[E]** Pattern-oriented modeling 的重要实践价值正在于用多层、多尺度模式排除只对单一输出有效的模型；ODD 协议则通过明确 Purpose、Entities、State variables、Scales、Process overview、Design concepts 与 Initialization 等内容提高 ABM 的可理解和可复核性。[Grimm 等 2020](https://www.jasss.org/23/2/7.html)。ELBA 可吸收其认识论精神，但本评审不规定具体表达格式。

## 4.4 聚合造成的系统性风险

**[E]** 分辨率不是中性的。空间聚合会产生 modifiable areal unit problem（MAUP）；由群体相关推断个人关系会产生 ecological fallacy；时间聚合会改变事件序列、滞后和统计推断。[MAUP 综述](https://pmc.ncbi.nlm.nih.gov/articles/PMC7151983/)、[Robinson 1950](https://www.jstor.org/stable/2087176)、[时间聚合与事件数据](https://www.cambridge.org/core/journals/political-analysis/article/time-series-intervals-and-statistical-inference-the-effects-of-temporal-aggregation-on-event-data-analysis/56662DEF51CDF1336720985653129174)。

在人工历史世界中，还需特别防范：

- **国家平均值谬误**：以国家平均能力代替地区、组织和阶层之间的冲突；
- **制度壳谬误**：用同一套通用政府／军队／反对派角色表示制度不同的政治体；
- **主体膨胀**：为了“细”而给每个对象赋予意图，制造伪行动者；
- **慢变量冻结**：把人口、国家能力、阶级和环境当作永远不变的背景；
- **事件新闻化**：把历史等同于高频事件，忽略积累和恢复；
- **内部真值泄漏**：因为某变量被精确计算，就以同等精度写入史学文本；
- **文学伪精确**：以具体姓名、日期、引语和动机填补证据空白。

既有 ELBA 治理材料对通用 actor shell、无历史证据的参数／模型默认值、空 Day-0 perception 和制度运行映射不足的阻断，与上述风险在认识论上完全一致：它们不是单纯“内容不够丰富”，而是错误地声称世界在某一细度上已经被历史地认识。

## 4.5 异质与适应性分辨率

**[P]** 合格世界无需处处等细。宫廷继承危机可能需要个人、派系、权限、通信延迟与日序；人口转变可能主要需要地区、群组和年际／代际节律；贸易冲击可能需要港口—通道—价格网络；合法性变化可能需要较长周期和多种观察指标。这些只是说明“机制决定分辨率”的例子，不是预设实现。

真正的要求是：当分析从粗尺度进入细尺度，或从地方返回宏观时，必须说明哪些量被保存、哪些差异被展开、哪些不确定性增加，以及细尺度事件如何改变上层结构。所谓“自适应”若只是对戏剧性地点增加故事细节，而没有明确的因果与证据理由，仍然是叙事聚光灯，不是分辨率治理。

## 4.6 分辨率资格的停止规则

**[P]** 细化应在下列条件同时成立时停止：

- 继续细化不再改变目标机制或主要结果分类；
- 多尺度观察模式已经得到可区分的约束；
- 现有证据不能可靠支持更细区别；
- 新增细节主要增加自由度而非解释力；
- 关键结论对合理的聚合与边界变动保持稳健。

这是一条反“最大细节”的原则：历史世界的成熟度体现在**该细处确实细、该未知处确实未知、该聚合处仍保留因果责任**。

---

# 5 Dynamic Actor Theory

## 5.1 什么是历史行动者

**[E]** 历史解释既不能把一切还原为孤立个人，也不能把“国家”“社会”“资本”自动人格化。North 区分制度（游戏规则）与组织（行动者／玩家）；March 与 Olsen 强调组织制度对政治行动的构成作用；Skocpol 要求把国家能力与自主性带回社会解释；List 与 Pettit 则为满足一定决策一致性和组织条件的群体行动者提供哲学论证。[North, *Institutions, Institutional Change and Economic Performance*](https://books.google.com/books/about/Institutions_Institutional_Change_and_Ec.html?id=oFnWbTqgNPYC)、[March & Olsen 1984](https://www.cambridge.org/core/journals/american-political-science-review/article/new-institutionalism-organizational-factors-in-political-life/08291C1B13C55F098BE1C2A76C07A169)、[Skocpol 等编，*Bringing the State Back In*](https://books.google.com/books/about/Bringing_the_State_Back_In.html?id=6MtVAgAAQBAJ)、[List & Pettit, *Group Agency*](https://academic.oup.com/book/3619/chapter/144929271)。

**[P]** 一个实体只有在相应时期满足下列多数条件时，才有资格作为历史行动者：

1. 有可识别但可改变的成员、边界或代表范围；
2. 有把偏好、争论或命令转化为决定的程序；
3. 有自己的信息通道、误判与组织记忆；
4. 能控制或调动资源、人员、暴力、信用或合法性；
5. 能实施行动并使他者合理地对其作出反应；
6. 在成员更替后仍具有一定连续性；
7. 能分裂、合并、转化、失能或消亡；
8. 对其行动的因果归属不会完全等同于任一单个成员。

主体性因此是**有条件、分层且可变的能力**，不是由实体名称自动授予的本体特权。

## 5.2 国家、社会与制度的分别判断（回答 E）

| 对象 | 应否作为动态主体 | 理由与限制 |
|---|---|---|
| **个人** | 通常是，但能力受角色、身体、资源、制度和信息限制 | 个人不是无约束的效用最大化点；死亡、继任与声誉具有历史后果 |
| **组织** | 符合决策、代表与执行条件时，是 | 内部派系、授权失败和组织学习不可被组织标签抹平 |
| **国家** | **有条件地是，并且必须动态化** | 国家可拥有财政、军政、外交和法权行动能力，但边界、能力、合法性与内部构成会变化 |
| **制度** | 通常不是主体，而是构成／约束行动的规则系统 | 某一制度若同时有组织性机关，可由该机关行动；不能说“宪法想要” |
| **社会** | 通常不是单一主体 | 应表示为人口、阶层、关系、组织、公共与认同；只有经代表、动员或共同决策形成有限集体行动 |
| **阶级／民族／宗教共同体** | 默认是分析类别或认同场；有条件取得主体性 | 需要组织化、边界建构、代表机制和动员，不得回溯性实体化 |
| **市场、技术、生态** | 是因果系统，通常不是有意图的主体 | 可产生选择压力、机会与涌现结果，但不要赋予意志 |

因此，答案不是“国家／社会／制度都应成为 agent”，而是：**国家与组织必须能够成为动态的集体行动者；制度必须能够动态变化但通常不被人格化；社会必须能够产生集体行动者，却不能预先被设定为一个行动者。**

## 5.3 国家不是容器，而是历史成就

**[D]** 国家中心论与方法论个人主义分别有过度实体化国家、过度还原组织能力的风险。Cederman 的计算模型把国家与民族视为可涌现的行动者并将边界内生化，直接挑战“固定国家单位”的默认。[Cederman, *Emergent Actors in World Politics*](https://icr.ethz.ch/publications/emergent/)、[Cederman 2002, “Endogenizing geopolitical boundaries”](https://www.pnas.org/doi/10.1073/pnas.082081099)。

**[P]** ELBA 中的国家不应只是地图多边形加属性向量。国家主体性应当来自不断维持的财政汲取、行政传达、强制垄断、法律资格、外交承认、基础设施、精英联盟与群众服从／抵抗。这些能力会增长、空心化、区域化、被私人组织替代或在危机中断裂。国家的名字可以连续，作为主体的能力却可能发生根本改变。

这一判断对 ELBA 的三条反事实线尤其重要：拿破仑个人、波拿巴王朝、厄尔巴政体、那不勒斯王朝、法国国家及欧洲外交秩序不能被压缩成一个连续的“法国／意大利属性”。个人继承、王朝合法性、国家机关、国际承认与领土控制是不同层次的因果实体。

## 5.4 制度是规则、分配结构与记忆

**[E]** 制度变化研究表明，制度不仅通过突然替换改变，也会发生 layering、drift、conversion、displacement 与 exhaustion 等渐进变化；行动者会在规则解释和执行中改造制度。[Mahoney 与 Thelen 路线的相关综述](https://www.cambridge.org/core/services/aop-cambridge-core/content/view/781D6F3867B4A20CBDED2CF9E2AF643B/S0003055420000751a.pdf/explanations-of-institutional-change-reflecting-on-a-missing-diagonal.pdf)。Giddens 的结构化理论则强调结构既约束行动，也通过行动再生产。[Giddens, *The Constitution of Society*](https://books.google.com/books/about/The_Constitution_of_Society.html?id=x2bf4g9Z6ZwC)。

**[P]** 因而，制度至少有三重历史作用：

- **选择过滤器**：规定谁有资格、何种行动有效、何种信息进入决定；
- **分配结构**：配置资源、风险、权利、责任和退出成本；
- **历史记忆**：把过去妥协、冲突和偶然选择沉淀为当前路径依赖。

制度若仅作为静态修正系数存在，就无法解释执行失败、规则争夺、合法性变化和非正式实践。反过来，把制度写成拥有统一意志的 agent，则会掩盖真正行动的个人与组织。

## 5.5 主体的历史生命周期

**[P]** 动态主体理论要求世界允许下列历史过程成为解释对象：形成联盟与边界、取得代表权、制度化、学习与专业化、派系化、权威转移、分裂、合并、继承、被俘获、失能与消亡。主体身份不应只是名称匹配；同名组织在决策程序、成员、资源和合法性彻底改变后，可能只保留叙事连续性。

这也意味着“谁行动”本身可以是一个待解释结论。例如，“工人阶级反对某政策”不能从人口分类直接推出；需要组织、传播、共同框架、代表、机会结构和集体行动过程。相同逻辑适用于“民族要求”“市场惩罚”“军队决定”或“欧洲反应”。

## 5.6 行动者与结构的双向因果

**[P]** 历史世界需要避免两种闭合但错误的世界：

- **木偶世界**：结构变量完全决定行动，人物与组织只负责播放结果；
- **英雄世界**：少数人物自由创造历史，人口、制度、物质和国际关系只是布景。

最低合格关系是：结构改变行动者的机会、成本、认知与联盟；行动者通过选择、组织和冲突再生产或改变结构；二者的作用节律可能不同。长时段不是无主体，主体也不是无历史。

---

# 6 Historical Simulation Philosophy

## 6.1 模拟的知识地位

**[E]** Morgan 与 Morrison 把模型视为在理论与世界之间工作的中介；Winsberg 指出计算模拟的知识资格来自理论、数据、近似、计算技术、校准和既有实践形成的复杂论证链，而不是计算本身。[Morgan & Morrison 1999](https://www.cambridge.org/core/books/models-as-mediators/FBB3EA4AECAF824AD6F1E6C650CAE3AE)、[Winsberg, *Science in the Age of Computer Simulation*](https://press.uchicago.edu/ucp/books/book/chicago/S/bo9003670.html)。Parker 进一步主张，模拟有时可提供关于证据关系的高阶证据，但这仍不同于直接观察世界所得的一阶证据。[Parker 2022](https://link.springer.com/article/10.1007/s10670-020-00260-1)。

**[P]** 对 ELBA 最安全的表述是：

> 模拟结果首先是“这些假设、规则、初始条件和随机条件之下会发生什么”的证据；只有在模型成分获得独立历史支持、多个观察模式约束、替代机制被比较且不确定性被保留时，才可间接支持关于历史可能性或因果机制的主张。

模拟绝不能因内部一致、运行复杂或叙事逼真而自我认证。更不能把 Actual Realization 的单一路径当作对其自身机制的实证验证。

## 6.2 生成解释的力量与限度

**[E]** Epstein 的名言式纲领“如果没有生成，就没有解释”推动了 generative social science；Sugarscape 展示简单局部规则如何生成迁移、不平等、贸易、疾病等宏观模式。[Epstein 1999](https://cdanfort.w3.uvm.edu/csc-reading-group/epstein-complexity-1999.pdf)、[Epstein 与 Axtell, *Growing Artificial Societies*](https://direct.mit.edu/books/monograph/2503/Growing-Artificial-SocietiesSocial-Science-from)。Artificial Anasazi 则把考古数据、环境重建与家庭代理结合，用于研究 Kayenta Anasazi 的聚落变化，并因复制研究而成为历史 ABM 的重要实践案例。[Santa Fe Institute 项目](https://www.santafe.edu/research/results/working-papers/understanding-anasazi-culture-change-through-agent)、[JASSS 复制研究](https://jasss.soc.surrey.ac.uk/12/4/13.html)。

**[D]** 生成某一模式只证明一组机制对该模式具有**生成充分性**；它不证明这些机制在真实历史中实际起作用，更不证明其为唯一原因。多个不同模型可能产生相似输出，单个模型也可能通过补偿性错误“正确”拟合。Cliodynamics 对长期规律、周期和预测的雄心同样处于争论中。[Turchin, “Arise Cliodynamics”](https://peterturchin.com/publications/arise-cliodynamics/)、[Cliodynamics 期刊](https://escholarship.org/uc/cliodynamics)。

**[P]** ELBA 应把生成解释表述为：**一套有资格的微观／中观机制能够在给定历史约束下产生某类宏观轨迹，因此该机制组合取得“可能且相关”的地位；因果强度仍取决于证据、替代解释、反事实稳定性和跨尺度模式。**

## 6.3 Actual Realization、集合与反事实的认识论分工

**[P]** 四种模拟用途必须分离：

| 用途 | 认识论功能 | 不能声称什么 |
|---|---|---|
| **Actual Realization** | 在已资格化能力与治理约束下，承诺一条世界历史路径 | 不能因被选为“实际”而证明最可能、最真实或最优 |
| **集合／ensemble** | 估计路径范围、敏感性、尾部风险与涌现分布 | 不能把频率直接当作真实历史概率，除非概率模型有资格 |
| **反事实运行** | 检查差异制造者、机制链和邻近可能性 | 不能回写 Actual Realization 或被当作已发生事实 |
| **校准／基准运行** | 比较机制、参数与已知模式的兼容性 | 不能被伪装成独立验证或拿来挑选悦目的未来 |

这与 ELBA 既有的 no Seed Shopping、no Future Peek、Actual Realization ≠ benchmark/ensemble 相一致。资格化之后的一次实际运行是一项受治理的世界承诺，不是统计抽样结论；集合用于认识不确定性，不能反过来以多数票重写已经承诺的历史。

## 6.4 模拟—观察—解释三元关系（回答 F）

三者不是流水线末端的三个格式，而是三种不同的认识活动：

| 活动 | 对象 | 产出 | 核心风险 | 资格条件 |
|---|---|---|---|---|
| **模拟** | 规则、初始条件、行动者、环境与边界输入 | 潜在世界轨迹及其因果痕迹 | 把假设后果当事实；补偿性拟合 | 机制、边界、敏感性与不确定性可审查 |
| **观察** | 世界过程经感官、机构、测量、媒体、档案保存过滤后的显现 | 当事人认知、记录、指标、沉默和误差 | 把未记录当未发生；把记录当透明真相 | 来源、生产条件、覆盖、偏差与缺失可追溯 |
| **解释** | 问题、证据、机制、对照与后来知识 | 事实断言、因果主张、比较和叙事 | 目的论、过度连贯、因果升级、视角抹除 | 区分事实／推断／反事实，给出证据与替代解释 |

**[P]** 三者的正确结合是一个批判循环：历史证据和理论限制模型；模拟产生可检查的后果；观察模型把部分后果转为行动者可知与档案可存的痕迹；史家以真实约束、生成痕迹和反事实比较提出解释；解释中的异常、沉默与替代因果再反向挑战本体与机制。循环可以修正模型和主张，但不能让模拟结果成为其自身的独立证据。

## 6.5 观察必须是世界中的历史过程

**[E]** 数字人文的来源建模表明，观察记录不是中性窗口。W3C PROV 用实体、活动与代理关系表达来源；CIDOC CRM 以事件和关系整合文化遗产知识；TEI 则把文本编码中的编辑判断显式化。[W3C PROV Overview](https://www.w3.org/TR/prov-overview/)、[CIDOC CRM](https://cidoc-crm.org/)、[TEI Guidelines](https://guidelines.tei-c.de/en/html/)。World Historical Gazetteer 对历史地名、时间范围、地点关系和来源的处理说明，连“某地在哪里”也可能是有版本、有时效和有争议的知识。[World Historical Gazetteer](https://whgazetteer.org/)。

**[P]** ELBA 的观察至少有三类：

1. **同时代观察**：个人、组织和政府在当时能获得的消息、统计、谣言与秘密；
2. **记录制度**：谁制作文书、以何种分类测量、保存什么、销毁什么；
3. **回顾性观察**：后来史家获得的 Canon、来源、物质痕迹、证词与经资格化的分析产品。

同一世界过程会在三类观察中呈现不同形态。一个事件未进入官方记录，不等于没有发生；一个秘密在世界层存在，不等于当时人或后来 EHS 有权断言其精确内容。

## 6.6 解释必须是对照性、机制性和叙事性的

**[E]** 历史解释既回答“为什么发生”，也隐含回答“相对于什么替代结果”。Danto 指出，后来事件会改变我们对早先事件的可描述方式；Ricoeur 则把叙事配置视为连接经验时间与历史时间的中介。[Danto 1962](https://www.jstor.org/stable/2504460)、[Ricoeur, *Time and Narrative*](https://press.uchicago.edu/ucp/books/book/chicago/T/bo5962044.html)。

**[D]** 叙事究竟是发现过去已有的结构，还是由史家构造意义，仍是史学理论的核心争议。过度实在论会把叙事选择伪装成事实本身；过度建构论则可能削弱证据对叙事的约束。

**[P]** ELBA 的平衡立场应是：叙事配置是不可避免且有认知价值的，但它不能新增世界事实、删除反例、升级因果强度或赋予行动者后见之明。史学文本可以用后来结果描述早期行动，却必须明确这是回顾性判断，而非当时人的知识。

## 6.7 历史模拟的验证边界

**[E]** ABM 验证文献强调概念模型、实现正确性、经验模式、敏感性、替代模型与目的适配；不存在单一统计量可以确认复杂社会模拟。[Windrum、Fagiolo 与 Moneta 2007](https://jasss.soc.surrey.ac.uk/10/2/8.html)、[Bruch 与 Atwell 2015](https://pmc.ncbi.nlm.nih.gov/articles/PMC4430112/)。

**[P]** 反事实世界在分歧点之后没有真实“地面真值”，故其验证必须分层：前分歧期的历史继承可以接受来源检验；一般机制可用真实历史、邻近案例与多模式比较审查；分歧后的具体轨迹只能获得内部因果资格、机制类比支持、边界一致性和反事实稳健性，不能被宣称为经验上已验证。治理 Freeze 或 Canon 接纳证明的是**生产程序与世界承诺合格**，不是证明“这就是最真实的另一段历史”。

---

# 7 EHS and AI Historiography

## 7.1 EHS 的工作定义与权限边界

在本次审阅到的 ELBA 权威材料中，没有发现对缩写 **EHS** 的正式展开与被批准定义。为避免把推测冒充项目既定术语，本文采用下列**临时工作定义**：

> **[P] EHS = ELBA Historiographical Subject（ELBA 史学认识主体）**：一个有位置、有证据边界、有回顾能力、承担出处与解释责任的史学主体角色；它可以由人、规则、来源基础与 AI 工具组成分布式认知流程，但不因此成为全知心灵，也不自动拥有 Canon 权威。

该展开本身属于本评审提案，须由项目权威接受、改名或否决。在得到接受前，本文所有 EHS 结论均应理解为对“史家是什么主体”这一问题的规范性回答，而非既有系统定义。

## 7.2 史家不是世界外的全知者

**[E]** Haraway 的 situated knowledges 反对“无处之眼”的全景认识，强调知识来自可说明的位置与部分视角；Longino 的社会认识论则把公开批评、回应能力、共同标准与观点多样性视为客观性的社会条件。[Haraway 1988](https://www.jstor.org/stable/3178066)、[Longino 相关 SEP 综述](https://plato.stanford.edu/entries/scientific-knowledge-social/)。这些理论并不要求放弃客观性，而是要求客观主张对其观察位置、方法和批评条件负责。

**[P]** EHS 应具有一种严格不对称的知识位置：

- 相对于当时行动者，它可以在允许的史学时点拥有后见信息；
- 相对于完整世界过程，它仍受记录、证据资格、访问范围和档案沉默限制；
- 相对于作者与治理者，它不能把创作决定当作历史发现；
- 相对于替代运行，它可以比较反事实，却必须标明非实际分支；
- 相对于读者，它必须说明事实、推断、解释、争议和未知之间的差别。

因此，EHS 的回顾性不等于全知。Danto 意义上的后来描述可以成立，例如某一早期决定后来成为一个更长过程的“开端”；但 EHS 不能因此声称早期行动者已经知道该意义，也不能读取没有史学证据资格的全部内部状态。

## 7.3 EHS 是职责位置，而非虚构人格

**[P]** EHS 不应默认被写成一个具体虚构人物、统一叙述声音或带个人传记的“官方史家”。它首先是一套职责位置：提出问题、选择尺度、批判来源、区分观察与真值、构造因果对照、组织叙事、标注不确定性并对错误负责。不同问题可以由不同视角的 EHS 给出相互竞争但均有资格的解释。

**[D]** 大型知识系统是否能“集体地知道”存在哲学争议。Giere 区分分布式认知与分布式知道：一个由人、仪器和计算构成的系统可以产生认知输出，却不必被赋予信念、意识、意图或知识主体性。[Giere 2007](https://www.tandfonline.com/doi/abs/10.1080/02691720701674197)。

**[P]** ELBA 可以把 EHS 工作理解为分布式认知，但史学责任不能因此消散到系统整体。必须有明确的人类／项目治理责任承担者，对来源选择、Canon 接纳、因果强度、争议处理和公开文本负责。AI 的参与扩大认知能力，不转移问责。

## 7.4 AI 可以是什么

**[E]** AI 已在历史研究中承担有价值但有边界的任务：Transkribus 用于手写文本识别；Ithaca 辅助修复、定位和断代古希腊铭文；Living with Machines 将计算方法与历史研究结合以处理大规模十九世纪材料。[Transkribus](https://www.transkribus.org/)、[Ithaca, Nature 2022](https://www.nature.com/articles/s41586-022-04448-z)、[Living with Machines](https://www.turing.ac.uk/research/research-projects/living-machines)。Ithaca 的研究特别有启发性：系统单独修复准确率为 62%，历史学家单独为 25%，协作时提高到 72%；这支持“可解释决策辅助”而非“替代史家”的实践方向。

**[E]** 美国历史学会 2025 年指导原则强调，生成式 AI 产生文本与图像而非真理；它会生成错误和虚假确定性，不能替代历史方法、来源核验、引用与人的判断。[AHA, Guiding Principles for Artificial Intelligence in History Education](https://www.historians.org/resource/guiding-principles-for-artificial-intelligence-in-history-education/)。新近历史实践研究则把语义检索、资料对话、网络分析、多模态来源处理和代码辅助视为近期增强方向，同时警告认知卸载和偏见。[Yaniv Fox, *Using Generative AI in Historical Practice*](https://www.cambridge.org/core/elements/using-generative-ai-in-historical-practice/7C1392A6E9DBD379FAA42E2D16A6D45B)。

**[P]** 在 EHS 中，AI 可以担任：检索与对齐助手、转录／翻译／实体链接工具、模式发现器、备选解释生成器、反事实一致性检查者、引用与来源审计助手、叙事版本比较器。它不能单独承担：历史事实确证、来源真实性最终裁决、Canon 制定、因果唯一性判断、争议终结、伦理代表和公开问责。

## 7.5 AI 不应被默认视为历史认识主体

**[D]** “AI 能否成为史家”至少包含五个不同问题：它能否处理来源、形成表示、给出解释、拥有知识、承担责任。前面三项在功能上可部分实现，后面两项涉及认识论和伦理主体性，远未取得共识。把高性能文本生成直接等同于“理解历史”，会把流畅性、知识、证据与责任混成一项能力。

大语言模型还呈现明显的资料分布偏差。基于 Seshat 的 HiST-LLM 基准发现，不同地区表现不均，撒哈拉以南非洲和大洋洲等资料较弱地区尤其受影响。[NeurIPS 2024 HiST-LLM 论文](https://proceedings.neurips.cc/paper_files/paper/2024/file/38cc5cba8e513547b96bc326e25610dc-Paper-Datasets_and_Benchmarks_Track.pdf)。这不是纯粹模型误差；它会复制档案不平等、语言不平等和既有史学关注的不平等。Putnam 对数字检索改变研究尺度与发现路径的分析、Klein 对档案沉默的数据化研究，都说明“可计算”从来不等于“具有代表性”。[Putnam 2016](https://academic.oup.com/ahr/article/121/2/377/2581842)、[Klein 2013](https://read.dukeupress.edu/american-literature/article-abstract/85/4/661/4953/The-Image-of-Absence-Archival-Silence-Data)。

**[P]** AI 在 ELBA 中最恰当的地位是**受审计的史学认知参与者／工具**，而不是自动授予的史家主体。若未来要主张某 AI 具有更强主体性，至少必须另外证明：稳定的证据规范、来源自觉、跨任务身份连续、对反例的响应、对不确定性的校准、非工具性的判断能力和可落实的责任机制。当前通用生成模型不满足这一整组条件。

## 7.6 EHS 的八项认识义务

**[P]** 一个合格 EHS 至少承担：

1. **位置义务**：说明研究时点、问题、尺度和观察位置；
2. **来源义务**：把断言连接到来源、生成痕迹或明确理论，而非语言流畅性；
3. **分层义务**：不混淆世界真值、行动者信念、记录和史学解释；
4. **不确定性义务**：保留未知、缺失、估计范围和争议，不把缺失编码为否定；
5. **反事实义务**：说明对照和变化前件，隔离非实际分支；
6. **因果谦抑义务**：区分促成、必要、充分、触发、机制和背景，不无证据升级；
7. **多声部义务**：寻找被官方记录、国家尺度和训练语料压低的主体与沉默；
8. **问责义务**：保留选择、修订、引用与异议的可审计链。

## 7.7 AI 史学的主要失败模式

| 失败模式 | 认识论后果 | ELBA 原则性回应 |
|---|---|---|
| 幻觉与伪引文 | 创造不存在的来源或事实 | 来源必须可回查；无来源不能升级为历史断言 |
| 引用洗白 | 用真实链接支持链接未包含的主张 | 检查主张—证据蕴含关系，而非只检查链接存在 |
| 连贯性幻觉 | 把顺畅故事误认为闭合因果 | 保留断裂、替代解释、未决机制和反例 |
| 训练语料偏差 | 再生产国家、语言、殖民与精英档案偏见 | 地区／语言覆盖审计，并把沉默视为对象 |
| 现在主义与后见偏差 | 用后来类别、价值和结果重写当时选择 | EHS 回顾知识与行动者可知状态严格分层 |
| 概率伪装 | 以小数、排名和置信语气制造无依据确定性 | 精度不得超过证据；宽先验须标为宽先验 |
| 模型—来源循环 | AI 生成文本进入资料库后又被当作独立来源 | 机器生成内容保持来源标记，不得自我证实 |
| 自动化权威 | 人因工具规模和流畅性放弃判断 | 人类／项目治理保留最终责任与异议程序 |

## 7.8 EHS 与 Historiographical Product 的关系

**[P]** EHS 的产物不应是 HWS 内部状态转储的修辞化版本。合格史学文本必须以 Canonical Timeline 与取得资格的证据为事实边界，同时允许解释但不允许事实、因果或确定性升级；应遵守 hindsight restraint，且不能把 HWS、SHA、运行日志或治理术语写进世界内历史散文。它可以解释“为何”，但解释强度必须由可追溯机制、对照与证据承担。

由此可得一个根本限制：**世界可以比史家知道得多，史家可以比当时人知道得晚，但任何主体都不应被允许把这两个优势合并为全知。**

---

# 8 Implications for ELBA WORLD V3

## 8.1 对既有 ELBA 原则的确认

本评审认为，以下既有约束不仅是治理偏好，而且是“历史世界”资格的组成部分：

| 既有 ELBA 原则 | 认识论意义 |
|---|---|
| **Reality Inheritance** | 确保 MSC-1 的时间继承与反事实邻近性；分歧不能抹除已承诺后果 |
| **UNKNOWN preserved / fail-closed** | 确保分辨率不超过证据上限，避免把缺失变成否定或默认值 |
| **Actor Perception ≠ True State** | 构成情境化行动、误判与信息闭合的必要条件 |
| **Authorial Decision ≠ Historical Evidence** | 防止作者治理权伪装成关于世界的证据 |
| **No Seed Shopping / No Future Peek** | 防止治理选择污染 Actual Realization 的因果正当性 |
| **Actual Realization ≠ benchmark／ensemble** | 区分世界承诺、敏感性认识与机制测试 |
| **Qualification / Freeze Gate before Canon** | 把程序资格与世界承诺分离；虽不证明真实性，却排除未审查升级 |
| **Timeline → Prose → Historiographical Audit** | 保持事实承诺、叙事配置和解释审查的层级边界 |

## 8.2 V3 的十二条架构哲学命题

以下均为 **[P｜ELBA 提案]**，是原则性含义，不是实现方案。

1. **World-before-story**：先有能产生后果的世界过程，后有可叙述的历史；文本质量不能替代世界资格。
2. **Four-layer separation**：世界过程、行动者认知、记录／证据、史学解释必须保持不可合并。
3. **Scoped causal closure**：在声明范围与重大性阈值内无因果孤儿；外部世界通过可审查接口进入。
4. **Relational worldhood**：世界性由跨界关系、依赖、反馈和断联构成，不由地图覆盖率构成。
5. **Multi-temporal history**：事件、局势与长时段共同存在，任何一层都不能永久冻结或垄断解释。
6. **Conditional agency**：主体性是一种可形成、增强、分裂和消失的能力；国家标签不自动授予统一行动。
7. **Institutions without personification**：制度作为规则、权限、分配与记忆发挥因果作用，但通常不被赋予意志。
8. **Resolution compact**：每种显式区分必须由因果必要性支持，并受证据上限约束；细节本身没有资格。
9. **Counterfactual discipline**：Foundational Counterfactual 决定宪制起点，不豁免下游历史的因果与证据要求。
10. **Simulation non-self-certification**：模拟产出首先是条件性后果；其真实性与因果意义需要外部证据和替代检验。
11. **Historiographical non-omniscience**：史家可回顾，但只可在证据与 Canon 边界内断言；内部真值不自动公开。
12. **AI participation without authority laundering**：AI 可以扩大认知能力，却不能把规模、速度或流畅性转换为 Canon 与史学权威。

## 8.3 最低资格判断矩阵

**[P]** 在任何具体历史产物被称为“来自 ELBA 历史世界”之前，至少应能对下列问题给出肯定回答。这里仍是哲学资格矩阵，不规定技术测试。

| 资格域 | 必问问题 | 否定意味着 |
|---|---|---|
| 时间 | 该变化是否继承并改变此前承诺，而非可随意重置？ | 非历史性状态更新 |
| 行动 | 关键决定是否来自具有当时信息与能力限制的行动者？ | 木偶剧情或全知优化 |
| 因果 | 重大结果是否有谱系、机制、条件和后果结算？ | 因果不闭合 |
| 世界 | 跨边界依赖与域外输入是否有接口和反馈？ | 封闭国家沙盒 |
| 尺度 | 事件、周期和结构是否以各自节律作用并连接？ | 单尺度历史 |
| 分辨率 | 显式差异是否改变机制，精度是否有证据支持？ | 因果丢失或伪精确 |
| 主体 | 国家、组织、群体与制度的行动资格是否被分别证明？ | 实体化或过度还原 |
| 观察 | 当时认知、记录生产、档案缺失是否区别于世界状态？ | 透明档案幻觉 |
| 解释 | 事实、推断、因果、反事实与叙事是否清楚分级？ | 史学升级 |
| 治理 | 实际路径是否免于 seed shopping、future peek 与作者暗手？ | 人工选择污染 |

## 8.4 对 A—F 的最终规范性回答

### A. 历史世界的最低充分条件是什么？

**[P]** 八项 MSC 联合成立：时间继承；关系性多层本体；有限认知下的行动；作用域内因果闭合；多重时间与跨尺度反馈；关系性的世界性；受约束偶然与反事实；世界—观察—证据—解释分层。缺少任一项，系统仍可有研究价值，但不应获得完整“历史世界”称号。

### B. 哪些实体必须存在，哪些可以抽象？

**[P]** 必须存在的是功能类别：时间、空间与边界、行动者、组织、制度、人口／认同、物质／环境、关系／流、信息／信念、事件／过程、证据／沉默和史学主体。个体是否显式由因果差异决定。能独立行动、携带记忆、路由权限／信息、连接尺度或改变合理反事实结论者不可被无损聚合；其余可抽象，但须保存接口、异质性、结算与未知。

### C. 什么叫因果闭合？

**[P]** 因果闭合是作用域与重要性相对的“无重大孤儿”原则：每一重大变化都有合格来源，每一重大行动有后果，每一外部输入通过声明接口，每一行动只使用当时可得信息，实际历史不被作者临时干预。它允许随机、外生因素和多层原因，不要求决定论或无限细节。

### D. 如何确定模拟分辨率？

**[P]** 先由问题和对照识别机制，再找出聚合会改变机制／结果的最低细度，以证据支持的最高细度封顶，并用多尺度模式和聚合稳健性检查。分辨率是八维向量且可异质；因果下限超过证据上限时，必须保留未知或降低主张，而非补造细节。

### E. 国家／社会／制度是否应该作为动态历史主体？

**[P]** 国家与组织在形成稳定决策、代表、资源、信息和执行能力时应作为动态主体，并能形成、转化、分裂和失能。制度必须动态，但通常作为规则／程序／分配结构而非有意图主体。社会、阶级与民族默认是人口、关系或认同类别，只有经组织、代表和动员才取得有限集体主体性。

### F. 模拟、观察、解释三者如何结合？

**[P]** 模拟负责生成有条件的世界后果；观察负责把世界经行动者、测量和档案过滤成不完备痕迹；解释负责以问题、证据、机制、对照和叙事形成可争论主张。证据约束模拟，模拟暴露机制后果，观察模型制造可知边界，解释再以异常与替代解释反向审查；但模拟不能自证，观察不透明，解释不能新增事实。

## 8.5 对 ELBA 1890／1891 边界的特别含义

**[P]** Foundational Canon 截至 1890-12-31，1891-01-01 以后由 HWS 生成的边界，在认识论上应理解为一次**证据制度转换**，而不是历史真实性的断裂：

- 1890 年及以前主要承担 Reality Inheritance、来源与反事实宪制的资格；
- 1891 年及以后主要承担因果闭合、动态行动者、观察损失和治理正当性的资格；
- 两侧通过 Day-0 状态、认知差、制度能力、关系与未决过程连续相接；
- 生成后历史不能因来自 HWS 就降低来源与解释纪律，也不能伪称拥有真实世界的经验地面真值；
- Canonical Timeline 是经治理承诺的发生记录，Historiographical Product 是对该记录及其证据的解释，二者不能合并。

这也解释了为什么通用 agent shell、无历史证据的精确默认、空白 perception 和制度映射不足是 blocking defect：它们会让 1891 的行动看似从 1890 继承，实际却由无资格抽象接管。

## 8.6 最终评审判断

**[P]** ELBA WORLD V3 若要自称“历史世界”，其首要成熟标志不应是产生更多国家、事件、人物或散文，而应是：

> **任何重大历史变化都能在多重时间、有限知识、动态主体、物质约束和跨界关系中被生成；任何史学断言都能在不完备观察、来源资格、因果对照和叙事责任中被审查；两者之间没有作者暗手，也没有全知捷径。**

一旦这一条件成立，世界可以有空白而不虚假，可以有偶然而不任意，可以有叙事而不把叙事冒充世界，可以使用 AI 而不把 AI 冒充历史权威。

---

# 9 Open Questions

以下问题不能由本评审单方面关闭。它们应在任何实现设计之前由作者、史学治理与方法论审查明确裁决。

## 9.1 本体与世界边界

1. **世界范围如何声明？** “欧洲世界”与“全球关系负责的欧洲聚焦世界”应如何区分？哪些域外过程必须内生，哪些可留在边界？
2. **重大性阈值 μ 如何按领域变化？** 对战争、财政、人口、合法性、文化和环境是否可使用同一判断原则？
3. **缺席地区如何存在？** 它们是外部状态、关系节点、未知域，还是只有在发生连接时才进入本体？
4. **自然环境的地位是什么？** 气候、疾病与生态应在何种情况下成为动态系统，而非外部冲击？
5. **同一实体的跨时身份如何裁决？** 名称连续、法律连续、组织连续与因果连续发生冲突时，以何者为主？

## 9.2 因果与反事实

6. **历史因果闭合的重大性阈值由谁裁定？** 是否允许不同 EHS 对同一遗漏作出不同判断？
7. **结构性原因如何与具体机制连接？** 何时“国家能力弱”是解释，何时只是待解释的标签？
8. **随机性的本体地位是什么？** 它代表真实不可约偶然、认识无知，还是模型未解析机制？三者如何标记区分？
9. **Foundational Counterfactual 的邻近性如何维护？** 三项宪制分歧在多代之后仍应对哪些关系承担可追溯后果？
10. **Actual Realization 的唯一性如何正当化？** 一次受治理承诺的历史与集合中大量同等可行历史之间，史学语言应如何区分“发生”与“可能”？

## 9.3 分辨率与验证

11. **因果下限与证据上限冲突时，谁有权缩小问题？** 作者、领域史家、治理者和模型审查者的权限如何分配？
12. **跨尺度稳健需要哪些观察模式？** 哪些模式来自真实历史，哪些来自 ELBA 自身 Canon，二者的证据地位如何区分？
13. **何时允许局部提高分辨率？** 是因果敏感、证据出现、叙事重要，还是三者必须同时满足？
14. **如何避免验证回路？** 若同一资料既构造初始世界、又校准机制、又评估输出，独立支持还剩多少？
15. **反事实后 1891+ 的具体现实性如何表述？** “内部合格”“历史上可行”“类比支持”“经验验证”应如何建立严格词汇层级？

## 9.4 动态主体

16. **集体主体资格能否分领域？** 一个国家可能在外交上行动统一、在财政或军事上却高度碎片化；主体性是否应按行动域判定？
17. **非正式组织何时成为主体？** 宫廷圈、金融网络、秘密结社、报刊公共和跨国侨民网络的边界如何证成？
18. **“社会”何时获得发言资格？** 民调不存在或代表机制薄弱时，如何避免由精英来源代言人口整体？
19. **制度能否在有限意义上取得 agency？** 若程序自动触发结果，应称制度行动、组织行动，还是机制作用？
20. **主体责任与因果责任如何区分？** 一个组织造成结果不等于其意图结果，史学文本需使用何种责任词汇？

## 9.5 EHS 与 AI 史学

21. **EHS 的正式名称与定义是否接受？** 本文提出的 *ELBA Historiographical Subject* 目前不是权威术语。
22. **EHS 的“史学现在”在哪里？** 它是每月结束、每年结束、1891 以后某一固定时点，还是随产品而变？后见范围随之改变。
23. **EHS 可访问哪些层？** Canon、qualified trace、非实际反事实和未公开世界状态之间需要何种认识权限原则？
24. **谁承担最终史学责任？** 当人、AI、规则和来源共同产出解释时，应如何指定可追责的批准者与异议者？
25. **多重 EHS 如何共存？** 是否允许国家史、社会史、全球史、性别史、环境史和殖民地视角对同一 Canon 形成互不归并的解释？
26. **AI 生成内容如何保持永久来源标记？** 怎样防止后续检索把旧生成文本当作独立史料？
27. **训练语料与档案不平等如何审计？** 对较少数字化、非主流语言和被压制群体，缺失应如何进入解释而非被模型平滑掉？

## 9.6 项目权威需要裁决的七项优先问题

若只允许先裁决七项，本评审建议依次处理：

1. 正式接受、修订或否决 MSC-1 至 MSC-8 作为“历史世界”资格定义；
2. 正式接受、改名或否决“作用域—接口型历史因果闭合”；
3. 确定重大性阈值与世界边界的权威归属；
4. 接受“最低因果充分分辨率／证据上限”作为分辨率基本法；
5. 接受国家、组织、制度、社会的条件性主体分类；
6. 确定 EHS 的名称、史学时点、证据访问边界与问责主体；
7. 确认模拟结果不得自证、内部世界真值不得自动升级为史学事实。

## 9.7 已审阅的 ELBA 内部依据

本评审核对了下列项目材料，其作用是确定 ELBA 既有边界，而非充当外部学术证据：

- `ELBA_WORLD_SYSTEM_ARCHITECTURE_WORKFLOW_ADDENDUM_v2.0.1.md`
- `ELBA_WORLD_PROJECT_STATE_CHECKPOINT_1891_01_LOCAL_READY_v1.0_MASTER_DOSSIER.docx`
- `ELBA_WORLD_MAIN_GOVERNANCE_WORKFLOW_CALIBRATION_AND_CORRECTION_DIRECTIVE_v1.0.md`
- `ELBA_WORLD_MONTHLY_CANONICAL_PRODUCTION_LOOP_v1.0.md`
- `EUROPE_1890_CAMPAIGN_CANDIDATE_v1.1.0_GOVERNANCE_REVIEW.json`

从这些材料中确认的核心约束包括：Foundational Canon／Day-0／HWS／Actual Realization／Canonical Timeline／Historiographical Product 分层；Reality Inheritance；UNKNOWN/fail-closed；perception 与 true state 分离；参数默认值不是历史证据；generic actor／institution shell 可构成阻断；no Seed Shopping／no Future Peek；Actual Realization 与集合／基准分离；以及 Timeline、Prose、Historiographical Audit 的事实与解释边界。

## 9.8 主要学术文献与项目索引

### 历史哲学、因果、反事实与叙事

- Carl G. Hempel, [“The Function of General Laws in History” (1942)](https://www.pdcnet.org/jphil/content/jphil_1942_0039_0002_0035_0048).
- Max Weber, [Stanford Encyclopedia of Philosophy: “Max Weber”](https://plato.stanford.edu/entries/weber/).
- James D. Fearon, [“Counterfactuals and Hypothesis Testing in Political Science” (1991)](https://www.cambridge.org/core/journals/world-politics/article/counterfactuals-and-hypothesis-testing-in-political-science/1DE902D41097CEF599E73F84A47BBE4).
- James Woodward, [*Making Things Happen* 及研究说明](https://www.jameswoodward.org/books).
- David Collier, [“Understanding Process Tracing” (2011)](https://polisci.berkeley.edu/sites/default/files/people/u3827/Understanding%20Process%20Tracing.pdf).
- James Mahoney, [“The Logic of Process Tracing Tests in the Social Sciences” (2012)](https://journals.sagepub.com/doi/abs/10.1177/0049124112437709).
- Arthur C. Danto, [“Narrative Sentences” (1962)](https://www.jstor.org/stable/2504460).
- Paul Ricoeur, [*Time and Narrative*](https://press.uchicago.edu/ucp/books/book/chicago/T/bo5962044.html).
- Marc Bloch, [*The Historian's Craft*](https://books.google.com/books/about/The_Historian_s_Craft.html?id=YZdCcT_1Z8YC).
- Carlo Ginzburg, [“Clues: Roots of an Evidential Paradigm”](https://www.jstor.org/stable/656747).

### 全球史、世界史与 Annales

- Sebastian Conrad, [*What Is Global History?* 的 AHR 评述](https://academic.oup.com/ahr/article-abstract/122/4/1180/4320247).
- Jürgen Osterhammel 与 Stefanie Gänger 编, [*Rethinking Global History*](https://www.cambridge.org/core/services/aop-cambridge-core/content/view/1D010F83188D4571D56C7DD411B9194A/9781009444040AR.pdf/Rethinking_Global_History.pdf?event-type=FTLA).
- Michael Werner 与 Bénédicte Zimmermann, [“Beyond Comparison: Histoire Croisée and the Challenge of Reflexivity”](https://is.muni.cz/el/1421/jaro2012/FAV195/um/33393320/33393324/Histoire_croisee-Werner-Zimmermann.pdf).
- Immanuel Wallerstein, [*World-Systems Analysis: An Introduction*](https://read.dukeupress.edu/books/book/1881/World-Systems-AnalysisAn-Introduction).
- Kenneth Pomeranz, [*The Great Divergence*](https://www.jstor.org/stable/j.ctt7sv80).
- Fernand Braudel, [“Histoire et Sciences sociales: La longue durée” (1958)](https://www.persee.fr/doc/ahess_0395-2649_1958_num_13_4_2781).
- Reinhart Koselleck, [*Sediments of Time* 导言](https://www.sup.org/books/theory-and-philosophy/sediments-time/excerpt/introduction).

### Cliodynamics、复杂系统与 ABM

- Peter Turchin, [“Arise Cliodynamics” (2008)](https://peterturchin.com/publications/arise-cliodynamics/).
- Peter Turchin, [“Toward Cliodynamics” (2011)](https://escholarship.org/content/qt82s3p5hj/qt82s3p5hj_noSplash_a82962152f71a69f417338dc4606e73b.pdf).
- Seshat Global History Databank, [项目说明](https://seshat-db.com/whoweare/)与[数据文档](https://seshat-global-history-databank.github.io/seshat/).
- Christian E. Beheim 等, [“Treatment of missing data determined conclusions regarding moralizing gods” (2021)](https://dash.harvard.edu/bitstreams/38e4b887-9cc4-4e3b-b347-5905ff1b321d/download).
- Joshua M. Epstein, [“Agent-Based Computational Models and Generative Social Science” (1999)](https://cdanfort.w3.uvm.edu/csc-reading-group/epstein-complexity-1999.pdf).
- Joshua M. Epstein 与 Robert Axtell, [*Growing Artificial Societies*](https://direct.mit.edu/books/monograph/2503/Growing-Artificial-SocietiesSocial-Science-from).
- Volker Grimm 等, [ODD Protocol update (2020)](https://www.jasss.org/23/2/7.html).
- Volker Grimm 等, [“Pattern-Oriented Modeling of Agent-Based Complex Systems” (2005)](https://www.jacobweiner.dk/download/grimm-et-al-2005.pdf).
- Artificial Anasazi 历史—考古 ABM 实践，[Santa Fe Institute 项目页](https://www.santafe.edu/research/results/working-papers/understanding-anasazi-culture-change-through-agent).
- Lars-Erik Cederman, [*Emergent Actors in World Politics*](https://icr.ethz.ch/publications/emergent/).

### 制度、国家与集体行动者

- Douglass C. North, [*Institutions, Institutional Change and Economic Performance*](https://books.google.com/books/about/Institutions_Institutional_Change_and_Ec.html?id=oFnWbTqgNPYC).
- James G. March 与 Johan P. Olsen, [“The New Institutionalism” (1984)](https://www.cambridge.org/core/journals/american-political-science-review/article/new-institutionalism-organizational-factors-in-political-life/08291C1B13C55F098BE1C2A76C07A169).
- Peter B. Evans、Dietrich Rueschemeyer 与 Theda Skocpol 编, [*Bringing the State Back In*](https://books.google.com/books/about/Bringing_the_State_Back_In.html?id=6MtVAgAAQBAJ).
- Christian List 与 Philip Pettit, [*Group Agency*](https://academic.oup.com/book/3619/chapter/144929271).
- Anthony Giddens, [*The Constitution of Society*](https://books.google.com/books/about/The_Constitution_of_Society.html?id=x2bf4g9Z6ZwC).

### 数字人文、来源与计算史学

- [CIDOC Conceptual Reference Model](https://cidoc-crm.org/).
- [W3C PROV-O](https://www.w3.org/TR/prov-o/).
- [Text Encoding Initiative Guidelines](https://guidelines.tei-c.de/en/html/).
- [World Historical Gazetteer](https://whgazetteer.org/).
- Johanna Drucker, [“Humanities Approaches to Graphical Display” (2011)](https://www.digitalhumanities.org/dhq/vol/5/1/000091/000091.html).
- Lara Putnam, [“The Transnational and the Text-Searchable” (2016)](https://academic.oup.com/ahr/article/121/2/377/2581842).
- Michel-Rolph Trouillot, [*Silencing the Past* 项目页](https://www.lib.uchicago.edu/collex/exhibits/history-on-the-edges-michel-rolph-trouillots-caribbean/silencing-the-past/).
- Lauren F. Klein, [“The Image of Absence” (2013)](https://read.dukeupress.edu/american-literature/article-abstract/85/4/661/4953/The-Image-of-Absence-Archival-Silence-Data).

### 模拟认识论与社会认识论

- Mary S. Morgan 与 Margaret Morrison 编, [*Models as Mediators*](https://www.cambridge.org/core/books/models-as-mediators/FBB3EA4AECAF824AD6F1E6C650CAE3AE).
- Eric Winsberg, [*Science in the Age of Computer Simulation*](https://press.uchicago.edu/ucp/books/book/chicago/S/bo9003670.html).
- Wendy S. Parker, [“Evidence and Knowledge from Computer Simulation” (2022)](https://link.springer.com/article/10.1007/s10670-020-00260-1).
- Donna Haraway, [“Situated Knowledges” (1988)](https://www.jstor.org/stable/3178066).
- Ronald N. Giere, [“Distributed Cognition without Distributed Knowing” (2007)](https://www.tandfonline.com/doi/abs/10.1080/02691720701674197).
- Helen Longino, [社会认识论综述](https://plato.stanford.edu/entries/scientific-knowledge-social/).

### AI 与史学实践

- American Historical Association, [Guiding Principles for Artificial Intelligence in History Education (2025)](https://www.historians.org/resource/guiding-principles-for-artificial-intelligence-in-history-education/).
- Yannis Assael 等, [“Restoring and attributing ancient texts using deep neural networks” (Ithaca, 2022)](https://www.nature.com/articles/s41586-022-04448-z).
- [Transkribus](https://www.transkribus.org/)及其[研究综述](https://link.springer.com/article/10.1007/s10502-022-09397-0).
- [Living with Machines](https://www.turing.ac.uk/research/research-projects/living-machines).
- Jakob Hauser 等, [“Large Language Models' Expert-level Global History Knowledge Benchmark (HiST-LLM)” (NeurIPS 2024)](https://proceedings.neurips.cc/paper_files/paper/2024/file/38cc5cba8e513547b96bc326e25610dc-Paper-Datasets_and_Benchmarks_Track.pdf).
- [“Mapping the Latent Past: Assessing Large Language Models as Research Tools in Digital History” (2025)](https://journalofdigitalhistory.org/en/article/JZx9gw7iwGxb).
- Yaniv Fox, [*Using Generative AI in Historical Practice* (2026)](https://www.cambridge.org/core/elements/using-generative-ai-in-historical-practice/7C1392A6E9DBD379FAA42E2D16A6D45B).

## 9.9 停止线

本评审已完成研究问题 A—F 的系统综合，给出了历史世界最低充分条件、实体与抽象判准、历史因果闭合理论、分辨率治理原则、动态主体理论、模拟—观察—解释关系，以及 EHS／AI 史学的权限边界。本文到此停止，不进入实现、工程修改、代码方案或 Canon 制定。
