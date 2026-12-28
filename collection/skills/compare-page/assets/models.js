// 3D groups: one WebGL canvas over the page draws every visible view, and only after a change.
import * as THREE from "three";
import { GLTFLoader } from "../compare-page-lib/loaders/GLTFLoader.js";

const canvas = document.createElement("canvas");
canvas.id = "gl";
document.body.prepend(canvas);
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.setScissorTest(true);
const camera = new THREE.PerspectiveCamera(20, 1, 0.01, 1000);
const TAN = Math.tan(THREE.MathUtils.degToRad(10));
const groups = [], timer = new THREE.Timer();
let drawn = "";

async function loadItem(item, height) {
  const gltf = await new GLTFLoader().loadAsync(item.file), root = new THREE.Group(), meshes = [];
  root.add(gltf.scene);
  let box = new THREE.Box3().setFromObject(root, true);
  if (height) root.scale.setScalar(height / (box.max.y - box.min.y));
  root.updateMatrixWorld(true);
  box = new THREE.Box3().setFromObject(root, true);
  const centre = box.getCenter(new THREE.Vector3());
  root.position.set(-centre.x, -box.min.y, -centre.z); // on the ground, in the middle
  gltf.scene.traverse((o) => { if (o.isMesh) meshes.push(o); });
  const looks = meshes.map((mesh) => {
    const own = mesh.material, wrap = (make) => (Array.isArray(own) ? own.map(make) : make(own));
    return {
      own, flat: wrap((m) => { const c = m.clone(); c.flatShading = true; return c; }),
      plain: new THREE.MeshStandardMaterial({ color: 0xb9b5ab, roughness: 0.9 }),
      plainFlat: new THREE.MeshStandardMaterial({ color: 0xb9b5ab, roughness: 0.9, flatShading: true }),
      wire: new THREE.MeshBasicMaterial({ color: 0x101214, wireframe: true }),
    };
  });
  const scene = new THREE.Scene(), sun = new THREE.DirectionalLight(0xfff0d8, 2.3);
  scene.background = new THREE.Color(0x8f9296);
  scene.add(root, sun, new THREE.HemisphereLight(0xdfe8f2, 0x8a8478, 1.7));
  let mixer = null;
  if (gltf.animations.length) { mixer = new THREE.AnimationMixer(gltf.scene); mixer.clipAction(gltf.animations[0]).play(); }
  return { scene, sun, meshes, looks, mixer, size: box.getSize(new THREE.Vector3()) };
}

function draw(group, item, r, left, right) {
  const { cam, reach } = group, az = THREE.MathUtils.degToRad(cam.az), el = THREE.MathUtils.degToRad(cam.el);
  const aspect = r.width / r.height, H = innerHeight;
  const distance = Math.max(reach.y, reach.x / aspect) / 2 / TAN + reach.x / 2;
  const dir = new THREE.Vector3(Math.sin(az) * Math.cos(el), Math.sin(el), Math.cos(az) * Math.cos(el));
  camera.zoom = cam.zoom; // a narrower lens, so the camera never enters a long model
  camera.aspect = aspect;
  camera.near = distance / 100;
  camera.far = distance * 10 + reach.x * 4;
  camera.position.copy(dir).multiplyScalar(distance).add(new THREE.Vector3(0, cam.y * group.height, 0));
  camera.lookAt(0, cam.y * group.height, 0);
  camera.updateProjectionMatrix();
  item.sun.position.set(Math.sin(az - 0.7), 1.2, Math.cos(az - 0.7)); // the light follows the camera, so every side is readable
  const wire = group.flags.wire;
  item.meshes.forEach((mesh, i) => {
    const look = item.looks[i], { flat, plain } = group.flags;
    mesh.material = plain ? (flat ? look.plainFlat : look.plain) : flat ? look.flat : look.own;
  });
  renderer.setViewport(r.left, H - r.bottom, r.width, r.height);
  renderer.setScissor(left, H - r.bottom, right - left, r.height);
  renderer.render(item.scene, camera);
  if (!wire) return;
  item.meshes.forEach((mesh, i) => { mesh.material = item.looks[i].wire; });
  const background = item.scene.background;
  item.scene.background = null;
  renderer.autoClear = false;
  renderer.render(item.scene, camera);
  renderer.autoClear = true;
  item.scene.background = background;
}

