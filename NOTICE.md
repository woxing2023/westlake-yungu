# NOTICE · 资料来源、素材归属与版权边界

本项目为非官方、非商业、面向学习交流与开源协作的西湖大学云谷校区三维外观重建项目。机构名称、建筑名称与公开参考资料的引用不表示相关机构参与、授权或认可本项目。

## 版权与分发边界

- **严禁且不包含个人实拍参考照片**：本地研究过程中使用的实拍参考照片、手机补拍原片、街景/全景原片与卫星影像原片（如 V44 本地 `evidence/`、`references/` 实拍原图）**均不随本仓库或 GitHub Release 分发**。
- **不授予第三方校名/字体/实拍公开传播权**：模型中的校名牌、字廓、建筑外轮廓仅作外观研究与复原参考；未核实的校名、字体、标识和现场照片公开传播权不随本工程授予。
- **免责声明**：本项目包含推定尺寸、程序化细节、施工期航片平面参考、相对显示水位与虚拟赛道设计，**不能用于实地导航、建筑工程测量或判断校园真实通行/净空条件**。

## 公开参考来源

- HENN，Westlake University 建筑项目资料：<https://www.henn.com/en/project/westlake-university>
- 西湖大学 / Westlake University，校园公开资料：<https://www.westlake.edu.cn/>
- 浙江大学建筑设计研究院 UAD，西湖大学图书馆项目介绍（gooood）：<https://www.gooood.cn/the-westlake-university-library-by-uad.htm>
- 地图参考：© OpenStreetMap contributors，数据适用 ODbL。归属及许可说明：<https://www.openstreetmap.org/copyright>

## 第三方素材

### Poly Haven CC0 通用扫描材质

用于 v0.6.0（转换为 KN5 内嵌 DDS / GLB 贴图）及 V37.1 / V44 路面、铺地、草坪、屋面与墙面通用 PBR 贴图（如 `asphalt_diff_2k.jpg`、`grass_lawn_diff_2k.jpg`、`paving_granite_diff_2k.jpg`、`wall_panel_diff_1k.jpg`、`roof_gravel_diff_1k.jpg`、`metal_brushed_diff_1k.jpg` 等）；这些均为相似通用 CC0 素材，并非校内实地扫描：

- Asphalt 02、Concrete Pavement、Concrete Layers 02、Leafy Grass、Japanese Camphor Bark、Tree Small 02 等
- v0.6.0 逐项清单与哈希：`assets/cc0/README.md`
- 许可：<https://polyhaven.com/license>（CC0 1.0）

### Assetto Corsa 相关（v0.6.0）

- **CSP 水面配置**（可选）调用 [Custom Shaders Patch 官方水材质模板](https://github.com/ac-custom-shaders-patch/acc-extension-config/blob/master/config/tracks/common/materials_track.ini)；只附带配置和自制法线，不附带 CSP 程序。
- **KN5 格式与 Content Manager 接口**的实现核对了以下开源项目源码（未随包分发）：
  - <https://github.com/gro-ove/actools>
  - <https://github.com/MarvinSt/kn5-obj-converter>
- **商标**：Assetto Corsa、Content Manager、Custom Shaders Patch 及建筑设计方的相关名称归各自权利人。本项目不附带游戏本体、车辆、Content Manager、CSP 或任何付费素材。

## 开源许可摘要

- 代码、脚本与结构化配置（`*.py`、`*.c`、`*.json`、`*.csv`、`*.md` 等）：**MIT License**（见 `LICENSE`）。
- 三维模型、材质贴图与渲染图（`.blend` / `.fbx` / `.glb` / `.kn5` / `.npz` 几何供体 / 贴图 / 渲染预览）：**CC BY-SA 4.0**（见 `LICENSE`）。
