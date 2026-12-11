// The README's moving picture: the Ringmast4r top hat stands in the middle of a card file that turns around it.
// Sixteen index cards ride on two brass rails, white and black by turns. For the README and the agency list each one names a
// service that is in spy-vs-spy.md; for the cultural centres list (?set=culture) each names a network that is in cultural-centers.md. The hat is the one from the Ringmast4r profile page (same proportions, measured from the brand photo).
//
// Everything repeats after exactly one loop, so the last frame meets the first: the hat turns once one way, and the card file
// makes half a turn the other way. The sixteen cards are eight cards twice, so half a turn puts every card where its twin was.
//
// The canvas is TRANSPARENT; render_hero.py adds the black and white ground, the two spies, the reflection, the glow and the type.
// window.renderFrame(phase, layer): 'solid' = hat, card file and turntable; 'mirror' = the same, upside down under the floor;
// 'fx' = the rings that spread on the floor (hidden where something solid is in front of them).

import * as THREE from 'three';

const q = new URLSearchParams(location.search);
const W = +(q.get('w') || 1200), H = +(q.get('h') || 630);
const TAU = Math.PI * 2, ACCENT = 0x85791F;
const FLOOR = -1.22;
const canvas = document.getElementById('hero');
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);

const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, preserveDrawingBuffer: true, premultipliedAlpha: false });
renderer.setPixelRatio(1);
renderer.setSize(W, H, false);
renderer.setClearColor(0x000000, 0);
renderer.autoClear = false;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.12;
renderer.outputColorSpace = THREE.SRGBColorSpace;

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(24, W / H, 0.1, 100);
camera.position.set(0, 2.0, 11.6);
camera.lookAt(0, -0.84, 0);
camera.updateMatrixWorld();
const world = new THREE.Group(); scene.add(world);            // everything solid; mirrored for the reflection

// ---------- light: a room that is dark on the left and white on the right, as the picture behind it is ----------
function stageEnv() {
  const env = new THREE.Scene();
  env.add(new THREE.Mesh(new THREE.SphereGeometry(20, 32, 16),
    new THREE.MeshBasicMaterial({ color: new THREE.Color(0.014, 0.014, 0.015), side: THREE.BackSide })));
  const card = (w, h, x, y, z, rgb, k) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h),
      new THREE.MeshBasicMaterial({ color: new THREE.Color(...rgb).multiplyScalar(k), side: THREE.DoubleSide }));
    m.position.set(x, y, z); m.lookAt(0, 0, 0); env.add(m);
  };
  card(7, 7, 0, 11, 1, [1, 0.97, 0.92], 3.2);            // the lamp above
  card(9, 2.2, 0, 3.2, 12, [1, 0.96, 0.90], 1.8);        // a soft light from where we stand
  card(10, 12, 10, 2, 1, [1, 0.99, 0.96], 1.7);          // the white wall on the right
  card(1.4, 12, -9, 1, -2, [1, 0.97, 0.94], 3.0);        // a thin light from behind on the left, so the black hat has an edge on black
  card(1.2, 10, -8, 1, 5, [1, 0.14, 0.16], 2.6);         // a red strip, for the satin
  card(20, 6, 0, -9, 0, [0.05, 0.05, 0.05], 1);
  const pm = new THREE.PMREMGenerator(renderer);
  const tex = pm.fromScene(env, 0.02).texture;
  pm.dispose();
  return tex;
}
scene.environment = stageEnv();
const key = new THREE.SpotLight(0xfff4e4, 80, 30, 0.5, 0.6, 1.2); key.position.set(0.5, 9, 3.5); key.target.position.set(0, 0, 0);
const rimL = new THREE.DirectionalLight(0xffffff, 2.2); rimL.position.set(-5, 2.5, -4);
const rimR = new THREE.DirectionalLight(0xfff2e6, 1.0); rimR.position.set(5, 3, -4);
scene.add(key, key.target, rimL, rimR);

