# Assetto Corsa 接入与赛道布设

本项目面向 **2014 年发行的原版 Assetto Corsa**。产物包括真正的 KN5 二进制模型、物理路面、起点、维修区泊位、计时门和两套独立布局。本环境没有运行 Windows 版游戏，不能将文件解析通过写成“已经实机可玩”。模型本身属于公开参考资料辅助的外观重建，尺寸、道路与赛车设施包含推定和虚拟设计。

## 安装与一键切换

解压 `dist/westlake_yungu_AC_0.6.0-dev.zip` 后，双击 `Install.cmd`。安装器自动寻找 Steam 库，验证内容文件 SHA-256，再复制到游戏的 `content/tracks/westlake_yungu`。旧版放入 `_westlake_backups`，安装失败可恢复；它不修改车辆、CSP 或用户配置。也可手动复制包内的这一单个赛道文件夹。

在 Content Manager 中搜索 `Westlake Yungu`，选择：

| 布局 | 用途 | 内容 |
|---|---|---|
| Campus Drive / freeroam | 校园驾驶、模型巡游 | 共享校园 + 独立平缓虚拟驾驶道路，1 个道路出生点 |
| Campus Circuit / circuit | 校内庭院穿行练习 | 加载护栏、路肩、发车门、维修区及 12 个泊位 |

包内 `Select-Freeroam.url`、`Select-Circuit.url` 一键选择布局并打开练习配置；`Drive-*.url` 请求直接启动该布局的单人 Practice，使用 Content Manager 的默认可用车辆。首次先用 `Select` 检查车辆与方向盘配置。快捷方式依赖 Content Manager 注册的 `acmanager:` 协议，Windows 无法打开时可直接用 CM 布局选择器。

**切换布局需要退出当前驾驶场次，再启动新场次。** AC 不支持在一场驾驶中直接替换已加载的碰撞网格。浏览器预览里的即时切换是模型预览功能。

