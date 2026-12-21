# 厄尔巴岛世界 | 项目导览

项目的目标是模拟厄尔巴岛所处的历史世界，分析模拟留下的证据，再写成历史文本。这里按来源保留材料。旧世界线、候选模拟状态、历史运行结果和作者确认的设定各有自己的适用范围。

## 最先阅读的材料

- [1814–1890 基础设定](Documents/Desktop/1814-1890/FOUNDATIONAL_CANON_1814_1890_v1.0.md) 与 [1890 年边界](Documents/Desktop/1814-1890/FOUNDATIONAL_CANON_1890_BOUNDARY_STATE_v1.0.md)
- [作者对世界结构的决定](Documents/Desktop/1814-1890/AUTHORIAL_WORLD_STRUCTURE_RESOLUTION_1890_v1.0.md) 与 [提取裁定](Documents/Desktop/1814-1890/FOUNDATIONAL_CANON_EXTRACTION_ADJUDICATION_v1.0.md)
- [桌面原稿](Documents/Desktop/1814-1890/) 中另收三份延伸至 1918 年的旧世界线文稿，涉及史学文学、军事力量和国家详述。解释 1891 年模拟前，先核对使用的是哪条世界线。
- [史学体系对话记录](Documents/Conversations/史学体系对话记录.txt) 和 [治理接管对话](Documents/Conversations/)
- [国旗和象征体系](Documents/Symbols/) · [地图](Documents/Desktop/Elba2021OSM.png) · [架构研究与写作](Documents/Research/) · [架构评审](ARCH_REVIEW_2026_08/)
- [从下载目录保留的历史材料](Archive/Downloads/厄尔巴岛世界/) · [总档与检查点](Archive/Downloads/厄尔巴岛世界文档/) · [其他交接及发布资料](Archive/Downloads/)

## 历史文本版本

| 月份 | 工程来源 | 下载目录来源 |
| --- | --- | --- |
| 1891 年 1 月 | [通史](History/GeneralHistory/ELBA_WORLD_GENERAL_HISTORY_1891_01_v1.0.docx) | [另一份历史文稿](History/Downloads/ELBA_WORLD_JANUARY_1891_CANONICAL_HISTORY_v1.0.docx) |
| 1891 年 2 月 | [41,059 字节版本](History/GeneralHistory/ELBA_WORLD_GENERAL_HISTORY_1891_02_v1.0.docx) | [201,518 字节版本](History/Downloads/ELBA_WORLD_GENERAL_HISTORY_1891_02_v1.0.docx) |

字节数来自整理前清单。两份二月通史都沿用原文件名，未指定哪一份为定稿。另见 [时间线](History/CanonicalTimeline/) 和 [历史写作及治理记录](Governance/)。

## 源码入口

| 需要寻找的内容 | 位置 |
| --- | --- |
| HWS 3.5.0 模拟引擎 | [发行目录](HWS/sources/hws350/HWS_3.5.0_RELEASE/) · [引擎代码](HWS/sources/hws350/HWS_3.5.0_RELEASE/hws32/) |
| 史学系统 | [EHS](EHS/v1.0.0/) · [来源生态](EHS/baselines/) · [研究](EHS/research/) |
| V3 模块 | [世界运行时](ENGINEERING_TRANSITION_2026_08/ROUND_2_WORKSPACE/src/python/elba_world_runtime/) · [史学模块](ENGINEERING_TRANSITION_2026_08/ROUND_2_WORKSPACE/src/python/elba_ehs/) |
| SR 模拟工程 | [操作说明](SIMULATION_RUNTIME_2026_09/README.md) · [源码](SIMULATION_RUNTIME_2026_09/src/elba_simulation_runtime/) · [候选数据](SIMULATION_RUNTIME_2026_09/src/elba_simulation_runtime/resources/) |
| Day-0 和启动工具 | [实现值和分类](HWS/sources/day1_launch_v1.0.2/realization/) · [工具](HWS/sources/day1_launch_v1.0.2/tools/) · [验证](HWS/sources/day1_launch_v1.0.2/tests/) |
| 历史运行材料 | [第三次尝试](HWS/sources/run001_attempt3/) · [1891 年 2 月状态](HWS/sources/canonical_1891_02/) |
| 控制器的两个来源 | [主工程](HWS/controller/hwsctl/) · [独立版本](Archive/Standalone_HWS/controller/hwsctl/) |

## 交接说明

原工程说明保留在 [README.md](README.md)。上面的资料按来源分目录，保留原版本。采集时没有执行项目、测试或安装程序，也没有变更 Canon 和 Actual。运行环境、原 Git 历史、临时目录和缓存没有整体迁入。

同级的 LOCAL_ONLY 另存大批历史运行材料、旧版源码、账号迁移资料、WPS 文档、差异文件及收尾记录。部分封存包改放在 Archive/HWS，第三次尝试中的账号交接文件另存本机。这里提供的是供阅读与接手的快照。按原绝对路径运行或重放前，需要另行核对依赖与原始输入。

对话记录、历史包和文稿可能包含私人内容。该目录供私人交接。复制核对结果保存在项目外的 REPORTS 中。
