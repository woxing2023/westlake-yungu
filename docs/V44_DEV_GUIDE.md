# 云谷校区 V44 · 继续开发与独立复建指南（开源脱敏版）

> 本文由 V44 工程原版 `继续开发.md` 脱敏整理。

## 1. 环境准备与独立复建

仓库内的 `v44/` 目录保存了全部可读源码（`src/`、`work/`）和校园母数据（`master/`）。如需在本地从零复建 `Yungu_V44.blend`，请同时下载 GitHub Release 中的 **`Yungu_V44_rebuild_assets.zip`**（内含经清洗的 `assets/` 原生构件 `.blend` 库、PBR 贴图、`.npz` 几何供体与完整复建目录结构）。

### 运行环境要求

- **Blender 5.2.1 LTS**（默认路径 `C:\Program Files\Blender Foundation\Blender 5.2\blender.exe`，其他路径请设置环境变量 `BLENDER_EXE`）
- **Python 3.10+**，安装依赖：`numpy`、`shapely>=2.1`、`scipy`、`opencv-python`、`pillow`
- **gcc**（用于编译 `src/z44.c` 高速几何辅助库）

### 执行命令（Windows PowerShell）

解压 `Yungu_V44_rebuild_assets.zip` 到独立空目录（例如 `G:\yungu_v44_src`），在该目录中运行（目标输出目录必须是**不存在或为空**的新目录，防止覆盖已有工程）：

```powershell
python -B -X utf8 src/rebuild44.py ../Yungu44_rebuilt
```

入口脚本会依次执行：复制必要源文件 → 核验原生资产库（`audit libraries`）→ 派生母数据（`derive`）→ 全质量合场（`build`）→ 重开提取（`read44`）→ 结构守卫检查（`guard44`）→ 保存相机渲染（`B18N`、`B18Run`、`HWest`、`LibSide`、`Quay`、`SportEdge`）→ 原件拓扑/UV/材质槽复核（`audit`）→ 接面与剖面检查（`contacts43`、`sections44`）→ 终验（`verify`）。任一环节失败均会以非零状态退出。

如只需对已有工作副本重跑检查与 6 张验收渲染：

```powershell
python -B -X utf8 src/rebuild44.py --check-existing
```

如需比对两次独立复建结果是否几何/材质/检查一致：

```powershell
python -B -X utf8 src/checkcopy44.py ../Yungu44_rebuilt
```

> 说明：Blender 每次保存的压缩文件字节哈希不同，属正常现象；几何、材质、对象、实物检查和分层投影结果应保持一致。

---

## 2. 二次开发需保留的坐标与模块约定

- **坐标系与航片换算**：从 `master/campus.json`、`ground.m.json`、`network.json` 出发。局部坐标 **X 东、Y 北、Z 上**，单位米。SAT25 航片左上像素 `(u, v)` 换算公式为：
  `X = (u - 3536) * 0.25769`，`Y = (1738 - v) * 0.25769`。
  水面显示高程 `-3 m` 为相对示意，非实测标高。
- **桥梁与下穿**：桥源见 `master/bridges.json`（`production44`）与 `master/crossings44.json`。`spans44.py` 按对象号从 `assets/structure44/` 装配独立部件，`banks44.py` 与 `shorework44.py` 处理接岸。**切勿按上层桥面投影裁切下层红径。**
- **图书中心外梯**：数据在 `master/steps.json`（`library44`）与 `work/stairs/donors/`。分层对准后，西南、东南起步分别向北移约 3.5 m、2.1 m 以避开车道，窄梯按外墙移约 4 m；三层以上仅局部推定。`shore44.json` 与 `quay44.py` 维持北岸坐阶、步面、鼻口与折台对应。
- **H3/H4 西前场与绿化**：西前场草坪 `V44-H34-GRASS` 必须在铺装分区内独立开孔。`repairs44.json` 记录新旧边缘、路面裁决和移树；`library43.json`、`surfaces44.json`、`recovered.json`、`nursery43.json` 记录关键源件清单。
- **依赖哈希校验**：`master/facts44.json` 记录核心模块与供体的 SHA-256。修改脚本后先在独立副本完成复建核验，再有意更新 `facts44.json` 中的依赖散列。

---

## 3. 下一阶段优先消缺清单

1. 处理体育馆东侧与北侧场地的硬折、`B12East` 桥后裸土块、`SportJct` 遮挡斑马线的树木；
2. 修正 20 号桥西岸端部和 17 号桥邻近挡墙、学术环及各学院前坪边界；
3. 结合 [V37.1 vs V44 对比](V37.1_VS_V44_COMPARISON.md) 与 [迁移缺口与路线](MIGRATION_GAP_AND_ROADMAP.md)，逐步恢复 V37.1 成熟树冠与近景材质，同时保留 V44 的桥梁与空间拓扑成果；
4. 保持 H5 下沉区缺测状态、北部桥型归属及未定位小构筑物的显式标记，不凭猜测填死。