const M = o => new THREE.MeshPhysicalMaterial(o);
const gold = M({ color: 0xd9a64e, metalness: 1, roughness: 0.28, envMapIntensity: 1.25 });
const brass = M({ color: ACCENT, metalness: 0.55, roughness: 0.42, envMapIntensity: 1.3 });
const brassLit = M({ color: 0xb5a436, metalness: 1, roughness: 0.24, envMapIntensity: 1.5 });
function mulberry32(a) { return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }

// ---------- the hat (from the Ringmast4r profile page; crown base radius 1, brim at y = 0) ----------
const HAT_SCALE = 0.86, HAT_Y = -0.58;
const CH = 1.62, TOP = 1.245, BRIM = 1.5;
const rc = y => 1 + (TOP - 1) * Math.pow(Math.max(0, y) / CH, 1.35);
const spin = new THREE.Group(); world.add(spin);
const hat = new THREE.Group(); hat.scale.setScalar(HAT_SCALE); spin.add(hat);
const feltTop = M({ color: 0x070709, roughness: 0.85, sheen: 0.5, sheenColor: 0x24222a, sheenRoughness: 0.6, envMapIntensity: 0.6, side: THREE.DoubleSide });
const felt = M({ color: 0x0b0b0e, roughness: 0.78, sheen: 1, sheenColor: 0x4a4650, sheenRoughness: 0.45, envMapIntensity: 0.9, side: THREE.DoubleSide });
const satin = M({ color: 0xa00c14, roughness: 0.32, sheen: 0.5, sheenColor: 0xd83a3a, sheenRoughness: 0.35, clearcoat: 0.2, clearcoatRoughness: 0.3,
  anisotropy: 0.75, anisotropyRotation: Math.PI / 2, envMapIntensity: 0.75 });
const goldCord = M({ color: 0xc89a4c, metalness: 0.85, roughness: 0.45, envMapIntensity: 1.1 });
const socket = M({ color: 0x050403, roughness: 0.6 });

