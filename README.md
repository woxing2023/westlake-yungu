# 西湖大学云谷校区 · 细化模型与 Assetto Corsa

**v0.6.0-dev**：补入科研楼实体凹凸挂板和横向板缝、图书馆塔身竖向深缝；细化石材颗粒与树冠，减小水波以保留倒影，更新 4K 天空及日间光照。详见 [实景细部与日间光照](docs/DETAIL_LIGHTING_V6.md)。

默认 GLB / FBX 保留校园原景。赛道独立按需加载，切回校园后恢复局部窄桥、草坪和树木。学术环固定描点及约 **2.393 公里、8 米宽校内路线**沿用既有设计；原景与转换机制见 [校园原景与可选赛道](docs/CAMPUS_GROUNDSCAPE_V5.md)。

**目标仍是逐步逼近 1:1；图纸描点、照片拟合与实测尺寸分别记录，目前不能称为全校已测量验收的完整 1:1 模型。AC 实机未验证。**

## 直接使用

- [Assetto Corsa 安装包（Release 下载）](../../releases/download/v0.6.0/westlake_yungu_AC_0.6.0-dev.zip)：解压运行 `Install.cmd`，选择原版 AC 安装目录。安装器会备份这张赛道的已有版本。
- 可编辑源码：`git clone` 本仓库即可（生成代码、贴图清单、查看器与验证记录全在仓库内）；成品大模型在 [Releases](../../releases/tag/v0.6.0) 逐个下载。：包含 BLEND、FBX、GLB、材质、生成代码、查看器与验证记录。
- 本地模型：[Blender](../../releases/download/v0.6.0/westlake_yungu.blend) · [FBX](../../releases/download/v0.6.0/westlake_yungu.fbx) · [GLB](../../releases/download/v0.6.0/westlake_yungu.glb)。
- [游戏接入说明](docs/ASSETTO_CORSA.md)：Content Manager 双布局、CSP 水面、安装与实际试车步骤。

在项目目录启动本地预览：

```bash
python3 tools/serve_preview.py --open
```

打开 <http://127.0.0.1:8765/preview/>。远程 IDE 需转发 **8765** 端口。所有模型、PBR 贴图、环境贴图和 Three.js 都从本地加载。

查看器左栏可选择晴日或柔光天空，顶部切换校园与赛道；底部有鸟瞰、建筑、图书馆、行政楼、服务中心、食堂、水岸和路面视角。左栏「沿线预览」自动沿校内线路移动相机，检查移步换景；它不模拟车辆物理。实际赛车请在 Content Manager 选择 `Campus Drive` 或 `Campus Circuit`，切换布局需退出当前驾驶场次。首次用 Practice、零对手、维修位出发；包内未包含已实测的 AI 快线、维修线或多人赛事调校。

## 各部分建模记录

| 部位 | 当前模型与依据 | 检查入口 |
|---|---|---|
| 图书馆与塔 | 独立重建退台主馆、外部阶梯、细翼幕墙和玻璃栏杆；108 m 塔改为连续梭形曲面、错位观景带、钛板分缝与金属微法线 | [建模与实景对应](docs/TOWER_RECONSTRUCTION.md) |
| 学术环花园 | 26 块非对称草坪、连通石铺和 60 个固定图面树冠中心；取消旧放射路、圆环树列；核对环的中心、半径与开口端 | [图纸与实际网格核对](docs/CORE_LANDSCAPE.md) |
| 行政楼 / 服务中心 / 食堂 | 各自独立的拱形外廊、九层圆顶遮阳构件、开放楼梯与食堂柱廊；可直接切换近景 | [照片与几何对应](docs/DETAIL_RECONSTRUCTION_V4.md) |
| 建筑近景 | 凹入玻璃面、实体竖梃、深白框、细窗框及窗内遮帘变化；图书馆采用独立立面几何 | [精度边界](docs/ACCURACY.md) |
| 地面与树木 | 扫描沥青、石铺、混凝土、树皮的颜色／法线／粗糙度贴图；分叉树干与透明叶簇，核心树位来自固定描点表 | [素材来源与许可](assets/cc0/README.md) |
| 水系 | 挖除水面下的草地、独立河床、驳岸与压顶；浏览器实时平面倒影和缓慢波纹；Blender 物理反射，AC 提供基础法线及 CSP 动态水配置 | [显示与游戏差异](docs/ASSETTO_CORSA.md) |
| 校内路线 | 南门内侧 → 西南科研庭院 → 学术岛西侧 → 图书馆南侧 → 东北科研区 → 体育馆西侧 → 东南水岸 → 南门 | [路线原图审查](references/v2/route/plan_route_audit.json) |

