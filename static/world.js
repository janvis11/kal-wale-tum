// A miniature under glass: the room you are in, the cave you are called from, and its double below.
// Reads `screen`, `thinking`, `recorder` and `player` from the page.
import * as THREE from "https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js";

const canvas = document.getElementById("scene");
const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 1.75));
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.55;

const scene = new THREE.Scene();
scene.background = new THREE.Color("#04070a");
scene.fog = new THREE.Fog("#04070a", 24, 46);
const camera = new THREE.PerspectiveCamera(28, 1, 0.1, 100);

const mat = (color, extra = {}) => new THREE.MeshStandardMaterial({ color, roughness: 0.85, flatShading: true, ...extra });
const glowing = (color, strength = 2) => mat(color, { emissive: color, emissiveIntensity: strength });
function mesh(geometry, material, x = 0, y = 0, z = 0, parent = world) {
  const m = new THREE.Mesh(geometry, material);
  m.position.set(x, y, z);
  m.castShadow = m.receiveShadow = true;
  parent.add(m);
  return m;
}
const box = (w, h, d, material, x, y, z, parent) => mesh(new THREE.BoxGeometry(w, h, d), material, x, y, z, parent);
const cyl = (top, bottom, h, material, x, y, z, parent, sides = 16) =>
  mesh(new THREE.CylinderGeometry(top, bottom, h, sides), material, x, y, z, parent);
const ball = (r, material, x, y, z, parent, detail = 1) => mesh(new THREE.IcosahedronGeometry(r, detail), material, x, y, z, parent);

const world = new THREE.Group();
scene.add(world);
let seed = 11;
const rand = () => (seed = (seed * 16807) % 2147483647) / 2147483647;

/* ---------- the wooden base and the ground ---------- */
cyl(4.9, 5.1, 0.55, mat("#3a2618", { roughness: 0.45 }), 0, 0.27, 0, world, 72);
cyl(5.02, 5.02, 0.06, mat("#8a6a3c", { metalness: 0.6, roughness: 0.35 }), 0, 0.5, 0, world, 72);
cyl(4.6, 4.7, 0.3, mat("#1c2a24"), 0, 0.68, 0, world, 40);
const G = 0.83; // ground height
for (let i = 0; i < 140; i++) {
  const a = rand() * Math.PI * 2, r = Math.sqrt(rand()) * 4.4;
  ball(0.03 + rand() * 0.07, mat(rand() < 0.5 ? "#2c3f33" : "#3a3a34"), Math.cos(a) * r, G, Math.sin(a) * r, world, 0);
}

/* ---------- pine forest ---------- */
function pine(x, z, s) {
  cyl(0.05 * s, 0.08 * s, 0.4 * s, mat("#3b2a1e"), x, G + 0.2 * s, z, world, 6);
  ["#14332e", "#18403a", "#1d4b43", "#235750"].forEach((c, i) =>
    mesh(new THREE.ConeGeometry((0.44 - i * 0.085) * s, 0.55 * s, 9), mat(c), x, G + (0.55 + i * 0.3) * s, z));
}
[[-3.9, -0.6, 1.5], [-3.3, -2.1, 1.9], [-2.2, -3.3, 1.6], [-0.9, -3.9, 2.1], [0.5, -3.7, 1.4], [3.9, -1.2, 1.3],
 [-4.1, 1.0, 1.0], [-2.6, -1.8, 1.1], [-1.4, -2.7, 1.2], [4.0, 0.4, 0.9], [1.3, -4.2, 1.1], [-3.0, -0.4, 0.8],
 [3.5, 2.2, 0.7], [-3.6, 2.3, 0.75]].forEach(([x, z, s]) => pine(x, z, s));

/* ---------- the cave: where the call comes from ---------- */
const cave = new THREE.Group();
cave.position.set(2.25, G, -1.7);
cave.rotation.y = -0.45;
world.add(cave);
for (let i = 0; i < 34; i++) {
  const a = Math.PI * (i % 17) / 16, back = i < 17 ? 0 : -0.55;
  const rock = ball(0.3 + rand() * 0.24, mat(rand() < 0.5 ? "#343b3d" : "#282f32"),
    Math.cos(a) * (1.15 + rand() * 0.2), Math.sin(a) * (1.35 + rand() * 0.2), back + rand() * 0.2, cave, 0);
  rock.rotation.set(rand() * 3, rand() * 3, rand() * 3);
}
mesh(new THREE.CircleGeometry(1.1, 32, 0, Math.PI), new THREE.MeshBasicMaterial({ color: "#050302" }), 0, 0, -0.6, cave);
const portalRings = [0.92, 0.72, 0.52, 0.32].map((r, i) =>
  mesh(new THREE.TorusGeometry(r, 0.018, 8, 48), glowing("#e3a857", 0.6), 0, 0.62, -0.5 + i * 0.03, cave));
