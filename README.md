# 西湖大学云谷校区三维模型开源库（westlake-yungu）

面向西湖大学同学与三维建模爱好者的非官方、开源云谷校区三维模型与程序化母数据仓库，避免大家从零重复描图、建外轮廓和搭路网。

**当前最新公开发布：`v0.7.0`（2026-12-19）**，同步公开 2026 年 12 月阶段的两条核心建模基线——**V37.1（视觉与步行基线）** 与 **V44（结构、母数据与可程序化复建基线）**，并完整保留 `v0.6.0` 的 Assetto Corsa 双布局赛道与浏览器预览工程。

![西湖大学云谷校区 V37.1 全校鸟瞰总览](renders/v0.7/v37.1_whole_overview.png)

---

## 一、先看选型：V37.1、V44、v0.6.0 怎么选？

**V44 不是 V37.1 的全面视觉升级版，两者解决的是不同问题。** 按你的实际用途直接选：

| 你的用途 | 推荐版本与文件 | 为什么选它 | 已知局限 |
|---|---|---|---|
| **直接渲染出图、做宣传片/汇报动画、二次美化视觉** | **V37.1 Studio**<br>`Yungu_V37.1_Studio.blend`（1.08 GiB） | 连续迭代到重开前的最高视觉完成度：6,809 对象、33.07M 独立可见三角、124 张打包贴图、902 材质、377 台机位；成熟树冠、花境、南门题字、立面竖梃与校外城市背景最全 | 部分早期桥位/栏杆与局部高程有推定误差；无全校程序化复建脚本 |
| **在 Blender 里流畅第一人称逛校园、看机位/补拍点** | **V37.1 Walk**<br>`Yungu_V37.1_Walk.blend`（418 MiB） | 轻量化步行工程，配 `v37.1/` 脚本可直接 EEVEE 漫游，含 27 条走线、19 条连续路线与 14 处开放补拍建议机位 | 部分远景树冠为多面体简化轮廓 |
| **空间拓扑分析、桥梁/楼梯结构研究、基于 JSON 母数据程序化开发** | **V44 正式场景 + 复建包**<br>`Yungu_V44.blend`（230 MiB）<br>`Yungu_V44_rebuild_assets.zip`（299 MiB） | 基于 SAT25 米制坐标与 52 个母数据 JSON 独立复建：21 组过水桥实体承托、下层红径与桥面分层、图书馆多跑外梯与三层内退门洞、H3/H4 长草坪开孔，源码与检查链完全可追溯 | 重开底座时地面/树冠（大量 1/27 抽稀与固定色）/相机/世界重新生成，整体观感偏薄；未知地表占 34.9%，全校地表与真实性未通过 |
| **进 Assetto Corsa（神力科莎）开车或直接导入 GLB / FBX** | **v0.6.0 Release**<br>AC 安装包 / `.glb` / `.fbx` | 含 `Campus Drive` 与 `Campus Circuit` 双布局赛道、浏览器 Three.js 预览与现成 GLB/FBX 导出 | 属于 2026-09 早期外观版，细节和桥梁结构不如 12 月基线 |

> **想接力继续把校园做得更好？** 先看实证调研 [V37.1 与 V44 对比报告](docs/V37.1_VS_V44_COMPARISON.md) 和 [分区迁移缺口与协作接力指南](docs/MIGRATION_GAP_AND_ROADMAP.md)。不要从零重画，也不要把 V44 整版直接叠在 V37.1 上；推荐**以 V37.1 为视觉资产承载底座，按对象包选择性迁入 V44 经审计的结构净增量**。

---

## 二、视觉预览与 V37.1 vs V44 同条件实拍对照

以下全部为 Blender 实际渲染图（已清除 PNG 元数据），不含任何个人实拍照片。

| 学术环、图书中心与北中轴（V37.1） | H3 / H4 书院、曲桥与河岸（V37.1） |
|---|---|
| ![学术环与图书中心](renders/v0.7/v37.1_academic_ring_library.png) | ![H3 H4 书院与河岸](renders/v0.7/v37.1_colleges_bridge.png) |

**同相机、同程序日光、同曝光 0、同 24 spp 控制变量对比（直观看出两版取舍）：**

| 视角 | V37.1（视觉资产更丰富） | V44（结构与路网更清晰，观感偏薄） |
|---|---|---|
| **北中轴双汊桥 (`B18N`)** | ![V37.1 B18N](renders/v0.7/v37.1_B18N_controlled24.png) | ![V44 B18N](renders/v0.7/v44_B18N_controlled24.png) |
| **图书中心西南 (`LibSW`)** | ![V37.1 LibSW](renders/v0.7/v37.1_LibSW_controlled24.png) | ![V44 LibSW](renders/v0.7/v44_LibSW_controlled24.png) |

![V44 H3/H4 西前场长草坪独立开孔](renders/v0.7/v44_HWest_lawn.png)
*V44 在 H3/H4 西前场两广场之间恢复了约 94.66 m² 的独立开孔长草坪、石框与座缘。*

---