[凹凸挂板近景](renders/research_cladding_detail.png) · [塔基近景](renders/library_tower_base_detail.png) · [校园鸟瞰](renders/campus_aerial.png) · [学术环](renders/academic_core.png) · [图书馆与塔](renders/library_tower_detail.png) · [会堂柱廊](renders/auditorium_colonnade_detail.png) · [交流中心](renders/exchange_center_detail.png) · [水岸](renders/waterfront_detail.png) · [驾驶视角](renders/circuit_driver_view.png)。另有 [行政楼](renders/administration_arch_detail.png)、[服务中心](renders/student_service_detail.png)、[食堂外廊](renders/canteen_colonnade_detail.png) 和 [南部公共建筑](renders/south_precinct_detail.png)。新增 [水岸台阶](renders/water_steps_detail.png) 、[南广场地面](renders/forecourt_ground_detail.png) 和 [同视角赛道布设](renders/forecourt_event_conversion.png)。这些是实际模型渲染。

## 赛道如何切换

默认 GLB / FBX 完全不包含两种驾驶改造；浏览器首次点击赛道时载入独立覆盖层，并同步处理可恢复的局部景观。Blender 使用场景自定义属性 `race_mode` 一键切换。两个 AC 游戏布局分别加载独立路面。`Campus Drive` 加入用于游戏连通的平缓道路；`Campus Circuit` 加入三处缓坡桥面、弯道布设、起终点和 12 个维修位。最高设计起伏 **1.8 m**，最大纵坡约 **3.42%**，连续过渡以保持道路接缝平顺。三处起伏是虚拟赛车改造，不声称校园实际存在相同高差。

图书馆与北庭院附近按图面草坪和固定树位避让；窄口不加会侵入花园的临时路肩/护栏。学术环建筑内部和核心步道不被拓宽成赛道。校外边界道路作为普通环境保留，比赛路线在校内。

全场景路面/出生位/维修连接采样、实际路面与草坪投影、碰撞网格及独立 KN5 读取检查的结果保存在 `game/`。这些检查不代替 Windows 上的游戏加载、轮胎接触、圈速触发、CSP 水效果与方向盘反馈验证。

## 精度与来源

[REFERENCES.md](docs/REFERENCES.md) 汇总原始来源；[ACCURACY.md](docs/ACCURACY.md) 列出每部分能验证到的程度。图书馆的总高与观景标高有设计院公开尺寸，核心草坪和树冠位置可在 HENN 图上逐项对照。塔截面/冠部曲率、部分楼高、各树种、校园高程、河宽和未拍到的立面仍含估计。

采用约 `0.863 m / 2000 像素原图像素` 的多建筑配准尺度；图纸中印刷标尺与这些空间基准有差异，未直接照搬。图书馆南侧 HENN 与 OSM 轮廓也有约 7 m 的来源差异，本版以图纸与当前重建建筑为路线约束，在审计中保留差异。

参考照片只用于本地研究；下载包不包含这些照片。随模型分发的扫描材质均来自 Poly Haven CC0；它们是相似材料素材，并非在校园现场扫描。

## 可复现构建

```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python tools/fetch_pbr_assets.py
.venv/bin/python tools/build_campus.py
.venv/bin/python tools/audit_replica_v3.py
.venv/bin/python tools/audit_details_v4.py
.venv/bin/python tools/audit_groundscape_v5.py
.venv/bin/python tools/audit_refinement_v6.py
.venv/bin/python tools/audit_core_landscape.py --geometry-only
.venv/bin/python tools/audit_core_low_objects.py
.venv/bin/python tools/ac_build.py model/scene.json --no-zip
.venv/bin/python tools/ac_geometry_qa.py model/scene.json --output game/geometry-qa.json
# Blender 导出：需兼容 Python 3.11 的 bpy 4.5.3
.venv/bin/python tools/blender_export.py --render
```

主几何入口为 `tools/build_campus.py`；`refinement_v6.py` 管理本轮挂板与米制材质，`groundscape_v5.py` 管理地面重建与可恢复替换；`architecture_v4.py` 管理本轮公共建筑与食堂，`architecture_v3.py` 和 `hydrology_v3.py` 管理剖面建筑及工程水位；`detail_tower.py`、`core_landscape.py`、`realism.py` 和 `interior_route.py` 管理图书馆、图纸景观、材质植被和赛车。米制坐标为 X 东、Y 上、Z 南。`model/scene.json` 是可再生成中间数据，源码包不重复装入这个大型文件。

模型生成前检查贴图摘要；输出按真实 float32 存储精度核对退化与绕序，保证 GLB 和 KN5 使用同一份几何。改完建筑或线路应重跑几何、核心景观和游戏包验证。最终构建统计见 [build_report.json](model/build_report.json)。
