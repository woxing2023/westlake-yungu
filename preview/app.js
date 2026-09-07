import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { HDRLoader } from 'three/addons/loaders/HDRLoader.js';
import { Water } from 'three/addons/objects/Water.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

const $ = (id) => document.getElementById(id);
const viewport = $('viewport');
const host = $('canvas-host');
const state = { lighting: 'daylight', mode: 'campus', view: 'aerial', ready: false, meshCount: 0, trees: true, buildings: true, water: true, labels: false };
const layers = { trees: [], buildings: [], water: [], race: [] };
let raceLoadPromise, modeRequest = 0;
const allMeshes = [];
const landmarks = [];
const pickables = [];
const keys = new Set();
const presets = {
  administration: { position: [-38.3964, 3, 411.39], target: [-114.275, 10.5, 381.2214] },
  service: { position: [0.0, 3.1, 406.819], target: [82.278, 10.8, 381.2214] },
  canteen: { position: [-167.2986, 2.5, 265.118], target: [-237.692, 6, 273.3458] },
  forecourt: { position: [33.8254,39,429.674], target: [-20.1124,0,367.5084] },
  watersteps: { position: [-7.3136,4.3,329.112], target: [-32.9112,-.7,277.0026] },

  aerial: { position: [650, 870, 1130], target: [-10, 0, 60] },
  detail: { position: [160, 155, 390], target: [0, 35, 0] },
  street: { position: [-65, 2.2, -123], target: [-48, 27, -215] },
  library: { position: [78, 64, -35], target: [-75, 48, -206] },
  waterside: { position: [311.7422, 3.1, 54.852], target: [237.692, 5, 4.571] },
};
let sun, hemisphere, daylightEnvironment, softEnvironment, daylightSky, softSky, sunOffset=new THREE.Vector3(-530,950,480), waterSurface, waterSurfaces = [], routePoints = [], tourDistance = 0, touring = false, lastShadowCenter = new THREE.Vector3(1e9, 1e9, 1e9);
let renderer, scene, camera, controls, root, cameraTween, routeProjection, raceStreetPreset, lastFrame = 0;
let heading = 0, pitch = 0, drag = null, hoverDirty = false;
let renderDirty = true;
const renderedPosition = new THREE.Vector3(Infinity, Infinity, Infinity);
const renderedRotation = new THREE.Quaternion();
const pointer = new THREE.Vector2(-2, -2);
const raycaster = new THREE.Raycaster();
const screenPoint = new THREE.Vector3();
const direction = new THREE.Vector3();
const bounds = new THREE.Box3();
const temp = new THREE.Vector3();
const prefersReducedMotion = matchMedia('(prefers-reduced-motion: reduce)').matches;

function fail(message) {
  $('loading').classList.add('error');
  $('load-title').textContent = '模型暂时无法显示';
  $('load-copy').textContent = message;
  $('model-status').textContent = '模型未就绪';
}

function init() {
  try {
    const canvas = document.createElement('canvas');
    const context = canvas.getContext('webgl2', { antialias: true, alpha: false, powerPreference: 'high-performance' });
    if (!context) throw new Error('WebGL 2 is unavailable');
    renderer = new THREE.WebGLRenderer({ canvas, context, antialias: true, alpha: false, logarithmicDepthBuffer: true, powerPreference: 'high-performance' });
  } catch (error) {
    fail('浏览器无法初始化 WebGL。请启用硬件加速，或使用支持 WebGL 2 的浏览器。');
    console.error(error);
    return;
  }
  renderer.setPixelRatio(Math.min(devicePixelRatio, 1.7));
  renderer.setSize(host.clientWidth, host.clientHeight);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.AgXToneMapping;
  renderer.toneMappingExposure = 1.02;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  renderer.shadowMap.autoUpdate = false;
  renderer.shadowMap.needsUpdate = true;
  renderer.domElement.setAttribute('aria-label', '西湖大学云谷校区三维场景，可用鼠标旋转、缩放和平移');
  renderer.domElement.tabIndex = 0;
  host.appendChild(renderer.domElement);
  scene = new THREE.Scene();
  scene.background = new THREE.Color('#c9d9e6');
  scene.fog = new THREE.Fog('#c9d9e6', 2000, 5200);
  camera = new THREE.PerspectiveCamera(42, host.clientWidth / host.clientHeight, 0.5, 7000);
  controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = !prefersReducedMotion;
  controls.dampingFactor = 0.075;
  controls.minDistance = 8;
  controls.maxDistance = 3900;
  controls.maxPolarAngle = Math.PI * 0.49;
  controls.screenSpacePanning = false;
  controls.addEventListener('start', () => { cameraTween = null; });
  controls.addEventListener('change', () => { hoverDirty = true; renderDirty = true; });
  hemisphere=new THREE.HemisphereLight('#dae7f3', '#657353', .30);
  scene.add(hemisphere);
  sun = new THREE.DirectionalLight('#fff6e7', 2.7);
  sun.position.set(-530, 950, 480);
  sun.castShadow = true;
  sun.shadow.mapSize.set(4096, 4096);
  Object.assign(sun.shadow.camera, { left: -750, right: 750, top: 750, bottom: -750, near: 10, far: 2200 });
  sun.shadow.bias = -0.0001;
  sun.shadow.normalBias = .025;
  sun.shadow.camera.updateProjectionMatrix();
  scene.add(sun, sun.target);
  const ground = new THREE.Mesh(new THREE.PlaneGeometry(14000, 14000), new THREE.MeshStandardMaterial({ color: '#a6b89a', roughness: 1 }));
  ground.rotation.x = -Math.PI / 2;
  // The contextual ground must stay below the authored -5.7 m river bed.
  ground.position.y = -6;
  ground.receiveShadow = true;
  scene.add(ground);
  setView('aerial', true);
  new ResizeObserver(resize).observe(viewport);
  bindPointer();
  loadModel();
  requestAnimationFrame(animate);
}