function crown() {
  const pts = [];
  for (let i = 0; i <= 60; i++) { const y = -0.02 + (CH - 0.05 + 0.02) * i / 60; pts.push(new THREE.Vector2(rc(y), y)); }
  const f = 0.05, cx = rc(CH) - f, cy = CH - f;
  for (let i = 1; i <= 10; i++) { const a = i / 10 * Math.PI / 2; pts.push(new THREE.Vector2(cx + f * Math.cos(a), cy + f * Math.sin(a))); }
  const lid = [new THREE.Vector2(cx, CH)];
  for (let i = 1; i <= 12; i++) { const r = cx * (1 - i / 12); lid.push(new THREE.Vector2(r, CH + 0.012 * Math.sin(i / 12 * Math.PI / 2))); }
  const g = new THREE.Group();
  g.add(new THREE.Mesh(new THREE.LatheGeometry(pts, 192), felt), new THREE.Mesh(new THREE.LatheGeometry(lid, 192), feltTop));
  return g;
}
const brimTop = r => 0.16 * Math.pow((r - 0.96) / (BRIM - 0.96), 2.6);
function brim() {
  const pts = [];
  for (let i = 0; i <= 40; i++) { const r = 0.96 + (BRIM - 0.96) * i / 40; pts.push(new THREE.Vector2(r, brimTop(r))); }
  const lip = 0.024, ly = brimTop(BRIM) - lip;
  for (let i = 1; i < 12; i++) { const a = Math.PI / 2 - i / 12 * Math.PI; pts.push(new THREE.Vector2(BRIM + lip * Math.cos(a), ly + lip * Math.sin(a))); }
  for (let i = 0; i <= 40; i++) { const r = BRIM - (BRIM - 0.96) * i / 40; pts.push(new THREE.Vector2(r, brimTop(r) - 2 * lip)); }
  pts.push(pts[0].clone());
  return new THREE.Mesh(new THREE.LatheGeometry(pts, 192), felt);
}
const PHI = 60 * Math.PI / 180;
function bandShape(y0, y1) {
  const rr = rc((y0 + y1) / 2), Sx = PHI * rr, rcorner = Math.min(0.11, (y1 - y0) / 2);
  const clip = s => {
    const e = Math.abs(s) - (Sx - rcorner);
    if (e <= 0) return [y0, y1];
    const dy = rcorner - Math.sqrt(Math.max(0, rcorner * rcorner - e * e));
    return [y0 + dy, y1 - dy];
  };
  return { rr, Sx, rcorner, clip };
}
function band(y0, y1) {
  const { rr, Sx, clip } = bandShape(y0, y1);
  const NU = 160, NV = 20, P = [], UV = [], I = [];
  for (let i = 0; i <= NU; i++) {
    const s = -Sx + 2 * Sx * i / NU, phi = s / rr;
    const [a, b] = clip(s * 0.999);
    const end = Math.min(1, (Sx - Math.abs(s)) / 0.12);
    for (let j = 0; j <= NV; j++) {
      const v = j / NV, y = a + (b - a) * v;
      const r = rc(y) + 0.008 + 0.022 * Math.sin(Math.PI * v) * Math.sqrt(end);
      P.push(r * Math.sin(phi), y, r * Math.cos(phi)); UV.push(i / NU, v);
    }
  }
  for (let i = 0; i < NU; i++) for (let j = 0; j < NV; j++) { const a = i * (NV + 1) + j, b = a + NV + 1; I.push(a, b, a + 1, b, b + 1, a + 1); }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(UV, 2));
  g.setIndex(I); g.computeVertexNormals();
  return new THREE.Mesh(g, satin);
}
function rope(y0, y1) {
  const { rr, Sx, rcorner } = bandShape(y0, y1);
  const pad = 0.02, outline = [];
  const X = Sx + pad, Y0 = y0 - pad, Y1 = y1 + pad, R = rcorner + pad;
  const seg = (ax, ay, bx, by, n) => { for (let i = 0; i < n; i++) outline.push([ax + (bx - ax) * i / n, ay + (by - ay) * i / n]); };
  const arc = (cx, cy, a0, n) => { for (let i = 0; i < n; i++) { const a = a0 + i / n * Math.PI / 2; outline.push([cx + R * Math.cos(a), cy + R * Math.sin(a)]); } };
  seg(-X + R, Y0, X - R, Y0, 300); arc(X - R, Y0 + R, -Math.PI / 2, 30);
  seg(X, Y0 + R, X, Y1 - R, 30); arc(X - R, Y1 - R, 0, 30);
  seg(X - R, Y1, -X + R, Y1, 300); arc(-X + R, Y1 - R, Math.PI / 2, 30);
  seg(-X, Y1 - R, -X, Y0 + R, 30); arc(-X + R, Y0 + R, Math.PI, 30);
  const rho = 0.013, lift = 0.02;
  const pos = outline.map(([s, y]) => { const phi = s / rr, r = rc(y) + lift; return V(r * Math.sin(phi), y, r * Math.cos(phi)); });
  const n = pos.length, group = new THREE.Group();
  let len = 0; for (let i = 0; i < n; i++) len += pos[i].distanceTo(pos[(i + 1) % n]);
  const twists = Math.round(len / 0.055);
  for (let k = 0; k < 3; k++) {
    const pts = [];
    for (let i = 0; i < n; i++) {
      const p = pos[i], t = pos[(i + 1) % n].clone().sub(pos[(i - 1 + n) % n]).normalize();
      const out = V(p.x, 0, p.z).normalize();
      const nrm = out.clone().sub(t.clone().multiplyScalar(out.dot(t))).normalize();
      const bin = V().crossVectors(t, nrm);
      const th = i / n * twists * TAU + k * TAU / 3;
      pts.push(p.clone().addScaledVector(nrm, rho * Math.cos(th)).addScaledVector(bin, rho * Math.sin(th)));
    }
    group.add(new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts, true), Math.round(n * 1.6), rho * 0.95, 6, true), gold));
  }
  return group;
}
function skull() {
  const g = new THREE.Group();
  const add = (geo, mat, x, y, z, sx = 1, sy = 1, sz = 1) => { const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); m.scale.set(sx, sy, sz); g.add(m); };
  const ball = new THREE.SphereGeometry(1, 24, 16), box = new THREE.BoxGeometry(1, 1, 1);
  add(ball, gold, 0, 0.012, 0, 0.05, 0.054, 0.028);
  add(ball, gold, -0.024, -0.012, 0.01, 0.02, 0.018, 0.018); add(ball, gold, 0.024, -0.012, 0.01, 0.02, 0.018, 0.018);
  add(box, gold, 0, -0.034, 0.006, 0.034, 0.02, 0.022);
  add(ball, socket, -0.019, 0.002, 0.024, 0.017, 0.019, 0.01); add(ball, socket, 0.019, 0.002, 0.024, 0.017, 0.019, 0.01);
  add(ball, socket, 0, -0.018, 0.026, 0.007, 0.01, 0.006);
  add(box, socket, 0, -0.033, 0.0175, 0.03, 0.0028, 0.002);
  for (let i = -2; i <= 2; i++) add(box, socket, i * 0.0066, -0.033, 0.0175, 0.0016, 0.015, 0.002);
  return g;
}
function fringe() {
  const rng = mulberry32(5), P = [], N = [], I = [];
  for (let k = 0; k < 300; k++) {
    const phi = rng() * TAU, r = 0.99 + rng() * 0.02, L = 0.2 + rng() * 0.34, dphi = (rng() - 0.5) * 0.6, pts = [];
    for (let i = 0; i <= 6; i++) {
      const t = i / 6, rr = r + L * t, ph = phi + dphi * t * t + (rng() - 0.5) * 0.03;
      pts.push(V(rr * Math.sin(ph), brimTop(Math.min(rr, BRIM)) + 0.012 + 0.03 * Math.sin(t * Math.PI) * rng() + (i === 0 ? 0.03 : 0), rr * Math.cos(ph)));
    }
    const geo = new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 16, 0.0055 + rng() * 0.003, 5, false);
    const base = P.length / 3;
    P.push(...geo.attributes.position.array); N.push(...geo.attributes.normal.array);
    for (const x of geo.index.array) I.push(base + x);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3));
  g.setIndex(I);
  return new THREE.Mesh(g, goldCord);
}
function buildHat() {
  hat.add(crown(), brim());
  for (const [y0, y1] of [[1.14, 1.4], [0.7, 0.96], [0.26, 0.52]]) {
    hat.add(band(y0, y1), rope(y0, y1));
    const { rr, Sx } = bandShape(y0, y1), ym = (y0 + y1) / 2;
    for (const side of [-1, 1]) {
      const phi = side * (Sx - 0.15) / rr, r = rc(ym) + 0.055;
      const s = skull(); s.position.set(r * Math.sin(phi), ym, r * Math.cos(phi)); s.rotation.y = phi * 0.35; s.scale.setScalar(2.0);
      hat.add(s);
    }
  }
  hat.add(fringe());
}