## 三、快速上手指南

### 1. 下载大文件与核对 SHA-256

所有大 `.blend` 模型与配套复建资产包都在 [GitHub Release v0.7.0](https://github.com/woxing2023/westlake-yungu/releases/tag/v0.7.0) 提供（仓库本身只保留轻量源码、母数据、配置、文档与预览图）：

| Release 资产 (`v0.7.0`) | 大小 | 用途说明 |
|---|---:|---|
| [Yungu_V37.1_Studio.blend](https://github.com/woxing2023/westlake-yungu/releases/download/v0.7.0/Yungu_V37.1_Studio.blend) | 1,108.71 MiB | V37.1 完整视觉编辑工程（贴图全打包，外链为 0） |
| [Yungu_V37.1_Walk.blend](https://github.com/woxing2023/westlake-yungu/releases/download/v0.7.0/Yungu_V37.1_Walk.blend) | 418.14 MiB | V37.1 轻量化步行漫游工程（贴图全打包，外链为 0） |
| [Yungu_V44.blend](https://github.com/woxing2023/westlake-yungu/releases/download/v0.7.0/Yungu_V44.blend) | 230.19 MiB | V44 正式主场景（8,506 对象、70 打包图、外链为 0） |
| [Yungu_V44_rebuild_assets.zip](https://github.com/woxing2023/westlake-yungu/releases/download/v0.7.0/Yungu_V44_rebuild_assets.zip) | 299.11 MiB | V44 从零程序化复建离线包（含 6 个已清洗源库 `.blend`、PBR 贴图、`.npz` 供体与完整源码/母数据，不含实拍照片） |
| [SHA256SUMS.txt](https://github.com/woxing2023/westlake-yungu/releases/download/v0.7.0/SHA256SUMS.txt) | 0.4 KiB | 全部资产 SHA-256 校验值 |

下载完成后校验完整性（Windows PowerShell）：

```powershell
Get-FileHash .\Yungu_V44.blend, .\Yungu_V37.1_Studio.blend, .\Yungu_V37.1_Walk.blend, .\Yungu_V44_rebuild_assets.zip -Algorithm SHA256
```

### 2. 用 Blender 5.2 打开模型

建议使用 **Blender 5.2.1 LTS**（或兼容的 5.2.x）。三份 `.blend` 文件均已内置贴图、外链库归零，双击直接打开即可预览与渲染：

- **V44 切换验收机位**：在大纲视图搜索相机名（如 `B18N`、`LibSW`、`LibTurn`、`HWest`、`Quay`、`B12East`），选中后按 `Ctrl + 数字键盘 0` 设为活动相机，按 `数字键盘 0` 进出相机视角。详见 [V44 打开与验收说明](docs/V44_OPEN_AND_ACCEPTANCE.md)。
- **V37.1 一键漫游与补拍点查看**：把下载的 `Yungu_V37.1_Walk.blend` 放到仓库的 `v37.1/` 目录，在 PowerShell 中运行：
  ```powershell
  cd v37.1
  & "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" Yungu_V37.1_Walk.blend --python open_walk.py
  ```
  鼠标移入 3D 视口按 `Shift + `` `（或 `F3` 搜索 `Walk Navigation`）即可使用 `W/A/S/D` 步行漫游。更多脚本（`focus.py`、`field_view.py`、`render.py`）见 [v37.1/README.md](v37.1/README.md)。

### 3. 运行 V44 程序化独立复建脚本

如需修改 `master/` 母数据或 `src/` 建模脚本后从零重新生成 `Yungu_V44.blend`：

1. 安装 **Blender 5.2.1 LTS**、**Python 3.10+**（`numpy`、`shapely>=2.1`、`scipy`、`opencv-python`、`pillow`）以及 **gcc**；
2. 解压 Release 里的 `Yungu_V44_rebuild_assets.zip` 到独立空目录，进入该目录运行（目标目录必须为空）：
   ```powershell
   python -B -X utf8 src/rebuild44.py ../Yungu44_rebuilt
   ```
3. 详细坐标约定、各模块入口与依赖哈希更新方法见 [V44 继续开发与独立复建指南](docs/V44_DEV_GUIDE.md)。

---

## 四、仓库目录导览

| 目录 / 文件 | 所属版本 | 内容说明 |
|---|---|---|
| `v44/src/` | V44 | 60 个 Python 建校/检查模块 + `z44.c`（独立复建入口 `rebuild44.py`） |
| `v44/master/` | V44 | 52 个结构化校园 JSON 母数据（`campus.json`、`ground.m.json`、`network.json`、`bridges.json`、`library43.json`、`datum.json`、`match44.json` 等） |
| `v44/work/` | V44 | 分区专项脚本与规则 JSON（`central`、`fronts`、`waters`、`public`、`housing`、`land`、`commons`、`meadow`、`street`、`stairs`） |
| `v44/checks/`、`v44/input/` | V44 | 重开检查汇总、逐轴结果（`过水轴.csv`）、未通过与待辨清单（`未通过与待辨.csv`）及 101 项索引 |
| `v37.1/` | V37.1 | 固定机位库（`shots.json`）、27 条走线与 19 条步行路线（`路线.json`）、14 处补拍建议（`现场补拍.json`）及漫游/渲染辅助脚本 |
| `docs/` | 全版本 | 深度对比报告、分区迁移缺口与协作路线、V44 验收与开发文档，以及 v0.6.0 全部既有技术文档 |
| `renders/v0.7/` | v0.7.0 | 8 张清洗元数据后的代表性 Blender 渲染预览图 |
| `tools/`、`assets/`、`preview/`、`game/`、`model/`、`references/` | v0.6.0 | 保留完整的 v0.6.0 外观重建代码、Three.js 本地预览器与 Assetto Corsa 赛道生成链 |

---

## 五、已完成模块、已知差距与协作接力方向

### 已经可以直接复用的成果

- **全校米制结构化母数据**：建筑外轮廓与剖面、水系与 22 条过水轴、路网、地表分区与跨版分组偏移（`v44/master/`）。
- **核心建筑与地标**：学术环、图书中心与塔、H1–H4 书院、双食堂（C17/C18）、南门、体育馆与主要科研楼组团（V37.1 保留高细节视觉资产，V44 保留 62 集合 / 1,163 原生网格拓扑核验链）。
- **桥梁与上下层空间**：V44 补齐 21 组过水桥实体承托，分离 10/17/18 号桥上层桥面与下层红径。
- **漫游与验收体系**：V37.1 提供 377 台机位与 19 条连续步行路线；V44 提供 `guard44`/`verify` 自动化结构核查。

### 明确已知差距（避免误当“已完成”）

- **V37.1 → V44 视觉资产缺口**：六大重点区域仍有约 324+ 个候选网格（约 **359 万独立三角**，涵盖图书馆灌木/立面细部、学术环细挺、H3/H4 庭院、河岸石作、南门花境）未进入 V44 源库；V44 树冠大量抽稀且未知地表占 34.9%。
- **两版共同缺口**：全校缺少测绘级控制网；图书馆高层内部、书院背面/内院人视、学术环北弧横向误差（约 3 m）、讲席住宅外围组团与校界外景仍属推定；水面 `-3 m` 与下穿净空 `1.23 m` 均为模型内假设，**严禁用于工程或通行判断**。

### 欢迎同学直接认领的接力任务

1. **按 `v37.1/现场补拍.json` 补拍 14 处开放公共视角**（尤其图书馆三至五层楼梯转折、H4 西北口院坪、白曲桥下游净高与南门近景）；
2. **单区域对象包融合试点**：把 V44 的 B18N 中央树池/桥墩承托、H3/H4 西前场长草坪边界等净增量按局部刚性锚点迁回 V37.1，保留 V37.1 成熟植被与立面；
3. **修复 V44 已知局部瑕疵**：体育馆东/北侧场地硬折、`B12East` 桥后裸土、`SportJct` 巨树挡路，以及 `v44/src/finish.py` 的植被 LOD；
4. **导出更多引擎格式**：基于 V37.1 导出新版 GLB / Unreal / Unity / Godot 场景或新版 AC 赛道。

---

## 六、保留的 v0.6.0（Assetto Corsa 赛道与浏览器预览）入口

v0.6.0 全部既有文件均未破坏，如需跑神力科莎赛道或使用浏览器本地预览器：

- 下载 [v0.6.0 Release 资产](https://github.com/woxing2023/westlake-yungu/releases/tag/v0.6.0)（`westlake_yungu_AC_0.6.0-dev.zip`、`westlake_yungu.glb`、`westlake_yungu_scene.glb`、`westlake_yungu.fbx`、`westlake_yungu.blend`）；
- 启动本地 Three.js 预览：
  ```bash
  python3 tools/serve_preview.py --open
  ```
  打开 <http://127.0.0.1:8765/preview/>；
- 赛道安装、Content Manager 双布局（`Campus Drive` / `Campus Circuit`）与 CSP 水面说明见 [docs/ASSETTO_CORSA.md](docs/ASSETTO_CORSA.md)；v0.6.0 复现脚本与精度边界见 [docs/DETAIL_LIGHTING_V6.md](docs/DETAIL_LIGHTING_V6.md) 与 [docs/ACCURACY.md](docs/ACCURACY.md)。

---

## 七、版权边界、许可与致谢

- **不分发实拍参考照片**：本地建模期间用于对照的个人实拍原图、手机补拍原片与全景/卫片原片均未纳入本仓库或任何 Release 压缩包。
- **许可协议**（详见 [LICENSE](LICENSE)）：
  - 代码、脚本、母数据 JSON 与文档：**MIT License**；
  - 三维模型、材质贴图与渲染预览图：**CC BY-SA 4.0**。
- **资料来源与第三方归属**：详见 [NOTICE.md](NOTICE.md)（含 HENN / UAD / 西湖大学公开建筑资料、OpenStreetMap ODbL、Poly Haven CC0 通用扫描材质与免责声明）。
