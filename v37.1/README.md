# V37.1 · 视觉资产与步行漫游基线

本目录存放西湖大学云谷校区 **V37.1（2026-12-16）** 的机位库、步行路线、建议补拍清单与 Blender 辅助脚本；两份内置全部贴图的主 `.blend` 模型文件在 GitHub Release 提供。

## 目录内容

| 文件 | 说明 |
|---|---|
| `shots.json` | 固定验收机位参数表（覆盖全校主要地标、桥梁、书院、图书馆与总览） |
| `路线.json` | 27 条单段走线与 19 条连续步行路线配置（含脚下支撑、随行高度与阻挡核对数据） |
| `现场补拍.json` / `补拍点.json` | 14 处开放公共区域的建议补拍机位与水平视场角（FOV）参数 |
| `open_walk.py` | 启动 `Yungu_V37.1_Walk.blend` 时自动切至 EEVEE RENDERED 视口（只改当前会话，不写文件） |
| `focus.py` | 读取 `shots.json` 在 Walk 模型中快速定位到指定步行起点 |
| `field_view.py` | 读取 `现场补拍.json` 在三维视口中生成临时补拍建议机位（按编号查看，按 `0` 看总图） |
| `render.py` | 基于 `shots.json` 的批量 Cycles 渲染脚本（自动检测 OPTIX / 回退 CPU） |

## 快速上手

1. 从 [Releases](../../releases/tag/v0.7.0) 下载：
   - **`Yungu_V37.1_Studio.blend`**：完整视觉编辑工程（6,809 对象、33.07M 独立可见三角、124 张打包贴图、902 材质、377 台机位），适合出图渲染与高细节二次编辑。
   - **`Yungu_V37.1_Walk.blend`**：轻量化漫游工程，适合在 Blender 中流畅第一人称行走体验。
2. 将下载的 `.blend` 放到本目录（`v37.1/`）下，用 **Blender 5.2.1 LTS** 直接打开：
   - 漫游快捷启动（PowerShell）：
     ```powershell
     & "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" Yungu_V37.1_Walk.blend --python open_walk.py
     ```
     进入后将鼠标移入 3D 视口，按 `Shift + `` `（或按 `F3` 搜索 `Walk Navigation`）即可使用 `W/A/S/D` 漫游。
   - 查看 14 处建议补拍点总图（不修改模型）：
     ```powershell
     & "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" Yungu_V37.1_Walk.blend --python field_view.py -- 0
     ```
     将末尾 `0` 改为 `1`–`14` 可逐一查看对应建议补拍视角。

## 已知精度边界与优先补拍方向

- **已覆盖的视觉优势**：成熟树冠与灌木层次、南门题字 alpha 与花境、双食堂四坡屋面、图书馆立面竖梃与周边大树、B17E 曲桥形态、校外城市上下文与 19 条步行路线。
- **已知待核区域**：学术环北弧两站横向存在约 3 m 分歧；图书馆三至六层内部挑空、阅览台级数与内部楼梯为低精度推定；H4 东/北界与中央院坪形状、讲席住宅其余组团、南门外边界及万怡酒店天际线仍待实景补证；部分 Walk 树冠为多面体简化轮廓。
- **如只能补拍一组照片**：优先拍图书馆三至五层转折、阅览岛两侧与上部采光（建议水平视角 68°–72°，每层平台正反各拍一张，含本层与下一跑交界）；其次为 H4 西北口朝东南院坪、白曲桥下游净高与两岸、南岸栈桥东西端侧面。