// ---------- the card file: eight cards, twice, on two rails around the hat ----------
// ?set=agencies: every service named here is in spy-vs-spy.md under the country on its tab.
// ?set=culture: every network named here is in cultural-centers.md; the tab is the country it comes from.
// `big` is what the card says in large type; a | starts a second line.
const SETS = {
  agencies: [
    { big: 'CIA', name: 'CENTRAL INTELLIGENCE AGENCY', country: 'UNITED STATES' },
    { big: 'FSB', name: 'FEDERAL SECURITY SERVICE', country: 'RUSSIA' },
    { big: 'MI6', name: 'SECRET INTELLIGENCE SERVICE', country: 'UNITED KINGDOM' },
    { big: 'MSS', name: 'MINISTRY OF STATE SECURITY', country: 'CHINA' },
    { big: 'MOSSAD', name: 'INSTITUTE FOR INTELLIGENCE AND SPECIAL OPERATIONS', country: 'ISRAEL' },
    { big: 'DGSE', name: 'DIRECTORATE-GENERAL FOR EXTERNAL SECURITY', country: 'FRANCE' },
    { big: 'BND', name: 'FEDERAL INTELLIGENCE SERVICE', country: 'GERMANY' },
    { big: 'ISI', name: 'INTER-SERVICES INTELLIGENCE', country: 'PAKISTAN' },
  ],
  culture: [
    { big: 'CONFUCIUS|INSTITUTE', name: 'CULTURAL CENTRES', country: 'CHINA' },
    { big: 'GOETHE|INSTITUT', name: 'CULTURAL CENTRES', country: 'GERMANY' },
    { big: 'BRITISH|COUNCIL', name: 'CULTURAL CENTRES', country: 'UNITED KINGDOM' },
    { big: 'RUSSIAN|HOUSE', name: 'ROSSOTRUDNICHESTVO', country: 'RUSSIA' },
    { big: 'ALLIANCE|FRANÇAISE', name: 'CULTURAL CENTRES', country: 'FRANCE' },
    { big: 'YUNUS EMRE|INSTITUTE', name: 'CULTURAL CENTRES', country: 'TURKEY' },
    { big: 'INSTITUTO|CERVANTES', name: 'CULTURAL CENTRES', country: 'SPAIN' },
    { big: 'JAPAN|FOUNDATION', name: 'CULTURAL CENTRES', country: 'JAPAN' },
  ],
};
const SERVICES = SETS[q.get('set') || 'agencies'];
if (!SERVICES) throw new Error('no set of cards named ' + q.get('set'));
const CARDS = 16, RING = 2.12, CW = 0.80, CARD_H = 0.56, TILT = 0.17;
const PAPER = '#f6f3ea', INK = '#0c0c0e', RED = '#d4202a';
const carousel = new THREE.Group(); world.add(carousel);
const cards = [];                                               // { front, back, n: the way the card faces, in the carousel's own space }

