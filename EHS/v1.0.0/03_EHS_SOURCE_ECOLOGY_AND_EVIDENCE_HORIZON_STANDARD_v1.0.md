# EHS SOURCE ECOLOGY & EVIDENCE HORIZON STANDARD v1.0

## 1. 目的
防止 Project Ontology 直接冒充历史知识。Source Ecology 不生成“支持 Canon 的拟真证据”，而描述社会怎样留下、过滤、保存和开放关于自己的痕迹。

## 2. Source Ecology 的最小链
对每一类史料/痕迹至少描述：
1. underlying occurrence / state；
2. observability：谁可能看到；
3. record production：为何记录、以什么制度分类；
4. contemporaneous distortion：审查、宣传、错误、统计口径、语言；
5. transmission / copying；
6. preservation / destruction；
7. restriction / secrecy；
8. opening / access date or condition；
9. discovery probability / cataloguing；
10. corroboration routes；
11. historian inference ceiling；
12. narrative precision ceiling。

## 3. Source classes
EHS v1.0 允许但不强制穷尽以下类：
- OFFICIAL_ADMINISTRATIVE
- DIPLOMATIC
- MILITARY
- FISCAL_STATISTICAL
- LEGAL_JUDICIAL
- PARLIAMENTARY_POLITICAL
- PRESS_PUBLIC
- PRIVATE_CORRESPONDENCE_DIARY
- ASSOCIATIONAL_COMMERCIAL
- RELIGIOUS_LOCAL
- MATERIAL_SPATIAL
- TESTIMONY_MEMORY
- LATER_COMPILATION

世界具体机构必须有项目证据才可实例化；缺失时记录 `UNMODELED/UNKNOWN`，不得凭史学常识自动补造具体档案馆、报纸、日记。

## 4. Evidence epistemic classes
- `DOCUMENTED`：有可定位史料直接支持。
- `CORROBORATED`：多源或独立路径互证。
- `STRONGLY_INFERRED`：间接证据形成强推断。
- `PROVISIONAL_INFERENCE`：可研究但不能作为成熟断言。
- `UNAVAILABLE`：在当前 evidence horizon 不可知。
- `MODEL_ONLY`：仅项目本体/HWS知道；不是史家证据。

`MODEL_ONLY` 只能用于 anti-error control，禁止进入史家 claim 的证据列表。

## 5. Evidence Horizon
每项研究必须声明：
- historiographical present；
- latest admissible source date；
- archival opening assumptions；
- geographical/institutional access scope；
- languages / cataloguing limitations（如相关）；
- reconstruction methods；
- exclusions。

不得使用 retrospective horizon 之后产生的证据，也不得把后来可知的结果倒装成当时证据。

## 6. 精度纪律
### Ontic Precision
保留在 O-domain，例如 HWS 内部精确人口。

### Evidential Precision
史料可能只支持区间、估计、方向、相对变化或完全未知。应记录 `precision_form`：exact / interval / rounded / ordinal / directional / qualitative / unavailable。

### Narrative Precision
由研究问题决定。即使 exact evidence 存在，只要精确数字不改变论证，可在综合中舍弃、四舍五入或仅描述方向；必须保留不误导原则。

## 7. Source bias / silence
每个 evidence dossier 至少考虑：
- 谁更容易留下记录；
- 谁被制度分类而非自我表述；
- 什么行为不会进入国家档案；
- 保存与开放是否系统性偏向某些机构/阶层；
- “缺少记录”能否真的推断“没有发生”。

## 8. Foundational Canon / 1891+ 的差异
1814—1890 的 Foundational Canon 已存在独立 Evidence/Provenance 基础；EHS 可继承其 qualified source/claim 关系。1891+ simulated past 的 historian knowledge 不得因 Canon 自动产生；需要 EHS Source Ecology / evidence-horizon reconstruction。

## 9. v1.0 初始状态
本版本建立**制度与 schema**，不虚构填满 1891+ 史料世界。当前 `SOURCE_ECOLOGY_BASELINE_STATUS = INITIAL_MODEL_REQUIRED`。这不阻止 Canon continuation，但阻止把 January/February 立即重写成 mature General History。


## 学术基础与来源分层

本体系不声称存在一个统一的“现代史学教条”。它把依据分为三类：

1. **专业实践底线 / broad professional norms**：证据可追踪、史料批判、解释可争论、视角不等于任意相对主义、学术共同体通过批判改进解释。
2. **理论传统 / theoretical resources**：Collingwood、Gadamer、Danto、Ricoeur、Koselleck、Braudel、Sewell、历史距离、档案理论、process tracing 等为不同问题提供概念资源；它们彼此并非全部同义，也不构成一套学界统一理论。
3. **ELBA 项目推导 / project-original methodology**：四个时钟、Horizon Sensitivity、Actor latent state 作为 anti-anachronism control、Writer Firewall、Historian-Analyst + Historiographical Red-Team、CURRENT MATURE SYNTHESIS 等，是本项目在上述传统基础上的制度化设计，不冒充现成学界术语。

主要校准文献：
- American Historical Association, *Statement on Standards of Professional Conduct*（2023修订版）。
- American Historical Association, *Guiding Principles for Artificial Intelligence in History Education*（2025）。
- R. G. Collingwood, *The Idea of History*；相关哲学史综述见 Stanford Encyclopedia of Philosophy。
- Hans-Georg Gadamer, *Truth and Method*；相关解释学综述见 Stanford Encyclopedia of Philosophy。
- Arthur C. Danto, *Analytical Philosophy of History* / *Narration and Knowledge*。
- Paul Ricoeur, *Time and Narrative*；*Memory, History, Forgetting*。
- Reinhart Koselleck, *Futures Past*。
- Fernand Braudel, longue durée / multiple temporalities 传统。
- William H. Sewell Jr., “Historical Events as Transformations of Structures” (1996)。
- Mark Salber Phillips, *On Historical Distance*。
- Henry Rousso, *The Latest Catastrophe: History, the Present, the Contemporary* (2016)。
- Andrew Bennett & Jeffrey T. Checkel (eds.), *Process Tracing* (Cambridge, 2015)。
- Christopher Gerteis, “Writing Against the Machine: Computational Authorship and Historical Writing” (2026), DOI 10.1111/1468-229x.70092。
- Noah J. Kim-Baumann & Torsten Hiltmann, “HistoRAG” (2026), arXiv:2606.18103。
- Lirong Gao et al., “Can LLMs Act as Historians? … ProHist-Bench” (ACL 2026), DOI 10.18653/v1/2026.acl-long.1378。
- Jiahao Qiu et al., “HistBench and HistAgent” (2025), arXiv:2505.20246。