const caveLight = new THREE.PointLight("#e3a857", 2, 7, 2);
caveLight.position.set(0, 0.8, 0.2);
cave.add(caveLight);

/* ---------- little people ---------- */
function person(coat, parent) {
  const g = new THREE.Group();
  parent.add(g);
  [-0.09, 0.09].forEach(x => cyl(0.06, 0.06, 0.36, mat("#20252c"), x, 0.18, 0, g, 8));
  cyl(0.14, 0.24, 0.5, mat(coat), 0, 0.6, 0, g, 10);
  const arms = [-0.21, 0.21].map(x => {
    const arm = cyl(0.045, 0.045, 0.4, mat(coat), x, 0.62, 0.04, g, 8);
    arm.rotation.z = x < 0 ? -0.25 : 0.25;
    return arm;
  });
  const head = ball(0.17, mat("#c4895f"), 0, 1.02, 0, g, 2);
  ball(0.19, mat("#1e1420"), 0, 1.08, -0.04, g, 2);
  box(0.3, 0.34, 0.1, mat("#1e1420"), 0, 0.96, -0.15, g);
  [-0.06, 0.06].forEach(x => ball(0.022, mat("#0b0b0e"), x, 1.03, 0.16, g, 1));
  return { g, arms, head };
}

/* ---------- your room, cut open ---------- */
const room = new THREE.Group();
room.position.set(-1.1, G, 0.9);
room.rotation.y = 0.5;
world.add(room);
box(3.1, 0.1, 2.5, mat("#5a3d29"), 0, 0.05, 0, room);
for (let x = -1.4; x < 1.5; x += 0.3) box(0.02, 0.012, 2.5, mat("#3c281a"), x, 0.106, 0, room);
box(3.1, 1.9, 0.1, mat("#31464a"), 0, 1.0, -1.25, room);
box(0.1, 1.9, 2.5, mat("#283b3f"), -1.55, 1.0, 0, room);
box(0.06, 0.8, 0.9, glowing("#7fb4c4", 0.35), -1.49, 1.25, -0.2, room);       // window
box(0.08, 0.8, 0.04, mat("#1b2628"), -1.47, 1.25, -0.2, room);
box(0.08, 0.04, 0.9, mat("#1b2628"), -1.47, 1.25, -0.2, room);
// wall of photographs tied with red string
const photos = [[-0.8, 1.5], [-0.25, 1.15], [0.3, 1.55], [0.85, 1.2]];
photos.forEach(([x, y]) => { box(0.3, 0.34, 0.03, mat("#d8cfb6"), x, y, -1.18, room); box(0.22, 0.2, 0.01, mat("#3d463f"), x, y + 0.03, -1.155, room); });
for (let i = 0; i < photos.length - 1; i++) {
  const from = new THREE.Vector3(photos[i][0], photos[i][1] + 0.15, -1.14), to = new THREE.Vector3(photos[i + 1][0], photos[i + 1][1] + 0.15, -1.14);
  mesh(new THREE.TubeGeometry(new THREE.LineCurve3(from, to), 1, 0.009, 4), glowing("#b83a30", 0.7), 0, 0, 0, room);
}
// desk, chair, laptop, chai, phone, lamp
box(1.5, 0.08, 0.7, mat("#7a5336"), 0.15, 0.72, 0.35, room);
[[-0.55, 0.06], [0.85, 0.06], [-0.55, 0.64], [0.85, 0.64]].forEach(([x, z]) => box(0.07, 0.62, 0.07, mat("#4a3222"), x, 0.41, z, room));
box(0.46, 0.06, 0.42, mat("#2b3036"), 0.05, 0.45, -0.28, room);
box(0.46, 0.55, 0.06, mat("#2b3036"), 0.05, 0.74, -0.49, room);
const me = person("#3f6b57", room);
me.g.position.set(0.05, 0.12, -0.18);
box(0.42, 0.025, 0.28, mat("#15181c"), 0.05, 0.775, 0.28, room);
const lid = box(0.42, 0.27, 0.02, mat("#15181c"), 0.05, 0.91, 0.43, room);
lid.rotation.x = 0.2;
const screenGlow = box(0.36, 0.2, 0.005, glowing("#6f9fc0", 0.7), 0.05, 0.91, 0.418, room);
screenGlow.rotation.x = 0.2;
cyl(0.055, 0.045, 0.11, mat("#d9d2c0"), 0.62, 0.81, 0.22, room);
const phone = new THREE.Group();
phone.position.set(-0.4, 0.78, 0.4);
room.add(phone);
box(0.24, 0.07, 0.18, mat("#8e2f28"), 0, 0, 0, phone);                            // an old telephone
const handset = box(0.3, 0.05, 0.07, mat("#6d211c"), 0, 0.09, 0, phone);
[-0.12, 0.12].forEach(x => box(0.07, 0.07, 0.08, mat("#6d211c"), x, 0.07, 0, phone));
cyl(0.02, 0.02, 0.4, mat("#b08a4a", { metalness: 0.7 }), 0.75, 0.96, 0.55, room);
mesh(new THREE.ConeGeometry(0.17, 0.2, 14, 1, true), mat("#c9963f", { side: THREE.DoubleSide, emissive: "#7a5418" }), 0.72, 1.2, 0.5, room);
const lamp = new THREE.PointLight("#ffc273", 5, 5, 2);
lamp.position.set(0.66, 1.1, 0.42);
lamp.castShadow = true;
room.add(lamp);