function cardShape(g, tabX, inset) {
  const TW = 214, TH = 58, r = 26 - inset / 2, x0 = inset, x1 = 640 - inset, y0 = TH + inset, y1 = 448 - inset;
  g.beginPath();
  g.roundRect(x0, y0, x1 - x0, y1 - y0, r);
  g.roundRect(tabX + inset, inset, TW - 2 * inset, TH + 40, 18 - inset / 2);
  g.fill();
}
function cardTexture(s, white, slot, back) {
  const c = document.createElement('canvas'); c.width = 640; c.height = 448;
  const g = c.getContext('2d');
  const paper = white ? PAPER : INK, ink = white ? INK : PAPER;
  let tabX = 26 + slot * 124;
  if (back) tabX = 640 - tabX - 214;                             // the same tab, seen from behind
  g.fillStyle = ink; cardShape(g, tabX, 0);                      // the edge of the card, drawn in the other colour
  g.fillStyle = paper; cardShape(g, tabX, 7);
  g.textAlign = 'center'; g.textBaseline = 'alphabetic'; g.fillStyle = ink;
  if (!back) {
    g.font = '500 24px "DM Mono"'; g.letterSpacing = '3px';
    g.fillText(s.country, tabX + 107 + 1.5, 44, 190);
    g.font = '500 21px "DM Mono"'; g.letterSpacing = '1px'; g.textAlign = 'left';
    g.fillText(s.name, 38, 112, 564);
    g.fillStyle = RED; g.fillRect(34, 128, 572, 6);
    g.fillStyle = ink; g.textAlign = 'center';
    const lines = s.big.split('|'), longest = Math.max(...lines.map(l => l.length));
    const size = Math.min(lines.length === 1 ? 150 : 92, Math.floor(548 / (longest * 0.64)));    // DM Mono: every letter is 0.6 of the size wide
    g.font = `500 ${size}px "DM Mono"`; g.letterSpacing = lines.length === 1 ? '4px' : '2px';
    if (lines.length === 1) g.fillText(lines[0], 322, 292, 540);
    else lines.forEach((l, k) => g.fillText(l, 321, 232 + size * 0.36 + k * size * 1.12 - size * 0.2, 548));
    g.globalAlpha = 0.28; g.fillRect(34, 334, 572, 3); g.globalAlpha = 1;
  } else {
    g.fillStyle = RED; g.fillRect(34, 128, 572, 6);
    g.fillStyle = ink; g.globalAlpha = 0.28;
    for (let y = 176; y <= 340; y += 41) g.fillRect(34, y, 572, 3);
    g.globalAlpha = 1;
  }
  g.globalCompositeOperation = 'destination-out';                // the two slots that hold a card on its rails
  for (const x of [214, 426]) { g.fillRect(x - 12, 404, 24, 44); g.beginPath(); g.arc(x, 398, 21, 0, TAU); g.fill(); }
  g.globalCompositeOperation = 'source-over';
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 16;
  return t;
}
function buildCarousel() {
  const plane = new THREE.PlaneGeometry(CW, CARD_H);
  const face = map => { const m = new THREE.MeshBasicMaterial({ map, alphaTest: 0.5, side: THREE.FrontSide }); m.toneMapped = false; return m; };
  for (let i = 0; i < CARDS; i++) {
    const s = SERVICES[i % 8], white = i % 2 === 0, slot = i % 4, a = i / CARDS * TAU;
    const g = new THREE.Group();
    g.position.set(RING * Math.sin(a), FLOOR + 0.115 + CARD_H / 2, RING * Math.cos(a));
    g.rotation.set(-TILT, a, 0, 'YXZ');                          // facing out, leaning back a little
    const front = new THREE.Mesh(plane, face(cardTexture(s, white, slot, false)));
    const back = new THREE.Mesh(plane, face(cardTexture(s, white, slot, true))); back.rotation.y = Math.PI; back.position.z = -0.003;
    g.add(front, back); carousel.add(g);
    cards.push({ front, back, n: V(Math.sin(a), 0, Math.cos(a)) });
  }
  // the two rails the cards ride on, and the posts that hold the rails
  const railY = FLOOR + 0.165;
  for (const r of [RING - 0.035, RING + 0.035]) {
    const rail = new THREE.Mesh(new THREE.TorusGeometry(r, 0.017, 14, 240), brassLit); rail.rotation.x = Math.PI / 2; rail.position.y = railY; carousel.add(rail);
  }
  const post = new THREE.CylinderGeometry(0.02, 0.026, railY - FLOOR - 0.04, 12);
  for (let i = 0; i < CARDS; i++) {
    const a = (i + 0.5) / CARDS * TAU, m = new THREE.Mesh(post, brass);
    m.position.set(RING * Math.sin(a), (railY + FLOOR + 0.04) / 2, RING * Math.cos(a)); carousel.add(m);
  }
}
// the turntable under the cards and the drum the hat stands on (they do not turn: nothing on them would show it)
function buildTable() {
  const top = HAT_Y - 0.035, f = FLOOR;
  const pts = [[0, f + 0.045], [2.56, f + 0.045], [2.60, f + 0.03], [2.60, f], [0, f]].map(([x, y]) => new THREE.Vector2(x, y));
  world.add(new THREE.Mesh(new THREE.LatheGeometry(pts, 200), brass));
  const drum = [[0, top], [1.18, top], [1.22, top - 0.03], [1.22, top - 0.09], [1.06, top - 0.13], [1.02, f + 0.22], [1.20, f + 0.10], [1.24, f + 0.045], [0, f + 0.045]]
    .map(([x, y]) => new THREE.Vector2(x, y));
  world.add(new THREE.Mesh(new THREE.LatheGeometry(drum, 200), brassLit));
  for (const r of [1.62, 2.44]) {                                // two lines cut into the turntable
    const groove = new THREE.Mesh(new THREE.TorusGeometry(r, 0.008, 8, 240), M({ color: 0x1c1a08, metalness: 1, roughness: 0.5 }));
    groove.rotation.x = Math.PI / 2; groove.position.y = f + 0.047; world.add(groove);
  }
}
const toEye = V(), turned = V(), shade = new THREE.Color();
function lightCards() {                                          // a card that is turned away is a little darker
  toEye.copy(camera.position).normalize();
  for (const c of cards) {
    turned.copy(c.n).applyQuaternion(carousel.quaternion);
    const f = turned.dot(toEye);
    c.front.material.color.copy(shade.setScalar(0.62 + 0.38 * Math.max(0, f)));
    c.back.material.color.copy(shade.setScalar(0.50 + 0.30 * Math.max(0, -f)));
  }
}

