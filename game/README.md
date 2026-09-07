# 西湖大学云谷校区 · Assetto Corsa

这是公开参考资料辅助重建的校园外观模型及虚拟赛道，版本 `0.5.0-dev`。包含真正的 KN5 模型和两套布局；**已做文件与几何检查，尚未在游戏中实测**。它不是经过测绘的数字孪生，也不代表校园真实举办赛车活动。

1. 完整解压安装包，关闭当前 AC 驾驶场次。
2. 双击 `Install.cmd`。安装器验证 SHA-256，只安装 `content/tracks/westlake_yungu`，原有同名版本会备份。
3. 打开 `Select-Freeroam.url`（校园驾驶）或 `Select-Circuit.url`（赛道练习），在 Content Manager 中检查车辆、方向盘后点 Go。

安装器无法找到游戏时，可指定路径：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\Install.ps1 -AssettoCorsaPath "D:\SteamLibrary\steamapps\common\assettocorsa"
```

`Drive-Freeroam.url` 和 `Drive-Circuit.url` 会请求直接启动相应练习场次，使用 Content Manager 的默认可用车辆。快捷方式需要 Content Manager 注册 `acmanager:` 协议；若未注册，直接在 CM 搜索 `Westlake Yungu`、选择对应布局。切换前须退出当前驾驶场次。

赛道模式改为约 2.393 km 的校园内部线路，沿科研庭院、图书馆南侧、河桥和体育馆西侧穿行，保留学术环内部园林。三处浅桥起伏仅是赛道布局可关闭的游戏设计，约 1.5–1.8 m；校园驾驶不加载它们。临时维修区在南门行政前庭，12 个泊位。首次只选 **Practice、零 AI 对手**。本版没有 AI 线路，不能宣称已经完成 AI 比赛或多人游戏支持。请先验证生成落地、整圈碰撞、维修区出入、计时门和材质表现。

`validation.json` 记录文件检查；`geometry-qa.json` 记录沿路和车位采样；`external-parser-validation.json` 记录独立第三方 reader 的读取比对。检查通过不代表游戏物理引擎已经验证。

支持对象为原版 Assetto Corsa，不能把该 KN5 包直接用于 ACC 或 AC EVO。手动安装、移除与恢复方式见 `INSTALL.txt`。

路面和水面内嵌法线纹理，树叶使用 alpha 裁切。安装 Custom Shaders Patch 时，包内 `extension/ext_config.ini` 会启用可选的动态水纹与反射；没有 CSP 时使用原版 AC 的法线和高光表现。两者尚未实机渲染验证。

本版校园共享模型已移除连续驾驶改造道路。Campus Drive 与 Campus Circuit 各自加载自己的虚拟道路层；纯校园几何可在可编辑模型包的 Blender 校园集合中查看。

完整校园原景单独提供 GLB/FBX/BLEND 和浏览器预览；两套 AC 布局均包含为游戏连通而设的虚拟路面。局部草坪、窄桥和树木的恢复记录见源码包 `model/conversion_manifest.json`。
