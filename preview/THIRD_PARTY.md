# 本地依赖

Three.js **0.185.1**，从官方 npm 包 `three@0.185.1` 提取，采用 MIT 许可证，原文保留在 `vendor/THREE-LICENSE.txt`。

- `vendor/three.module.min.js`、`vendor/three.core.min.js`
- `vendor/addons/controls/OrbitControls.js`
- `vendor/addons/loaders/GLTFLoader.js`
- `vendor/addons/utils/BufferGeometryUtils.js`、`SkeletonUtils.js`

文档：https://threejs.org/docs/
源码：https://github.com/mrdoob/three.js/tree/r185

运行查看器无需 npm、CDN、外部字体或网络请求。

本版另外使用官方 `objects/Water.js` 和 `loaders/HDRLoader.js`，同为 MIT。水法线由项目生成；环境贴图与植物/地面素材见 [CC0 清单](../assets/cc0/README.md)。