// ---------- fx: rings that spread on the floor ----------
const fx = new THREE.Group(); scene.add(fx);
const ringMat = (c, o) => { const m = new THREE.MeshBasicMaterial({ color: c, transparent: true, opacity: o, depthWrite: false, side: THREE.DoubleSide }); m.toneMapped = false; return m; };
const flat = (r0, r1, mat, y) => { const m = new THREE.Mesh(new THREE.RingGeometry(r0, r1, 200), mat); m.rotation.x = -Math.PI / 2; m.position.y = FLOOR + y; fx.add(m); return m; };
flat(2.74, 2.78, ringMat(0xb5a436, 0.9), 0.002);
const rings = [0, 1 / 3, 2 / 3].map(off => ({ m: flat(0.990, 1, ringMat(0xb5a436, 0), 0.003), off }));

function setPhase(p) {
  spin.position.set(0, HAT_Y + 0.015 * Math.sin(p * TAU * 2), 0);
  spin.rotation.set(0, TAU * p - 0.62 * Math.sin(TAU * p), 0);      // one turn, slow while face-on
  carousel.rotation.set(0, -Math.PI * p, 0);                        // half a turn the other way: every card ends where its twin began
  carousel.updateMatrixWorld(true);
  lightCards();
  for (const r of rings) { const t = (p + r.off) % 1; r.m.scale.setScalar(2.82 + t * 1.5); r.m.material.opacity = Math.pow(1 - t, 1.5) * 0.75 * Math.min(1, t * 8); }
}