/* ---------- the clock tower, running backwards ---------- */
box(0.6, 2.3, 0.6, mat("#4a3b33"), 3.0, G + 1.15, 1.2);
mesh(new THREE.ConeGeometry(0.55, 0.6, 4), mat("#262f33"), 3.0, G + 2.6, 1.2).rotation.y = Math.PI / 4;
const face = cyl(0.25, 0.25, 0.04, glowing("#e9dfc2", 0.45), 3.0, G + 1.9, 1.52);
face.rotation.x = Math.PI / 2;
const hands = [[0.2, 0.025], [0.14, 0.035]].map(([length, width]) => {
  const pivot = new THREE.Group();
  pivot.position.set(3.0, G + 1.9, 1.555);
  world.add(pivot);
  box(width, length, 0.01, mat("#14100c"), 0, length / 2, 0, pivot);
  return pivot;
});

/* ---------- future you steps out of the cave ---------- */
const future = person("#8a6b3a", world);
future.g.visible = false;
box(0.1, 0.18, 0.04, glowing("#e3a857", 1.5), 0.27, 0.55, 0.14, future.g);

/* ---------- timer: a ring of fire around the base ---------- */
const beads = Array.from({ length: 60 }, (_, i) => {
  const a = i / 60 * Math.PI * 2 - Math.PI / 2;
  return ball(0.06, glowing("#e3a857", 2.5), Math.cos(a) * 4.78, 0.62, Math.sin(a) * 4.78, world, 0);
});

/* ---------- the double below, seen in black water ---------- */
const twin = world.clone(true);
twin.traverse(o => { if (o.isLight) o.intensity = 0; if (o.isMesh) o.castShadow = false; });
const LIFT = 1.1;
world.position.y = LIFT;
twin.scale.y = -1;
twin.position.y = LIFT + 0.83 - 0.02;
// no wooden base on the double: the forest and room hang straight down from the real one
const BASE_PARTS = 3;
twin.children.slice(0, BASE_PARTS).forEach(part => { part.visible = false; });
scene.add(twin);
const water = new THREE.Mesh(new THREE.CircleGeometry(30, 64),
  new THREE.MeshBasicMaterial({ color: "#05090c", transparent: true, opacity: 0.35, depthWrite: false }));
water.rotation.x = -Math.PI / 2;
water.position.y = -3.6;
scene.add(water);

/* ---------- glass dome, rain and lights ---------- */
const dome = new THREE.Mesh(new THREE.SphereGeometry(4.95, 48, 24, 0, Math.PI * 2, 0, Math.PI / 2),
  new THREE.MeshPhysicalMaterial({ color: "#bfe3e0", transparent: true, opacity: 0.055, roughness: 0.05, metalness: 0, clearcoat: 1, depthWrite: false }));
dome.position.y = LIFT + 0.5;
scene.add(dome);
const drops = new Float32Array(500 * 6);
for (let i = 0; i < 500; i++) {
  const x = (rand() - 0.5) * 22, y = rand() * 10, z = (rand() - 0.5) * 18;
  drops.set([x, y, z, x - 0.02, y + 0.22, z], i * 6);
}
const rainGeometry = new THREE.BufferGeometry();
rainGeometry.setAttribute("position", new THREE.BufferAttribute(drops, 3));
scene.add(new THREE.LineSegments(rainGeometry, new THREE.LineBasicMaterial({ color: "#8fb3c0", transparent: true, opacity: 0.16 })));

