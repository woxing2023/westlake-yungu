# 云谷校园三维查看器 · v0.3

在项目根目录运行 `python3 tools/serve_preview.py --open`，打开 <http://127.0.0.1:8765/preview/>。远程 IDE 转发 8765 端口；不要直接以 `file://` 打开。所有模型、材质、环境贴图和 Three.js 本地加载。

- 校园模式隐藏所有虚拟驾驶连通道路。顶部切换校园与赛车模式，加入/移除独立赛车路面、缓坡、路肩、护栏、起点与维修设施。
- 底部切换鸟瞰、学术建筑、图书馆、水岸和路面视角。近景支持鼠标旋转、滚轮缩放、右键平移。
- 左栏「沿线预览」以相机沿校内线路前进，查看科研庭院、图书馆、桥面和东南水岸的连续变化；再次点击暂停。切换校园或按 WASD 可停止自动预览。
- 路面视角 WASD/方向键移动、拖动转向、Shift 加速。相机功能没有车辆物理、碰撞与计时；实际赛车使用 AC。
- 树木、建筑、水面和标注可分别开关。校内及西北外河采用各自水位的实时平面反射、缓慢变化的波纹；材质使用 HDR 环境反射、扫描法线和粗糙度。
- Content Manager 按钮与生成的预设相连，需要在本机先安装原版 Assetto Corsa、Content Manager 和新赛道包。只有点击按钮才会唤起外部程序。

模型约 962 万三角面，使用内嵌材质 GLB，首次载入需要时间；浏览器应启用硬件加速。Shader/帧率因设备而异，Blender 渲染与 AC 的水面不会逐像素相同。

系统开启“减少动态效果”时，静止画面暂停环境动画和重复反射计算；改变视角、图层或开始漫游会重新绘制，模型细节保持完整。

实际浏览器验证结果、模型 SHA256 与截图列表见 [qa-results.json](qa-results.json)。检查涵盖本地模型/环境加载、平面倒影、水面时间更新、双向场景切换、图层、所有相机、沿线预览/暂停、WASD/复位、来源对话框、本地文件链接和移动端布局。浏览器检查没有启动赛车游戏。

[校园](screenshots/campus.png) · [赛道](screenshots/circuit.png) · [图书馆](screenshots/library.png) · [水岸](screenshots/waterside.png) · [移动端](screenshots/mobile.png)

许可证：[THIRD_PARTY.md](THIRD_PARTY.md)、[扫描材质 CC0](../assets/cc0/README.md)。来源和精度说明：[ACCURACY.md](../docs/ACCURACY.md)。