快捷方式的协议、`race/quick` 命令、`preset` 与 `loadPreset` 参数，以及 `TrackId=westlake_yungu/circuit` 形式已核对 Content Manager 开发者源代码：[协议注册](https://github.com/gro-ove/actools/blob/e5e5c94b8dee7511def0b670bfd5dbb233831c11/AcManager.Tools/Helpers/CustomUriSchemeHelper.cs)、[启动处理](https://github.com/gro-ove/actools/blob/e5e5c94b8dee7511def0b670bfd5dbb233831c11/AcManager/Tools/ArgumentsHandler.Race.cs)、[预设字段](https://github.com/gro-ove/actools/blob/e5e5c94b8dee7511def0b670bfd5dbb233831c11/AcManager/Pages/Drive/QuickDrive.xaml.cs)。本机没有进行 Windows 协议唤起测试。

## 赛道怎样布设

v0.2 将赛车移入校园内部，路线约 **2.393 km、8.0 m 宽**，长度最终以 `game/validation.json` 的计算值为准。它依次经过南门行政前庭、学术科研群西南服务庭院、学术岛西侧、图书馆南阶梯前道路、北侧科研建筑与河桥、体育馆西侧、东南水岸，再回到南门内横路。路线与图纸叠加见 [`interior_route_plan_overlay.png`](../references/v2/route/interior_route_plan_overlay.png)。

学术环内部花园不进入赛车线路，图纸上的园路和树位由校园景观模型独立保留。赛道沿服务通道与现有硬质铺地做虚拟活动布设；8.0 m 宽度、临时护栏和赛车化路面不是现场测绘结论。图书馆南侧专门避开新重建的南阶梯，西侧科研庭院的慢弯提供建筑近景，体育馆西侧则打开河岸和运动场视线。

- 起终点设在南门以内的行政楼南侧横路，12 个发车位沿连续直线交错排列。
- 维修区改为行政楼之间已有硬质前庭上的 12 个紧凑车位；两排各 6 位，中间保留通行空间，有独立的物理入口、出口。旧版虚构的大型维修棚已取消。
- 计时门放在起终点、图书馆南侧、体育馆西侧，均从实际 XYZ 路线插值生成；桥坡不再被当作水平面处理。
- 三处浅桥隆起分别约 1.5–1.8 m，最大纵坡约 3.42%。**这些高程是可关闭的游戏设计，不是校园实测高程。** `Campus Drive` 使用独立平缓驾驶改造路面，`Campus Circuit` 叠加起伏；源码设置 `RACE_RELIEF=False` 可重建无起伏赛道。
- 赛道专属物体保存在 `layout_circuit.kn5`，校园模型与服务路在 `campus.kn5` 中共享。物理命名使用 `1ROAD*`、`1PIT*`、`1KERB*`、`1GRASS*`、`1WALL*`。各布局的 `data/surfaces.ini` 定义模拟摩擦与赛道有效区，参数未经现场测量。[路面配置字段的开发者实现](https://github.com/nendotools/ac-track-tools/blob/3940bb90614efb82707a0964836563b11dd11f7f/lib/configs/surface.py)

改路线应修改 `tools/interior_route.py` 的控制点并重建网格，再运行 KN5 打包与几何检查。只移动可视护栏不会改变物理路面。

## 路面、树叶和水面材质

KN5 导出会内嵌 diffuse 和 `txNormal` 纹理，路面、水岸和建筑的法线细节在原版 AC 中由 `ksPerPixelNM` 表现。切线依据真实 UV 方向计算；glTF/OpenGL 法线的绿色通道转换成 DirectX 约定。叶簇使用保留 PNG alpha 的 DDS、alpha-to-coverage 与 `ksPerPixelAT`/`ksPerPixelAT_NM`，不会以不透明矩形显示。[AcTools 材质字段](https://github.com/gro-ove/actools/blob/master/AcTools/Kn5File/Kn5Material.cs)、[透明混合枚举](https://github.com/gro-ove/actools/blob/master/AcTools/Kn5File/Kn5MaterialBlendMode.cs)。

原版 AC 的材质模型不等同于 glTF 的完整 PBR：ORM 中的 AO 烘入漫反射，粗糙度参数换算为镜面强度与指数；没有把 glTF 的 ORM 原样塞入语义不同的 AC `txMaps`。

包内 `extension/ext_config.ini` 另带 **Custom Shaders Patch（CSP）可选水面升级**，调用 CSP 开发者维护的 `Material_Water` 模板，使用池塘模式和双层法线产生动态水纹与环境反射。没有 CSP 时，内嵌水面法线、高光及校园模型仍可加载；动态水面效果需要安装 CSP。配置依据 [CSP 官方水面模板](https://github.com/ac-custom-shaders-patch/acc-extension-config/blob/master/config/tracks/common/materials_track.ini)。当前没有 AC/CSP 实机渲染验证，不能保证不同 CSP 版本或天气预设下的曝光一致。

## 重建与检查

在项目根目录运行，Python 依赖仅需要 NumPy 和 Pillow：

```bash
python tools/ac_build.py model/scene.json --no-zip
python tools/ac_geometry_qa.py model/scene.json --output game/geometry-qa.json
python tools/ac_visual_qa.py model/scene.json
python tools/ac_validate.py game/content/tracks/westlake_yungu/*.kn5
```

`ac_build.py` 从 JSON 网格直接生成 KN5 v6。每个顶点含 position、normal、UV、tangent，索引用 16 bit；材质使用 AC 标准 shader，并内嵌从 PNG 转换的带完整 mipmap 的 DDS。节点矩阵使用 Y 向上、米制、平移位于矩阵第 12–14 项的行向量形式。格式与 [AcTools 的 KN5 writer](https://github.com/gro-ove/actools/blob/e5e5c94b8dee7511def0b670bfd5dbb233831c11/AcTools/Kn5File/Kn5Writer.cs) 和 [二进制字符串/矩阵 writer](https://github.com/gro-ove/actools/blob/e5e5c94b8dee7511def0b670bfd5dbb233831c11/AcTools/ExtendedBinaryWriter.cs) 核对；本项目独立实现，不需要在 Linux 上伪造 FBX 或等待 ksEditor 手动转换。

`ac_validate.py` 不导入 writer，重新逐字节读取并检查文件边界、DDS 图片、材质引用、索引、法线、包围球、退化三角和绕序。`ac_geometry_qa.py` 每 2.5 m 检查中线及距边缘 0.6 m 的两条采样线，并检查出生车位的 2 × 4.6 m 轮廓；维修区连接路径还检查护栏相交，并检查纵坡、坡度变化、最小弯半径与闭合接缝。点采样无法证明所有车辆在任意速度下都有完整碰撞间隙。

`ac_visual_qa.py` 另按 1 m 间距检查三条车道上方的低位不透明可视网格，并检测桥栏杆、球场网与行车采样段相交，用来发现“碰撞路面正确，但旧桥面或装饰物仍穿入车辆”的问题。透明裁切树叶需要结合渲染审查，不能仅凭叶片矩形作判断。

另用 [MarvinSt 的独立 KN5 reader](https://github.com/MarvinSt/kn5-obj-converter/blob/5de5ccdb0a7ade3a8dac8583d4558397b3045b14/convert.py) 读取产物并比对网格计数。记录在 `game/external-parser-validation.json`，包含 parser 和 KN5 的 SHA-256。第三方代码未随包分发；单独取得并检查 `convert.py` 后可以运行：

```bash
python tools/ac_external_validate.py --parser /path/to/convert.py
```

该验证器要求 parser 的 SHA-256 与已审阅版本完全一致。第三方 reader 存在返回值 `textures` 被局部变量覆盖的问题，因此只使用其正确解析的材料和节点字段，未修改其解析实现。

最终 UI 封面更新后运行 `python tools/ac_build.py --package-only`，然后运行 `python tools/ac_archive_validate.py`。后者重读压缩包检查 CRC、全部内容清单、归档 SHA-256，以及 KN5、物理采样、图纸净距和可见遮挡报告是否对应同一个当前 `scene.json`；未解决的实际路面侵占或遮挡会阻止验证通过。

地图文件的坐标偏移和缩放方式参照 [Content Manager 的 TrackMapRenderer](https://github.com/gro-ove/actools/blob/e5e5c94b8dee7511def0b670bfd5dbb233831c11/AcTools.Render/Kn5SpecificSpecial/TrackMapRenderer.cs)，地图实际来自本模型路线，不是下载的其他赛道地图。

## 第一次游戏验证应做什么

先使用 Practice、零 AI 对手、默认晴天。检查车辆能否生成且稳定落在柏油上、方向是否正确、整圈有无掉落和碰撞穿透、维修区能否进出、计时门是否正确触发，然后再调整材质曝光和镜面表现。`Documents/Assetto Corsa/logs/log.txt` 和 `errors.txt` 可帮助定位无法加载的对象或材质。通过这些检查后才能将版本状态改为游戏验证完成。

本版**没有生成 `fast_lane.ai` 或 `pit_lane.ai`**。用几何中线写一个看似 AI 文件的替代品不能代表游戏已经能带 AI 比赛。需要在 AC 中开启开发者 AI 应用，实际驾驶录制完整闭合快线和维修区线路，再检查方向、边界、进出区及不同车辆的刹车表现。完成前请继续使用零 AI 的 Practice。圈数、AI 比赛与多人服务器还需各自测试。

## 其他赛车引擎

KN5 包专用于原版 Assetto Corsa。项目中的 GLB/网格源可作为其他引擎的中间素材，但 BeamNG、rFactor 2 等需要各自的碰撞、材质、起点和 AI 数据；不能把本包直接复制进去使用。Assetto Corsa Competizione 与 Assetto Corsa EVO 也不应被当作这一 KN5 安装包的兼容目标。