function frame() {
  requestAnimationFrame(frame);
  const w = document.documentElement.clientWidth, h = innerHeight, delta = timer.update().getDelta();
  let moving = false;
  for (const g of groups) {
    if (g.flags.spin) g.cam.az += delta * 30;
    for (const item of g.items) if (item.mixer) { item.mixer.update(delta); moving = true; }
  }
  const state = JSON.stringify([w, h, scrollX, scrollY, document.body.scrollHeight, groups.map((g) => [g.cam, g.flags, g.slider])]);
  if (state === drawn && !moving) return;
  drawn = state;
  if (canvas.clientWidth !== w || canvas.clientHeight !== h) renderer.setSize(w, h);
  canvas.style.transform = `translate(${scrollX}px, ${scrollY}px)`;
  renderer.setScissor(0, 0, w, h);
  renderer.setClearColor(0, 0);
  renderer.clear();
  for (const g of groups) {
    for (const { node, item } of g.views) {
      const r = node.getBoundingClientRect();
      if (r.bottom < 0 || r.top > h || !r.width) continue;
      if (item) { draw(g, item, r, r.left, r.right); continue; }
      const { split, pair } = g.slider, x = r.left + r.width * split;
      if (split > 0) draw(g, g.items[pair[0]], r, r.left, x);
      if (split < 1) draw(g, g.items[pair[1]], r, x, r.right);
    }
  }
}

function orbit(node, cam) {
  let last = null;
  node.addEventListener("pointerdown", (e) => { last = [e.clientX, e.clientY]; node.setPointerCapture(e.pointerId); });
  node.addEventListener("pointermove", (e) => {
    if (!last) return;
    cam.az -= (e.clientX - last[0]) * 0.5;
    cam.el = Math.max(-85, Math.min(89, cam.el + (e.clientY - last[1]) * 0.4));
    last = [e.clientX, e.clientY];
  });
  for (const name of ["pointerup", "pointercancel"]) node.addEventListener(name, () => { last = null; });
}

export async function modelGroup(group, t, section, { el, cardGrid, makeSlider }) {
  const items = await Promise.all(group.items.map((item) => loadItem(item, group.height)));
  const height = Math.max(...items.map((i) => i.size.y)), width = Math.max(...items.map((i) => Math.hypot(i.size.x, i.size.z)));
  const start = { az: 35, el: 14, zoom: 1, y: 0.5 };
  const live = { items, height, reach: { x: width * 1.05, y: height * 1.15 + width * 0.12 }, cam: { ...start }, flags: { wire: false, plain: false, flat: false, spin: false }, slider: null, views: [] };
  const bar = el("div", { className: "bar" });
  const views = { [t.front]: { az: 0, el: 3 }, [t.side]: { az: 90, el: 3 }, [t.back]: { az: 180, el: 3 }, [t.top]: { az: 0, el: 89 }, ...group.views, [t.reset]: {} };
  for (const [name, view] of Object.entries(views)) bar.append(el("button", { textContent: name, onclick: () => Object.assign(live.cam, start, view) }));
  for (const [sign, label, factor] of [["+", t.closer, 1.25], ["−", t.farther, 0.8]]) {
    const button = el("button", { textContent: sign, onclick: () => { live.cam.zoom = Math.max(0.3, Math.min(20, live.cam.zoom * factor)); } });
    button.setAttribute("aria-label", label);
    bar.append(button);
  }
  for (const flag of Object.keys(live.flags)) {
    const button = el("button", { textContent: t[flag] });
    button.setAttribute("aria-pressed", false);
    button.onclick = () => { live.flags[flag] = !live.flags[flag]; button.setAttribute("aria-pressed", live.flags[flag]); };
    bar.append(button);
  }
  section.append(el("p", { className: "dim", textContent: t.turn }), bar);
  if (group.modes.includes("cards")) {
    const grid = cardGrid(group, null, "230px");
    grid.querySelectorAll(".view").forEach((node, i) => { live.views.push({ node, item: items[i] }); orbit(node, live.cam); });
    section.append(grid);
  }
  if (group.modes.includes("slider")) {
    const box = el("div", { className: "slider model" });
    const slider = makeSlider(group, t, box, (state) => { live.slider = state; });
    slider.update();
    live.views.push({ node: box, item: null });
    orbit(box, live.cam);
    section.append(slider.bar, box);
  }
  groups.push(live);
  if (groups.length === 1) frame();
}