async function loadModel() {
  try {
    const envPromise = loadEnvironment();
    const gltf = await new GLTFLoader().loadAsync('../model/westlake_yungu.glb', (event) => {
      if (event.lengthComputable) {
        const percent = Math.round(event.loaded / event.total * 100);
        $('progress-bar').style.width = `${percent}%`;
        $('load-copy').textContent = percent === 100 ? '构建场景与光照…' : `读取本地模型 · ${percent}%`;
      }
    });
    root = gltf.scene;
    scene.add(root);
    root.updateMatrixWorld(true);
    root.traverse((object) => {
      const name = object.name.toUpperCase();
      if (object.userData.layout === 'circuit' || /(^|_)RACE_/.test(name)) layers.race.push(object);
      else if (/^(TREE_|VEGETATION_|FOREST_)/.test(name)) layers.trees.push(object);
      else if (/^WATER_/.test(name)) layers.water.push(object);
      else if (/^(CAMPUS_|BUILDING_|1WALL_)/.test(name)) layers.buildings.push(object);
      if (object.isMesh) {
        allMeshes.push(object);
        object.castShadow = !/^WATER_/.test(name);
        object.receiveShadow = true;
        const mats = Array.isArray(object.material) ? object.material : [object.material];
        for (const material of mats) {
          // Keep the authored material colors and textures; only improve oblique texture sampling.
          for (const texture of [material.map, material.normalMap, material.roughnessMap, material.aoMap]) if (texture) texture.anisotropy = Math.min(12, renderer.capabilities.getMaxAnisotropy());
          if (material.alphaTest > 0) { material.alphaToCoverage = true; material.forceSinglePass = true; }
          if (/^WATER_/.test(name)) {
            material.polygonOffset = true;
            material.polygonOffsetFactor = -0.1;
            material.polygonOffsetUnits = -1;
          }
        }
        if (hasAncestorPrefix(object, ['CAMPUS_', 'BUILDING_', '1WALL_']) && object.userData.layout !== 'circuit') pickables.push(object);
      }
      if (object.userData.label || object.userData.label_zh) {
        makeLabel(object.userData.label_zh || object.userData.label, object);
      }
    });
    await envPromise;
    await createReflectiveWater();
    try {
      const response = await fetch('../model/landmarks.json');
      if (response.ok) for (const item of await response.json()) if (item.label && item.position) makeLabel(item.label, null, item.position, item.kind);
    } catch { /* GLB extras and name-based labels remain available without this optional file. */ }
    if (!landmarks.length) makeFallbackLabels();
    const config = root.userData.preview || gltf.userData?.preview;
    if (config?.cameras) {
      for (const key of Object.keys(presets)) if (config.cameras[key]?.position && config.cameras[key]?.target) presets[key] = config.cameras[key];
    }
    // Optional metadata may be provided in the GLB extras; the viewer also works without it.
    const annotations = root.userData.landmarks || gltf.userData?.landmarks || [];
    for (const item of annotations) if (item.label && item.position) makeLabel(item.label, null, item.position, item.kind);
    try {
      const response = await fetch('../model/routes.json');
      if (response.ok) {
        const routes = await response.json();
        const points = routes.circuit.map(p => new THREE.Vector3(...p));
        bounds.setFromPoints(points).getSize(temp);
        $('metric-area').textContent = `${Math.round(temp.x)} × ${Math.round(temp.z)}`;
        setupRouteMap(routes);
      }
    } catch { /* Route information is optional. */ }
    state.meshCount = allMeshes.length;
    state.ready = true;
    applyLayers();
    setView(state.view, true);
    $('loading').classList.add('loaded');
    $('model-status').textContent = 'LOCAL MODEL · 米制 GLB · 参考重建';
    window.setTimeout(() => { $('loading').hidden = true; }, 550);
    window.__YUNGU_VIEWER__ = {
      getState: () => ({ ...state, touring, landmarks: landmarks.length, raceObjects: layers.race.length, visibleRaceObjects: layers.race.filter(o => o.visible).length, campusOriginalObjects: allMeshes.filter(o => o.userData.layout === 'campus').length, visibleCampusOriginalObjects: allMeshes.filter(o => o.userData.layout === 'campus' && visibleInTree(o)).length, visibleDriveObjects: allMeshes.filter(o => o.userData.layout === 'freeroam' && visibleInTree(o)).length, camera: camera.position.toArray(), triangles: renderer.info.render.triangles }),
      setMode,
      setView,
      setTour,
      setLighting,
      getLightingState:()=>({preset:state.lighting,sunIntensity:sun.intensity,environmentIntensity:scene.environmentIntensity,sunDirection:sunOffset.clone().normalize().toArray(),backgroundIsTexture:Boolean(scene.background?.isTexture)}),
      getWaterState: () => ({ reflected: Boolean(waterSurface), time: waterSurface?.material.uniforms.time.value, levels: waterSurfaces.map(w => w.position.y), environment: Boolean(scene.environment) }),
    };
  } catch (error) {
    console.error('GLB load failed:', error);
    fail('请从项目目录运行 python3 tools/serve_preview.py，并确认 model/westlake_yungu.glb 已生成。模型加载失败时，可查看浏览器控制台了解原因。');
  }
}

