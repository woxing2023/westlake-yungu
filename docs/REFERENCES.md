# 云谷校区：公开建模参考与证据边界

检索日期：2026-09-06。目标状态采用 2025 年全校竣工外观，图书中心补充参考 2026 年投入使用后的设计院发布资料。用户提供的鸟瞰效果图作为早期构图参考；校园建筑、道路和尺度优先以近期设计方图纸、实景和公开地理数据交叉核对。

## 已下载素材

`references/download_manifest.json` 逐张记录原始网址、页面、作者/版权归属、像素尺寸及用途。共 36 张：HENN 官方校园图纸和实景 23 张，以及 UAD 供稿的图书中心/标志塔实景及图纸 13 张。图片只作为本地观察、建模依据，不表示取得贴图、转载或公开分发授权。正式模型应使用自己制作的几何和材质；发布包不要捆绑这些参考照片或源图。

最有用的入口：

| 本地文件 | 建模用途 |
|---|---|
| `references/henn_westlakeuniversity_plan_masterplan.jpg` | 2000 × 1414 总平面，固定尺寸作为描点坐标基准 |
| `references/henn_westlakeuniversity_plan_ground_floor.jpg` | 学术环底层拓扑、条形研究楼、庭院、入口位置 |
| `references/henn_westlakeuniversity_plan_1st_floor_1.jpg` | 二层连通与环形共享空间 |
| `references/henn_westlakeuniversity_plan_3rd_floor_0.jpg` | 高层及屋顶对应关系 |
| `references/henn_westlakeuniversity_01_aerial_0_0.jpg` | 2025 完工全景，建筑体量、屋顶设备、校园植被 |
| `references/henn_westlakeuniversity_03_aerial.jpg` | 从北侧看图书馆、标志塔、学术环和会堂 |
| `references/henn_westlakeuniversity_06_academic_hall.jpg` | 圆形会堂柱列、双层圆台、屋顶和步行尺度 |
| `references/henn_westlakeuniversity_10_faculty.jpg` / `13_faculty.jpg` | 学院楼白色框架、窗格、彩色立面 |
| `references/henn_westlakeuniversity_section_library.jpg` | 图书中心阶梯体量与标志塔初步剖面 |
| `references/uad_47-the-westlake-university-library-by-uad.jpg` | 2026 设计院立面图 |
| `references/uad_43-the-westlake-university-library-by-uad.jpg` | 2026 设计院剖面图 |
| `references/raw/osm_campus_bbox.osm` | OpenStreetMap 原始节点、建筑、道路、水系、球场 |
| `references/osm_context.geojson` | 从该 OSM 文件整理的 419 个参考要素，WGS84 经纬度 |
| `references/model_ground_truth.json` | 正北、推荐比例、证实事实、假设与尺度校核 |

## 来源及已核实内容