const depthOnly = new THREE.MeshBasicMaterial({ colorWrite: false, side: THREE.DoubleSide });
window.renderFrame = (p, layer = 'solid') => {
  setPhase(p); renderer.clear();
  if (layer === 'fx') {
    fx.visible = false; world.visible = true; scene.overrideMaterial = depthOnly; renderer.render(scene, camera); scene.overrideMaterial = null;
    fx.visible = true; world.visible = false; renderer.render(scene, camera); world.visible = true;
  } else {
    const upside = layer === 'mirror'; fx.visible = false;
    world.scale.y = upside ? -1 : 1; world.position.y = upside ? 2 * FLOOR : 0; world.updateMatrixWorld(true);
    renderer.render(scene, camera);
    world.scale.y = 1; world.position.y = 0; world.updateMatrixWorld(true);
  }
  return canvas.toDataURL('image/png');
};
window.floorY = () => { const v = V(0, FLOOR, 0).project(camera); return (1 - v.y) / 2 * H; };
window.glInfo = () => { const gl = renderer.getContext(), e = gl.getExtension('WEBGL_debug_renderer_info'); return e ? gl.getParameter(e.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER); };

try {
  const font = new FontFace('DM Mono', 'url(vendor/fonts/DMMono-Medium.ttf)', { weight: '500' });
  await font.load(); document.fonts.add(font);
  buildHat(); buildCarousel(); buildTable(); setPhase(0);
  document.body.dataset.cards = String(cards.length);
  document.body.dataset.ready = '1';
} catch (e) { document.body.dataset.error = String(e && e.stack || e); }
