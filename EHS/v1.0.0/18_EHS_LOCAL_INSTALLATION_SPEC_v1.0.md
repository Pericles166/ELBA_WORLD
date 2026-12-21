# EHS LOCAL INSTALLATION SPEC v1.0

目标位置：`D:\ELBA_WORLD\EHS\v1.0.0` 与 `D:\ELBA_WORLD\EHS\current.json`。

安装只做：
- 验证 EHS package SHA/manifest；
- 确认 production root 存在；
- pre/post `hwsctl status + doctor + replay current`，确保 Canon boundary 和 replay identity 不变；
- 安装 EHS 文档、schemas、reference validator、activation/current pointer；
- 在 `D:\ELBA_WORLD\Governance` 写入 EHS activation/disposition 的精确副本；
- 生成安装 evidence。

安装明确不做：HWS run、March authority、Canon change、HWS/Capability/controller/GUI upgrade。