function hasAncestorPrefix(object, prefixes) {
  for (let current = object; current && current !== root; current = current.parent) if (prefixes.some(p => current.name.toUpperCase().startsWith(p))) return true;
  return false;
}

function visibleInTree(object) {
  for (let current = object; current; current = current.parent) if (!current.visible) return false;
  return true;
}

function makeLabel(text, object, position, kind = 'building') {
  if (landmarks.some(item => item.text === text) || landmarks.length >= 30) return;
  const point = position ? new THREE.Vector3(...position) : new THREE.Vector3();
  if (!position) {
    const box = new THREE.Box3().setFromObject(object);
    if (box.isEmpty()) object.getWorldPosition(point);
    else { box.getCenter(point); point.y = box.max.y + 9; }
  }
  const element = document.createElement('div');
  element.className = 'building-label';
  element.textContent = text;
  $('labels').appendChild(element);
  landmarks.push({ text, point, object, element, kind });
}

function makeFallbackLabels() {
  const names = [ [/LIBRARY/, '图书馆'], [/AUDITORIUM|ACADEMIC_HALL|CEREMONIAL/, '学术会堂'], [/ACADEMIC_LOOP|ACADEMIC_RING/, '学术环'], [/ADMIN|TOWER/, '行政楼'], [/STADIUM|SPORT/, '体育运动区'], [/DORM|RESIDEN/, '居住组团'], [/CANTEEN|DINING/, '餐饮与生活设施'] ];
  for (const [pattern, text] of names) {
    const object = layers.buildings.find(o => pattern.test(o.name.toUpperCase()));
    if (object) makeLabel(text, object);
  }
}

function applyLayers() {
  renderDirty = true;
  for (const object of allMeshes) if (object.userData.layout === 'campus') object.visible = state.mode !== 'race';
  for (const key of ['buildings', 'trees', 'water']) for (const object of layers[key]) object.visible = state[key];
  for (const object of allMeshes) if (object.userData.layout === 'campus' && state.mode === 'race') object.visible = false;
  for (const object of layers.race) object.visible = state.mode === 'race';
  for (const object of allMeshes) if (object.userData.layout === 'freeroam') object.visible = false;
  $('labels').hidden = !state.labels;
  if (renderer) renderer.shadowMap.needsUpdate = true;
  $('metric-meshes').textContent = allMeshes.filter(visibleInTree).length.toLocaleString('zh-CN');
}