scene.add(new THREE.HemisphereLight("#7fa8b8", "#1a140e", 1.3));
const under = new THREE.DirectionalLight("#5fa6a8", 1.6);
under.position.set(3, -8, 6);
scene.add(under);
const moon = new THREE.DirectionalLight("#a9cfe0", 2.4);
moon.position.set(-6, 9, 4);
moon.castShadow = true;
moon.shadow.mapSize.set(2048, 2048);
Object.assign(moon.shadow.camera, { left: -7, right: 7, top: 7, bottom: -7 });
scene.add(moon);

/* ---------- keep the miniature in the free space beside the panel ---------- */
function resize() {
  renderer.setSize(innerWidth, innerHeight, false);
  camera.aspect = innerWidth / innerHeight;
}
addEventListener("resize", resize);
resize();

let presence = 0, before = 0;
renderer.setAnimationLoop(t => {
  const s = still ? 0 : t / 1000;
  const ringing = screen === "ring", calling = screen === "call", timer = screen === "timer";
  const speaking = !player.paused && !player.ended;

  const stage = document.getElementById("stage").getBoundingClientRect();
  camera.setViewOffset(innerWidth, innerHeight,
    innerWidth / 2 - (stage.left + stage.width / 2), innerHeight / 2 - (stage.top + stage.height * 0.6), innerWidth, innerHeight);
  const fit = Math.min(stage.width / innerHeight, stage.height / innerHeight * 1.1);
  const distance = Math.min(40, 24 / Math.max(0.35, fit));
  const orbit = Math.sin(s * 0.12) * 0.32;
  camera.position.set(Math.sin(orbit) * distance, distance * 0.24, Math.cos(orbit) * distance);
  camera.lookAt(0, 0.35, 0);
  scene.fog.near = distance + 3;
  scene.fog.far = distance + 24;

  presence += (((ringing || calling) ? 1 : 0) - presence) * Math.min(1, (t - before) / 500);
  before = t;
  future.g.visible = presence > 0.02;
  // walks from the cave mouth towards your desk
  future.g.position.set(2.0 - presence * 1.0, G, -1.3 + presence * 1.7);
  future.g.rotation.y = -0.9;
  future.g.scale.setScalar(Math.max(0.01, presence) * 1.05);
  future.head.position.y = 1.02 + (speaking ? Math.abs(Math.sin(s * 11)) * 0.04 : 0);
  future.arms[1].rotation.x = speaking ? -0.5 - Math.sin(s * 5) * 0.3 : 0;

  caveLight.intensity = 1.5 + presence * 9 + (speaking ? Math.abs(Math.sin(s * 13)) * 4 : 0);
  portalRings.forEach((ring, i) => {
    ring.material.emissiveIntensity = 0.25 + presence * (1.4 + Math.sin(s * 5 - i) * 1.2);
    ring.scale.setScalar(1 + (ringing ? Math.sin(s * 9 - i) * 0.06 : 0));
  });
  phone.rotation.z = ringing ? Math.sin(s * 45) * 0.16 : 0;
  handset.position.y = calling ? 0.2 : 0.09;
  me.head.rotation.x = recorder ? Math.sin(s * 6) * 0.06 : 0;
  me.arms.forEach((arm, i) => { arm.rotation.x = timer ? -1.1 + Math.sin(s * 14 + i * 3) * 0.12 : 0; });
  screenGlow.material.emissiveIntensity = timer ? 1.8 : 0.6;
  lamp.intensity = still ? 5 : 5 + Math.sin(s * 23) * Math.sin(s * 7) * 0.8;

  const back = -s * (ringing || thinking ? 6 : 0.6);
  hands[0].rotation.z = -back;
  hands[1].rotation.z = -back / 12;

  let done = 0;
  if (timer) {
    const [m, sec] = document.getElementById("clock").textContent.split(":").map(Number);
    done = Math.round((1 - (m * 60 + sec) / 600) * 60);
  }
  beads.forEach((bead, i) => { bead.visible = timer && i <= done; });

  if (!still) {
    for (let i = 0; i < 500; i++) {
      const at = i * 6;
      drops[at + 1] -= 0.11; drops[at + 4] -= 0.11;
      if (drops[at + 1] < 0) { drops[at + 1] += 10; drops[at + 4] += 10; }
    }
    rainGeometry.attributes.position.needsUpdate = true;
  }
  // the twin copies the moving parts
  twin.children.forEach((copy, i) => { const source = world.children[i]; copy.position.copy(source.position); copy.rotation.copy(source.rotation); copy.scale.copy(source.scale); copy.visible = i >= BASE_PARTS && source.visible; });
  renderer.render(scene, camera);
});
