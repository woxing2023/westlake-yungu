# V44 · 结构母数据与可程序化复建工程

本目录存放西湖大学云谷校区 **V44（2026-12-17）** 的轻量可审计源码、结构化校园母数据与验收清单；大体积三维模型与原生构件 `.blend` 库通过 GitHub Release 提供。

## 目录结构

| 路径 | 内容说明 |
|---|---|
| `src/` | 60 个 Python 模块 + 1 个 C 加速模块（`z44.c`），涵盖母数据派生、Blender 合场、重开提取、结构守卫检查与独立复建入口 `rebuild44.py` |
| `master/` | 52 个结构化 JSON 母数据（校园总图 `campus.json`、地表分类 `ground.m.json`、路网 `network.json`、桥梁 `bridges.json`/`crossings44.json`、基准 `datum.json`、原生资产账本 `library43.json`/`placement43.json`、跨版初值 `match44.json` 等） |
| `work/` | `rebuild44.py` 调用的分区专项脚本与规则 JSON（`central`、`fronts`、`waters`、`public`、`housing`、`land`、`commons`、`meadow`、`street`、`stairs`） |
| `checks/` | 正式重开检查汇总（`V44/result.json`、`V44/过水轴.csv`、`V44/未通过与待辨.csv`、`fromzero.json`、`verify.json` 等） |
| `input/` | 独立 101 项原片到母数据索引表与只读文件散列登记 |

## 如何使用

1. **直接打开 V44 场景**：前往 [Releases](../../releases/tag/v0.7.0) 下载 `Yungu_V44.blend`，用 **Blender 5.2.1 LTS** 直接打开（贴图全内置，无外链）。
2. **本地从零复建**：前往 [Releases](../../releases/tag/v0.7.0) 下载 `Yungu_V44_rebuild_assets.zip`（含清洗后的 `assets/` 原生构件 `.blend`、PBR 贴图与 `.npz` 供体），解压后按 [V44 继续开发与独立复建指南](../docs/V44_DEV_GUIDE.md) 运行 `python -B -X utf8 src/rebuild44.py ../Yungu44_rebuilt`。
3. **版本选型参考**：查看 [V37.1 与 V44 实证调研](../docs/V37.1_VS_V44_COMPARISON.md) 和 [V44 打开与验收说明](../docs/V44_OPEN_AND_ACCEPTANCE.md)。