function setupRouteMap(routes) {
  if (!routes.circuit?.length) return;
  const points = routes.circuit;
  routePoints = points.map(p => new THREE.Vector3(...p));
  const xs = points.map(p => p[0]), zs = points.map(p => p[2]);
  const minX = Math.min(...xs), minZ = Math.min(...zs);
  const dx = Math.max(...xs) - minX, dz = Math.max(...zs) - minZ;
  const scale = 141 / Math.max(dx, dz);
  routeProjection = p => [14 + (p.x - minX) * scale + (141 - dx * scale) / 2, 14 + (p.z - minZ) * scale + (141 - dz * scale) / 2];
  $('route-path').setAttribute('d', points.map((p, i) => `${i ? 'L' : 'M'}${routeProjection({ x: p[0], z: p[2] }).join(',')}`).join(' ') + 'Z');
  const start = routeProjection({ x: points[0][0], z: points[0][2] });
  $('route-start').setAttribute('cx', start[0]);
  $('route-start').setAttribute('cy', start[1]);
  $('route-length').textContent = `${(routes.length_m / 1000).toFixed(2)} km`;
  $('route-map').querySelector('p').textContent = `规划路线 · ${routes.width || 8} m 路宽`;
  const ahead = points[Math.min(5, points.length - 1)];
  raceStreetPreset = { position: [points[0][0], points[0][1] + 1.7, points[0][2]], target: [ahead[0], ahead[1] + 1.7, ahead[2]] };
  $('route-map').hidden = state.mode !== 'race';
}

async function ensureRaceOverlay() {
  if (!raceLoadPromise) raceLoadPromise = (async () => {
    const gltf = await new GLTFLoader().loadAsync('../model/westlake_yungu_race.glb');
    gltf.scene.traverse(object => {
      if (!object.isMesh) return;
      object.castShadow = true; object.receiveShadow = true; object.visible = false;
      layers.race.push(object); allMeshes.push(object);
      for (const material of (Array.isArray(object.material) ? object.material : [object.material]))
        for (const tex of [material.map, material.normalMap, material.roughnessMap]) if (tex) tex.anisotropy = Math.min(12,renderer.capabilities.getMaxAnisotropy());
    });
    scene.add(gltf.scene); gltf.scene.updateMatrixWorld(true);
    state.meshCount = allMeshes.length;
  })().catch(error => { raceLoadPromise = null; throw error; });
  return raceLoadPromise;
}

async function setMode(mode) {
  const request = ++modeRequest;
  if (mode === 'race') {
    $('race-mode').setAttribute('aria-busy','true');
    $('mode-copy').textContent = '正在载入可选赛道设施…';
    try { await ensureRaceOverlay(); }
    catch (error) {
      if (request === modeRequest) $('mode-copy').textContent = '赛道设施读取失败，可再次点击重试。校园仍可浏览。';
      console.error('Race overlay load failed:',error); return;
    } finally { $('race-mode').removeAttribute('aria-busy'); }
    if (request !== modeRequest) return;
  }
  if (mode === 'campus' && touring) setTour(false);
  state.mode = mode;
  document.body.dataset.mode = mode;
  const racing = mode === 'race';
  for (const [id, active] of [['campus-mode', !racing], ['race-mode', racing]]) {
    $(id).classList.toggle('active', active);
    $(id).setAttribute('aria-pressed', String(active));
  }
  $('scene-number').textContent = racing ? '02 / 02' : '01 / 02';
  $('mode-heading').textContent = racing ? '校内穿行赛道' : '校园漫游';
  $('mode-copy').textContent = racing ? '临时路面、桥面和计时设施已布设。切回校园即可恢复局部草坪、树木和窄桥。' : '校园原景：水岸台阶、圆形铺装、入口水池与园路。拖动旋转，滚轮缩放，右键平移。';
  $('view-tag-text').textContent = racing ? '赛道布设预览 · 游戏内驾驶请使用 AC' : '建筑与景观预览';
  $('race-info').hidden = !racing;
  $('route-map').hidden = !racing || !routeProjection;
  applyLayers();
}