1. [HENN：Westlake University 项目页](https://www.henn.com/en/project/westlake-university)。设计方原始来源，含总平面、楼层平面、剖面及实景。学术环有意留出开口；四学院为模块化条形建筑，用院落和环形公共空间连接；水环与生活区域通过桥梁相连。照片署名田方方，图纸署名 HENN。
2. [HENN：2025-11-11 完工新闻](https://www.henn.com/en/news/future-learning-landscapes-westlake-university-among-three-henn-designed-campuses-completed)。设计方确认最后一期完成。不要把“2023 开放”的简化英文表述当作一期启用日期。
3. [校方：云谷三期全面结顶，2024-05-30](https://cis.westlake.edu.cn/info/1022/1014.htm)。图书中心位于学术岛西北；教学中心在岛东北；四个本科书院在校区东北。标志塔于 2024-05-28 结构结顶。
4. [UAD 供稿：西湖大学图书中心，2026-05-26](https://www.gooood.cn/the-westlake-university-library-by-uad.htm)。网页明确说明内容由设计单位提供，因此建筑数据采用设计方陈述。标志塔高 108 m，30 / 54 / 84 m 处设观景平台，表皮为钛金属；图书中心于 2026-04-18 开馆。照片署名陈曦工作室。图书馆主体为退台组合，不能用单个方盒替代。
5. [UAD 项目供稿：云谷校区一期](https://www.archina.com/index.php/works/index/show/id/15289)。约 600 m 的水环；研究楼采用 10.8 × 9.6 m 标准柱网；底层层高 7.2 m，二至四层 5.2 m。这里的柱网和楼层数仅适用于对应学院研究楼，不宜套到宿舍、会堂或图书馆。
6. [校方：一期全面封顶，2020-06-30](https://its.westlake.edu.cn/info/1020/1155.htm)。学术交流中心在校园东南端，结构封顶报道计为 18 层。其他媒体出现 17 层 / 88 m，2026 年 UAD 供稿用 80 m；楼层及高度口径尚未统一，最终模型应标作约 80–88 m，避免声称测绘精度。
7. [OpenStreetMap 校区边界 way 587362728](https://www.openstreetmap.org/way/587362728) 与 [原始边界下载](https://www.openstreetmap.org/api/0.6/way/587362728/full)。名称、地址核对为墩余路 600 号云谷校区。全校约 1042 × 1076 m，边界面积约 98.9 万 m²（从公开折线作局部平面计算，非官方测绘数值）。[数据版权和许可](https://www.openstreetmap.org/copyright)：© OpenStreetMap contributors，ODbL 1.0。
8. [校方招生校园介绍](https://zh-ugadmissions.westlake.edu.cn/WhyWestlake/WestlakeCampus/) 与 [学校 2023 宣传册](https://www.westlake.edu.cn/about/zlxz/202007/P020241118593740324526.pdf)。校方使用 1495 亩总规划用地和 12 座桥梁的描述。施工阶段、范围及编号并不完全一致，12 是规划叙述，不能据此断言当前所有桥的实际总数。

## 比例校核：请勿直接使用总图的 100 m 标尺

固定的 `plan_masterplan.jpg` 是 2000 × 1414 像素。右下角印刷 100 m 标尺约 87 px，直接换算得到 1.149 m/px。但这会让校园南北达到约 1.4 km，与 OSM 约 1.08 km 及约 100 万 m²占地冲突，也放大会堂与运动场。

用 9 处可辨认建筑（会堂、行政楼、服务中心、体育馆、两栋理学楼、动物房及两座食堂）的图像中心与 OSM 轮廓外接框中心拟合，得到东西约 0.8563 m/px、南北约 0.8690 m/px。仿射拟合残差 RMS 约 1.63 m；这只表示两份参考之间的对齐误差，不代表地面真实位置误差。点位和变换见 `references/raw/registration_landmarks.json`。

首版可取统一 **0.863 m/px**，以图中会堂中心约 `(790,690)` 为局部原点，X 指东、Y 指北：`X=(px-790)*0.863`，`Y=(690-py)*0.863`。若需要紧贴公开地图，可直接使用 JSON 中完整仿射变换。总图上方为北，地图真实北与绘图轴仍可能有细小角度差；它不是带地籍控制点的测绘底图。

独立量级检查：OSM 会堂外圈约 86.2 m，图中约 100 px；OSM 学术环外接框宽约 300.6 m；主足球场 OSM 边框约 69 × 100.5 m。不能未经核实就假定草坪一定是 105 × 68 m；也不能把 400 m 跑道周长当作其长边。

## 真实性边界与下一步

公开照片可确认窗带、白色框架、金属表皮、树种大类、桥和水岸的大体形态；无法保证每扇窗、井盖、道路横坡、路缘高度和每棵树的精确位置。OSM 给出的是社区维护轮廓，可能缺楼、缺层数或有旧名称。航拍和绘图没有可用的地面控制点，现阶段不能标称厘米级复原或激光扫描赛道。

赛车路线、减速弯、护栏、轮胎墙、发车区、维修区及赛道宽度属于虚拟设计参数。已有机动车道路应与建筑轮廓及水面一起校核；学术环本身是建筑内的公共空间，不是可直接开赛车的环形公路。公开素材可以支持相当详细的外观建模，路面真实细节还需要合法获取的现场摄影、道路量测、地面控制点或授权 BIM/CAD/倾斜摄影。

## v0.2 新增实景、图纸与可分发材质

- [UAD 图书中心详图与照片](TOWER_RECONSTRUCTION.md)：新增20张平/立/剖面及近景，逐张用途与原始URL见 `references/v2/tower/download_manifest.json`，同时复核此前已有图集。
- [WES 原始景观设计项目](https://www.wes-la.de/de/?we_objectID=3156)：8张图（含2张平面）用于核对设计阶段差异。固定核心布局使用HENN2000px底图，位置表和审图见[核心景观记录](CORE_LANDSCAPE.md)。
- [Poly Haven CC0 资产](https://polyhaven.com/license)：22个扫描材质/叶片/环境文件用于实际材质，完整URL与SHA256见 `assets/cc0/manifest.json`；与校园版权照片分开保存。
- [Three.js 官方水面示例](https://threejs.org/examples/webgl_shaders_ocean.html)：浏览器平面反射实现依据；使用本地MIT许可模块，独立实时水面共享一个反射通道。
- [CSP 官方轨道材质模板](https://github.com/ac-custom-shaders-patch/acc-extension-config/blob/master/config/common/materials_track.ini)：AC水面配置依据，版本/实现边界见 `references/v2/route/ac_pipeline_sources.json`。

## v0.3 新增工程资料

新增 44 张 UAD 一期图集、206 页 2021 年变更报告和176页2019年施工实施规划。页码、使用范围、版本冲突及哪些值已进入网格，见 [1:1 复刻记录](REPLICA_1TO1.md) 和 `references/v3/replica_spec.json`。工程 PDF 和参考照片只作本地研究，不进入发行包。

## v0.4 新增实景与复核

- [Xi Chen Studio · West Lake University](https://www.chenxistudio.com/architecture/west-lake-university)：摄影师本人作品页，客户为 HENN。27 张照片的下载地址、内容分类与摘要见 `references/v4/research/detail_photos.json`；其中 17 张室外图参与外观核对，10 张室内图只保留资料索引。
- 已有 `references/exterior_collection_2026-09-06/` 的行政楼、师生服务中心、食堂图，与新增正立面和航拍交叉核对；本轮使用的具体图见 `references/v4/detail_spec.json`。
- [三期工程环境影响报告](https://zjjcmspublic.oss-cn-hangzhou-zwynet-d01-a.internet.cloud.zj.gov.cn/jcms_files/jcms1/web3249/site/attach/0/ae3edd885e7444d1a15141a2d407b88a.pdf)：PDF 第 15–16 页表 2-4 补充图书、教学和生活区的设计高度。本轮仅整理尺寸约束，尚未按未知楼号覆盖模型。

照片和工程 PDF 不随模型包分发。详细证据、实施范围及高度口径差异见 [本轮细化记录](DETAIL_RECONSTRUCTION_V4.md)。