function setView(view, immediate = false) {
  renderDirty = true;
  state.view = view;
  if (touring) setTour(false);
  for (const button of document.querySelectorAll('[data-view]')) {
    const active = button.dataset.view === view;
    button.classList.toggle('active', active);
    button.setAttribute('aria-pressed', String(active));
  }
  const street = view === 'street';
  $('drive-hint').hidden = !street;
  $('navigation-hint').textContent = street ? 'WASD 移动 · 拖动转向 · Shift 加速' : '拖动旋转 · 滚轮缩放 · 右键平移';
  if (!camera) return;
  controls.enabled = !street;
  keys.clear();
  const preset = view === 'street' && state.mode === 'race' && raceStreetPreset ? raceStreetPreset : presets[view];
  const toPosition = new THREE.Vector3(...preset.position);
  const toTarget = new THREE.Vector3(...preset.target);
  if (view === 'aerial') toPosition.sub(toTarget).multiplyScalar(Math.max(1, 1.25 / camera.aspect)).add(toTarget);
  if (immediate || prefersReducedMotion) {
    camera.position.copy(toPosition);
    controls.target.copy(toTarget);
    camera.lookAt(toTarget);
    cameraTween = null;
  } else {
    cameraTween = { start: performance.now(), fromPosition: camera.position.clone(), fromTarget: controls.target.clone(), toPosition, toTarget };
  }
  const forward = toTarget.clone().sub(toPosition).normalize();
  heading = Math.atan2(forward.x, -forward.z);
  pitch = Math.asin(forward.y);
  hoverDirty = true;
  lastShadowCenter.set(1e9, 1e9, 1e9);
}

function resize() {
  if (!renderer) return;
  renderDirty = true;
  camera.aspect = host.clientWidth / host.clientHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(host.clientWidth, host.clientHeight);
}

function bindPointer() {
  const canvas = renderer.domElement;
  canvas.addEventListener('pointerdown', (event) => {
    if (state.view !== 'street') return;
    cameraTween = null;
    drag = { x: event.clientX, y: event.clientY };
    canvas.setPointerCapture(event.pointerId);
  });
  canvas.addEventListener('pointerup', () => { drag = null; });
  canvas.addEventListener('pointercancel', () => { drag = null; });
  canvas.addEventListener('pointerleave', () => { pointer.set(-2, -2); $('hover-card').hidden = true; });
  canvas.addEventListener('pointermove', (event) => {
    const rect = canvas.getBoundingClientRect();
    pointer.set((event.clientX - rect.left) / rect.width * 2 - 1, -(event.clientY - rect.top) / rect.height * 2 + 1);
    $('hover-card').style.left = `${Math.min(event.clientX - rect.left + 16, rect.width - 175)}px`;
    $('hover-card').style.top = `${event.clientY - rect.top + 18}px`;
    hoverDirty = true;
    if (drag && state.view === 'street') {
      heading -= (event.clientX - drag.x) * 0.004;
      pitch = THREE.MathUtils.clamp(pitch - (event.clientY - drag.y) * 0.003, -0.8, 0.8);
      drag = { x: event.clientX, y: event.clientY };
    }
  });
  addEventListener('keydown', (event) => {
    if (event.target instanceof HTMLInputElement || $('sources-dialog').open || event.ctrlKey || event.metaKey || event.altKey) return;
    if (touring && ['KeyW','KeyA','KeyS','KeyD','ArrowUp','ArrowDown','ArrowLeft','ArrowRight'].includes(event.code)) setTour(false);
    if (state.view === 'street' && ['KeyW', 'KeyA', 'KeyS', 'KeyD', 'ShiftLeft', 'ShiftRight', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight'].includes(event.code)) {
      event.preventDefault();
      cameraTween = null;
      keys.add(event.code);
    }
  });
  addEventListener('keyup', (event) => keys.delete(event.code));
  addEventListener('blur', () => { keys.clear(); drag = null; });
  document.addEventListener('visibilitychange', () => { if (document.hidden) keys.clear(); });
}

function moveStreet(dt) {
  const speed = keys.has('ShiftLeft') || keys.has('ShiftRight') ? 46 : 14;
  const forward = Number(keys.has('KeyW') || keys.has('ArrowUp')) - Number(keys.has('KeyS') || keys.has('ArrowDown'));
  const side = Number(keys.has('KeyD') || keys.has('ArrowRight')) - Number(keys.has('KeyA') || keys.has('ArrowLeft'));
  const scale = dt * speed / Math.max(1, Math.hypot(forward, side));
  camera.position.x += (Math.sin(heading) * forward + Math.cos(heading) * side) * scale;
  camera.position.z += (-Math.cos(heading) * forward + Math.sin(heading) * side) * scale;
  direction.set(Math.sin(heading) * Math.cos(pitch), Math.sin(pitch), -Math.cos(heading) * Math.cos(pitch));
  controls.target.copy(camera.position).addScaledVector(direction, 100);
  camera.lookAt(controls.target);
}

function updateLabels() {
  if (!state.labels) return;
  const width = host.clientWidth, height = host.clientHeight;
  const occupied = [];
  for (const marker of landmarks) {
    screenPoint.copy(marker.point).project(camera);
    const x = (screenPoint.x * 0.5 + 0.5) * width, y = (-screenPoint.y * 0.5 + 0.5) * height;
    const hidden = (marker.kind === 'race' && state.mode !== 'race') || (marker.object && !visibleInTree(marker.object)) || !state.buildings || screenPoint.z > 1 || screenPoint.z < -1 || x < 35 || x > width - 35 || y < 115 || y > height - 130 || occupied.some(p => Math.abs(p.x - x) < 100 && Math.abs(p.y - y) < 35);
    marker.element.hidden = hidden;
    if (!hidden) { marker.element.style.transform = `translate(${x}px, ${y}px) translate(-50%, -100%)`; occupied.push({ x, y }); }
  }
}

function updateHover() {
  if (!hoverDirty || !state.ready || state.view === 'street') { if (state.view === 'street') $('hover-card').hidden = true; return; }
  hoverDirty = false;
  raycaster.setFromCamera(pointer, camera);
  const hit = raycaster.intersectObjects(pickables, false).find(item => visibleInTree(item.object));
  let text = '';
  if (hit) {
    for (let object = hit.object; object && object !== root; object = object.parent) if (object.userData.label_zh || object.userData.label) { text = object.userData.label_zh || object.userData.label; break; }
    if (!text) {
      const nearest = landmarks.filter(m => m.kind !== 'race').map(m => ({ marker: m, distance: Math.hypot(m.point.x - hit.point.x, m.point.z - hit.point.z) })).sort((a, b) => a.distance - b.distance)[0];
      text = nearest && nearest.distance < 160 ? `${nearest.marker.text}周边建筑` : '校园建筑';
    }
  }
  $('hover-card').textContent = text;
  $('hover-card').hidden = !text;
}

function animate(now) {
  requestAnimationFrame(animate);
  const dt = Math.min((now - (lastFrame || now)) / 1000, 0.05);
  lastFrame = now;
  if (document.hidden) return;
  if (cameraTween) {
    const t = Math.min(1, (now - cameraTween.start) / 1050);
    const eased = 1 - (1 - t) ** 3;
    camera.position.lerpVectors(cameraTween.fromPosition, cameraTween.toPosition, eased);
    controls.target.lerpVectors(cameraTween.fromTarget, cameraTween.toTarget, eased);
    camera.lookAt(controls.target);
    if (t === 1) cameraTween = null;
  } else if (state.view === 'street') moveStreet(dt);
  else controls.update();
  updateLabels();
  updateHover();
  camera.getWorldDirection(direction);
  const angle = Math.atan2(direction.x, -direction.z);
  $('compass-arrow').style.transform = `rotate(${angle}rad)`;
  if (routeProjection && state.mode === 'race') {
    const [x, y] = routeProjection(camera.position);
    $('route-camera').setAttribute('cx', x);
    $('route-camera').setAttribute('cy', y);
    $('route-camera').style.display = x >= 4 && x <= 166 && y >= 4 && y <= 166 ? '' : 'none';
  }
  // Older drivers can use a tighter near plane to keep centimetre-separated surfaces stable.
  if (!renderer.capabilities.reversedDepthBuffer) {
    const near = state.view === 'street' ? 0.2 : THREE.MathUtils.clamp(camera.position.distanceTo(controls.target) / 35, 0.2, 50);
    if (Math.abs(near - camera.near) > 0.02) { camera.near = near; camera.updateProjectionMatrix(); }
  }
  scene.fog.near = Math.max(2000, camera.position.distanceTo(controls.target) * 1.05);
  scene.fog.far = scene.fog.near + 3200;
  updateLocalShadows();
  if (touring) updateTour();
  // Reduced-motion mode keeps the complete scene but freezes ambient movement
  // while idle. In particular, do not queue repeated multi-million-face water
  // reflection passes while the browser is trying to process a UI interaction.
  const cameraChanged = !camera.position.equals(renderedPosition) || !camera.quaternion.equals(renderedRotation);
  if (prefersReducedMotion && !renderDirty && !cameraChanged && !renderer.shadowMap.needsUpdate) return;
  for (const surface of waterSurfaces) surface.material.uniforms.time.value = performance.now() * .000045;
  renderer.render(scene, camera);
  renderedPosition.copy(camera.position); renderedRotation.copy(camera.quaternion);
  renderDirty = false;
}

function setLighting(value) {
  if (!['daylight','overcast'].includes(value)) return;
  state.lighting=value;
  const soft=value==='overcast';
  scene.environment=(soft?softEnvironment:daylightEnvironment)?.texture || scene.environment;
  scene.background=(soft?softSky:daylightSky) || scene.background;
  scene.environmentIntensity=soft?.85:.65;
  scene.backgroundIntensity=soft?.80:.65;
  sun.intensity=soft?.12:2.5;
  hemisphere.intensity=soft?.35:.22;
  renderer.toneMappingExposure=soft?1.10:1.03;
  $('lighting-preset').value=value;
  renderer.shadowMap.needsUpdate=true; renderDirty=true;
}

async function loadEnvironment() {
  try {
    const hdr = await new HDRLoader().loadAsync('../assets/cc0/daylight_puresky_4k.hdr');
    hdr.mapping=THREE.EquirectangularReflectionMapping;
    const pmrem = new THREE.PMREMGenerator(renderer);
    daylightEnvironment = pmrem.fromEquirectangular(hdr);
    // Match the shadow light to the panorama's brightest upper-sky direction.
    const {data,width,height}=hdr.image;
    const get=v=>data instanceof Uint16Array?THREE.DataUtils.fromHalfFloat(v):v;
    let peak=-1,peakPixel=0;
    const softData=data.slice();
    for(let i=0;i<width*height;i++) {
      const r=get(data[i*4]),g=get(data[i*4+1]),b=get(data[i*4+2]);
      const l=.2126*r+.7152*g+.0722*b;
      if(i<width*height/2&&l>peak){peak=l;peakPixel=i;}
      for(let c=0;c<3;c++){
        const v=Math.min(3,get(data[i*4+c]));
        softData[i*4+c]=data instanceof Uint16Array?THREE.DataUtils.toHalfFloat(v):v;
      }
    }
    const u=(peakPixel%width+.5)/width, v=1-(Math.floor(peakPixel/width)+.5)/height;
    const theta=(u-.5)*2*Math.PI,phi=(v-.5)*Math.PI;
    sunOffset.set(Math.cos(phi)*Math.cos(theta),Math.sin(phi),Math.cos(phi)*Math.sin(theta)).multiplyScalar(1200);
    sun.position.copy(sunOffset);
    const soft=hdr.clone();soft.image={...hdr.image,data:softData};soft.needsUpdate=true;
    softEnvironment=pmrem.fromEquirectangular(soft);daylightSky=hdr;softSky=soft;
    scene.background=hdr;scene.backgroundBlurriness=.025;
    setLighting(state.lighting);
    pmrem.dispose();
  } catch (error) { console.warn('Environment map unavailable:', error.message); }
}

async function createReflectiveWater() {
  const source = layers.water.filter(o => o.isMesh);
  if (!source.length) return;
  const groups = new Map();
  for (const object of source) {
    const g = object.geometry.clone().applyMatrix4(object.matrixWorld);
    const level = Math.round(g.attributes.position.getY(0) * 1000) / 1000;
    // Each hydraulic level gets its own exact reflection plane.
    g.translate(0, -level, 0); g.rotateX(Math.PI / 2);
    if (!groups.has(level)) groups.set(level, []);
    groups.get(level).push(g);
  }
  const normal = await new THREE.TextureLoader().loadAsync('../model/textures/pbr/water_normal.png');
  normal.wrapS = normal.wrapT = THREE.RepeatWrapping;
  waterSurfaces = [];
  for (const [level, geometries] of groups) {
    const surface = new Water(mergeGeometries(geometries), { textureWidth: 1024, textureHeight: 1024,
      waterNormals: normal, sunDirection: sun.position.clone().normalize(),
      sunColor: '#fff6e7', waterColor: level === -.1 ? '#17241d' : '#243f32', distortionScale: level === -.1 ? .025 : .10, fog: true, alpha: 1 });
    surface.name = 'WATER_reflective_level_' + level;
    surface.rotation.x = -Math.PI / 2; surface.position.y = level;
    surface.material.uniforms.size.value = level === -.1 ? 12 : 8;
    surface.receiveShadow = true;
    for (const g of geometries) g.dispose();
    waterSurfaces.push(surface); scene.add(surface);
  }
  for (const surface of waterSurfaces) {
    const reflect = surface.onBeforeRender;
    surface.onBeforeRender = function (...args) {
      // Prevent nested reflection renders between different water levels.
      const others = waterSurfaces.filter(w => w !== surface);
      const visibility = others.map(w => w.visible);
      others.forEach(w => { w.visible = false; });
      try { reflect.apply(this, args); }
      finally { others.forEach((w, i) => { w.visible = visibility[i]; }); }
    };
  }
  waterSurface = waterSurfaces.find(w => w.position.y === -3.2) || waterSurfaces[0];
  for (const o of source) { o.removeFromParent(); const i = allMeshes.indexOf(o); if (i >= 0) allMeshes.splice(i, 1); }
  layers.water.length = 0; layers.water.push(...waterSurfaces); allMeshes.push(...waterSurfaces);
}

function updateLocalShadows() {
  if (!sun || !state.ready) return;
  const anchor = state.view === 'street' ? camera.position : controls.target;
  if (anchor.distanceTo(lastShadowCenter) < 12) return;
  lastShadowCenter.copy(anchor);
  const r = state.view === 'aerial' ? 730 : state.view === 'street' ? 145 : 300;
  sun.target.position.set(anchor.x, 0, anchor.z);
  sun.position.copy(sun.target.position).add(sunOffset);
  Object.assign(sun.shadow.camera, { left: -r, right: r, top: r, bottom: -r });
  sun.shadow.camera.updateProjectionMatrix(); renderer.shadowMap.needsUpdate = true;
}

let tourStart = 0, tourSegments = [], tourLength = 0;
async function setTour(on) {
  if (on && !routePoints.length) return;
  if (on) {
    await setMode('race');
    if (state.mode !== 'race') return;
    setView('street', true);
    tourSegments = []; tourLength = 0;
    for (let i = 0; i < routePoints.length; i++) { const len = routePoints[i].distanceTo(routePoints[(i+1)%routePoints.length]); tourSegments.push([tourLength,len]); tourLength += len; }
    tourStart = performance.now();
  }
  touring = on; controls.enabled = state.view !== 'street' && !on;
  $('route-tour').textContent = on ? '暂停沿线预览' : '沿线预览';
  $('route-tour').setAttribute('aria-pressed', String(on));
}
function routePointAt(distance) {
  distance = ((distance % tourLength) + tourLength) % tourLength;
  let i = tourSegments.findIndex(([s,l]) => s+l >= distance); if (i < 0) i = 0;
  const [start,len] = tourSegments[i];
  return routePoints[i].clone().lerp(routePoints[(i+1)%routePoints.length], (distance-start)/len);
}
function updateTour() {
  const distance = (performance.now()-tourStart)*.012;
  camera.position.copy(routePointAt(distance)); camera.position.y += 1.7;
  const target = routePointAt(distance+14); target.y += 1.65;
  camera.lookAt(target); controls.target.copy(target);
  const forward = target.clone().sub(camera.position).normalize();
  heading = Math.atan2(forward.x, -forward.z); pitch = Math.asin(forward.y);
}

async function setupContentManager() {
  try {
    const response = await fetch('../game/content-manager-links.json');
    if (!response.ok) return;
    const links = await response.json();
    if (typeof links.circuit?.select === 'string' && links.circuit.select.startsWith('acmanager://race/quick?')) {
      $('open-content-manager').href = links.circuit.select;
      $('open-content-manager').hidden = false;
    }
  } catch { /* The model viewer remains useful when the game integration package is absent. */ }
}

$('campus-mode').addEventListener('click', () => setMode('campus'));
$('race-mode').addEventListener('click', () => setMode('race'));
for (const button of document.querySelectorAll('[data-view]')) button.addEventListener('click', () => setView(button.dataset.view));
$('route-tour').addEventListener('click', () => setTour(!touring));
$('reset-camera').addEventListener('click', () => setView(state.view));
for (const key of ['buildings', 'trees', 'water', 'labels']) $('layer-' + key).addEventListener('change', (event) => { state[key] = event.target.checked; applyLayers(); });
$('reset-layers').addEventListener('click', () => { for (const key of ['buildings', 'trees', 'water', 'labels']) { state[key] = key !== 'labels'; $('layer-' + key).checked = state[key]; } applyLayers(); });
$('open-sources').addEventListener('click', () => { keys.clear(); $('sources-dialog').showModal(); });
$('close-sources').addEventListener('click', () => $('sources-dialog').close());
$('sources-dialog').addEventListener('click', (event) => { if (event.target === $('sources-dialog')) { const rect = event.target.getBoundingClientRect(); if (event.clientX < rect.left || event.clientX > rect.right || event.clientY < rect.top || event.clientY > rect.bottom) event.target.close(); } });
$('fullscreen').addEventListener('click', async () => {
  try { if (document.fullscreenElement) await document.exitFullscreen(); else await viewport.requestFullscreen(); }
  catch { $('fullscreen').title = '当前浏览器不支持全屏，可使用浏览器全屏快捷键'; }
});
document.addEventListener('fullscreenchange', () => { $('fullscreen').setAttribute('aria-label', document.fullscreenElement ? '退出全屏' : '全屏查看'); resize(); });
init();
setupContentManager();

$('lighting-preset').addEventListener('change',event=>setLighting(event.target.value));
