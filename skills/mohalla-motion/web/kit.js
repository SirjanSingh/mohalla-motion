/**
 * The kit: everything a cube film needs, drawn in the browser with three.js. No Blender.
 * Metres. x is right, y is up, z comes towards the camera. People are 1.6 m tall and face the camera.
 * A film is worked out from the time alone, so every frame can be drawn again and comes out the same.
 */
import * as T from "./lib.js";

export const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
/** 0 to 1 with a soft start and stop. */
export const ease = (v) => ((v = clamp(v)), v * v * (3 - 2 * v));
/** How far v is between a and b, eased. */
export const span = (v, a, b) => ease((v - a) / (b - a));
export const mix = (a, b, t) => a + (b - a) * t;
/** A colour such as "e0a526". glow: 0 is lit by the lamps, 1 shines by itself. */
export const hex = (h, glow = 0) => [parseInt(h.slice(0, 2), 16) / 255, parseInt(h.slice(2, 4), 16) / 255, parseInt(h.slice(4, 6), 16) / 255, glow];
export const shade = (h, k) => [0, 2, 4].map((i) => Math.round(clamp(parseInt(h.slice(i, i + 2), 16) * k, 0, 255)).toString(16).padStart(2, "0")).join("");
/** The same "random" numbers every time. */
export function dice(seed) {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/* ---- shapes: give a list of these to S.cubes(). Later ones go on top. ---- */
/** Middle, size, colour. The colour can be a function of (x, y, z). */
export const box = (x, y, z, w, h, d, paint) => ({ lo: [x - w / 2, y - h / 2, z - d / 2], hi: [x + w / 2, y + h / 2, z + d / 2], has: () => true, paint });
/** keep(x, y, z), measured from the middle, can cut parts away. */
export const ball = (x, y, z, rx, ry, rz, paint, keep) => ({
  lo: [x - rx, y - ry, z - rz],
  hi: [x + rx, y + ry, z + rz],
  has: (a, b, c) => ((a - x) / rx) ** 2 + ((b - y) / ry) ** 2 + ((c - z) / rz) ** 2 <= 1 && (!keep || keep(a - x, b - y, c - z)),
  paint,
});
/** A round bar from a to b, ra thick at a and rb at b. */
export function rod(a, b, ra, rb, paint) {
  const r = Math.max(ra, rb), d = b.map((v, i) => v - a[i]), l = d[0] ** 2 + d[1] ** 2 + d[2] ** 2;
  return {
    lo: a.map((v, i) => Math.min(v, b[i]) - r),
    hi: a.map((v, i) => Math.max(v, b[i]) + r),
    has: (x, y, z) => {
      const t = clamp(((x - a[0]) * d[0] + (y - a[1]) * d[1] + (z - a[2]) * d[2]) / l), q = mix(ra, rb, t);
      return (x - a[0] - d[0] * t) ** 2 + (y - a[1] - d[1] * t) ** 2 + (z - a[2] - d[2] * t) ** 2 <= q * q;
    },
    paint,
  };
}
/** A skirt or a cone standing up: from y0 to y1, r0 wide at the bottom and r1 at the top. */
export const skirt = (y0, y1, r0, r1, paint) => ({ lo: [-r0, y0, -r0], hi: [r0, y1, r0], has: (x, y, z) => Math.hypot(x, z) <= mix(r0, r1, clamp((y - y0) / (y1 - y0)) ** 0.8), paint });
/** A heart, about .75 m wide. */
export const heart = (paint) => [
  ...[-0.17, 0.17].map((x) => ball(x, 0.13, 0, 0.21, 0.2, 0.12, paint)),
  { lo: [-0.36, -0.4, -0.12], hi: [0.36, 0.12, 0.12], has: (x, y) => Math.abs(x) < (y + 0.4) * 0.72, paint },
];

/** Fills the parts with cubes, later parts on top, and keeps only the cubes that can be seen. */
function fill(parts, cell) {
  const lo = [0, 1, 2].map((i) => Math.floor(Math.min(...parts.map((p) => p.lo[i])) / cell) - 1);
  const n = [0, 1, 2].map((i) => Math.ceil(Math.max(...parts.map((p) => p.hi[i])) / cell) + 1 - lo[i]);
  const grid = new Uint16Array(n[0] * n[1] * n[2]);
  const paints = [[0, 0, 0, 0]];
  const known = new Map();
  const at = (i, j, k) => i + n[0] * (j + n[1] * k);
  for (const p of parts) {
    const a = p.lo.map((v, i) => Math.max(1, Math.round(v / cell) - lo[i]));
    // A part thinner than a cube still gets one.
    const b = p.hi.map((v, i) => Math.min(n[i] - 1, Math.max(a[i] + 1, Math.round(v / cell) - lo[i])));
    for (let k = a[2]; k < b[2]; k++)
      for (let j = a[1]; j < b[1]; j++)
        for (let i = a[0]; i < b[0]; i++) {
          const x = (i + lo[0] + 0.5) * cell;
          const y = (j + lo[1] + 0.5) * cell;
          const z = (k + lo[2] + 0.5) * cell;
          if (!p.has(x, y, z)) continue;
          const c = typeof p.paint === "function" ? p.paint(x, y, z) : p.paint;
          if (!c) continue;
          const key = c.join();
          let id = known.get(key);
          if (!id) {
            id = paints.push(c) - 1;
            known.set(key, id);
          }
          grid[at(i, j, k)] = id;
        }
  }
  const out = [];
  for (let k = 1; k < n[2] - 1; k++)
    for (let j = 1; j < n[1] - 1; j++)
      for (let i = 1; i < n[0] - 1; i++) {
        const id = grid[at(i, j, k)];
        if (!id) continue;
        if (grid[at(i - 1, j, k)] && grid[at(i + 1, j, k)] && grid[at(i, j - 1, k)] && grid[at(i, j + 1, k)] && grid[at(i, j, k - 1)] && grid[at(i, j, k + 1)]) continue;
        // Cubes tucked under others are a little darker.
        let over = 0;
        for (let a = -1; a < 2; a++) for (let c = -1; c < 2; c++) if (j + 1 < n[1] && grid[at(i + a, j + 1, k + c)]) over++;
        const c = paints[id];
        const s = 1 - over * 0.022;
        out.push((i + lo[0] + 0.5) * cell, (j + lo[1] + 0.5) * cell, (k + lo[2] + 0.5) * cell, c[0] * s, c[1] * s, c[2] * s, c[3]);
      }
  return new Float32Array(out);
}


/* ---- how a cube is drawn ---- */
const VERT = /* glsl */ `
attribute vec3 aAt;
attribute vec4 aPaint;
attribute float aLuck;
uniform float uCell, uBuilt, uThrow, uPokeAge;
uniform vec3 uPoke;
varying vec3 vPaint, vN, vW;
varying float vGlow, vFar;
varying vec2 vUv;
vec3 scatter(float n) { return fract(sin(vec3(n, n + 1.7, n + 4.1) * vec3(431.7, 727.3, 311.9)) * 43758.5) * 2.0 - 1.0; }
void main() {
  float b = clamp(uBuilt * 1.7 - aLuck * 0.7, 0.0, 1.0);
  b = 1.0 - pow(1.0 - b, 3.0);
  vec3 p = aAt + (scatter(aLuck) + vec3(0.0, 0.7, 0.0)) * uThrow * (1.0 - b);
  vec4 c = modelMatrix * vec4(p, 1.0);
  float d = distance(c.xyz, uPoke);
  float ring = exp(-pow((d - uPokeAge * 5.0) * 1.6, 2.0)) * exp(-uPokeAge * 1.5) * step(uPokeAge, 4.0);
  c.xyz += (vec3(0.0, 0.5, 0.0) + scatter(aLuck) * 0.22) * ring;
  mat3 m = mat3(modelMatrix);
  c.xyz += m * position * uCell * b * (1.0 + ring * 0.2);
  vW = c.xyz;
  vN = normalize(m * normal);
  vPaint = aPaint.rgb * (0.93 + 0.14 * fract(aLuck * 57.0));
  vGlow = aPaint.a;
  vUv = uv;
  vec4 e = viewMatrix * c;
  vFar = -e.z;
  gl_Position = projectionMatrix * e;
}`;
const FRAG = /* glsl */ `
uniform vec3 uSky, uGround, uKey, uKeyDir, uFog, uLampAt[3], uLamp[3];
uniform float uFogAt, uClear;
varying vec3 vPaint, vN, vW;
varying float vGlow, vFar;
varying vec2 vUv;
void main() {
  vec3 light = mix(uGround, uSky, vN.y * 0.5 + 0.5) + uKey * max(dot(vN, uKeyDir), 0.0);
  for (int i = 0; i < 3; i++) {
    vec3 to = uLampAt[i] - vW;
    float d = length(to);
    light += uLamp[i] * (0.25 + 0.75 * max(dot(vN, to / d), 0.0)) / (1.0 + d * d * 0.22);
  }
  vec3 c = mix(vPaint * light, vPaint * 1.08, vGlow);
  vec2 q = min(vUv, 1.0 - vUv);
  vec2 w = fwidth(vUv);
  float seam = smoothstep(0.0, 0.07, min(q.x, q.y));
  float near = 1.0 - smoothstep(0.05, 0.3, max(w.x, w.y));
  c *= mix(1.0, mix(0.72, 1.03, seam), near * (1.0 - vGlow * 0.55));
  float f = 1.0 - exp(-pow(vFar / uFogAt, 1.6));
  c = mix(c, uFog, f * (1.0 - uClear) * (1.0 - vGlow * 0.45));
  gl_FragColor = vec4(c, 1.0);
}`;

const FALL_VERT = /* glsl */ `
attribute vec3 aAt;
uniform float uTime, uSpeed, uSway;
uniform vec3 uEye;
varying float vA;
void main() {
  vec3 p = aAt;
  float own = fract(aAt.x * 7.3);
  p.y = mod(p.y - uTime * uSpeed * (1.0 + 0.4 * own), 14.0) - 1.0;
  p.x += p.y * 0.06 + sin(uTime * (0.8 + own) + aAt.z * 3.0) * uSway;
  p.z += uEye.z - 1.5;
  float a = uTime * (0.6 + own * 2.0) * min(uSway * 4.0, 1.0) + own * 6.0 * uSway;
  vec3 q = position;
  q.xy = mat2(cos(a), sin(a), -sin(a), cos(a)) * q.xy;
  p.x += uEye.x;
  p.y += max(0.0, uEye.y - 6.0);
  p += q;
  vA = smoothstep(0.6, 3.0, uEye.z - p.z);
  gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0);
}`;
const FALL_FRAG = /* glsl */ `
uniform float uShow;
uniform vec3 uTint;
varying float vA;
void main() { gl_FragColor = vec4(uTint, uShow * vA); }`;

const SKY_FRAG = /* glsl */ `
uniform vec3 uTop, uLow;
uniform vec2 uMoon;
uniform float uHalo, uAspect;
varying vec2 vUv;
void main() {
  vec3 c = mix(uLow, uTop, smoothstep(0.0, 0.95, vUv.y));
  vec2 d = (vUv - uMoon) * vec2(uAspect, 1.0);
  c += vec3(0.5, 0.55, 0.72) * uHalo * exp(-dot(d, d) * 5.0);
  gl_FragColor = vec4(c, 1.0);
}`;

const FALLS = {
  rain: { size: [0.014, 0.42, 0.014], speed: 13, sway: 0, tint: "b8dbff", show: 0.5, n: 1 },
  snow: { size: [0.05, 0.05, 0.05], speed: 1, sway: 0.3, tint: "ffffff", show: 0.9, n: 0.9 },
  petals: { size: [0.09, 0.06, 0.02], speed: 0.9, sway: 0.5, tint: "ff9fbd", show: 0.95, n: 0.4 },
};

/** Opens a stage on a canvas. light: true draws bigger, fewer cubes for phones. */
export function openStage(canvas, light = false) {
  const gl = new T.WebGLRenderer({ canvas, antialias: true, powerPreference: "high-performance", stencil: false, preserveDrawingBuffer: true });
  gl.outputColorSpace = T.LinearSRGBColorSpace;
  gl.autoClear = false;
  const scene = new T.Scene(), camera = new T.PerspectiveCamera(38, 1, 0.1, 400);
  const cube = new T.BoxGeometry(1, 1, 1), made = [cube, gl], rnd = dice(7), fine = light ? 1.3 : 1;
  const v3 = (a = [0, 0, 0]) => new T.Vector3(...a);
  const all = {
    uSky: { value: v3() }, uGround: { value: v3() }, uKey: { value: v3() }, uKeyDir: { value: v3([0.35, 0.65, 0.68]).normalize() },
    uFog: { value: v3() }, uFogAt: { value: 60 },
    uLampAt: { value: [v3(), v3(), v3()] }, uLamp: { value: [v3(), v3(), v3()] },
    uPoke: { value: v3([0, -999, 0]) }, uPokeAge: { value: 99 },
  };
  const S = { scene, camera, light, fine, count: 0, rnd };

  /** An empty holder. Turn or move it and everything inside goes along. */
  S.group = (parent = scene, x = 0, y = 0, z = 0) => {
    const g = new T.Group();
    g.position.set(x, y, z);
    parent.add(g);
    return g;
  };
  /**
   * Builds shapes from cubes of one size and puts them in parent. Good sizes: people .05, props .1, a train .14, a city 1.
   * mesh.build(0 to 1) puts it together from flying cubes. throwBy: how far they fly. clear: 1 is never hidden by fog.
   */
  S.cubes = (parent = scene, parts, size, { throwBy = 3, clear = 0 } = {}) => {
    const data = fill(parts, size), n = data.length / 7;
    S.count += n;
    const at = new Float32Array(n * 3), paint = new Float32Array(n * 4), luck = new Float32Array(n);
    for (let i = 0; i < n; i++) {
      at.set(data.subarray(i * 7, i * 7 + 3), i * 3);
      paint.set(data.subarray(i * 7 + 3, i * 7 + 7), i * 4);
      luck[i] = rnd();
    }
    const geo = new T.InstancedBufferGeometry();
    geo.index = cube.index;
    for (const k of ["position", "normal", "uv"]) geo.attributes[k] = cube.attributes[k];
    geo.setAttribute("aAt", new T.InstancedBufferAttribute(at, 3));
    geo.setAttribute("aPaint", new T.InstancedBufferAttribute(paint, 4));
    geo.setAttribute("aLuck", new T.InstancedBufferAttribute(luck, 1));
    geo.instanceCount = n;
    const mat = new T.ShaderMaterial({ vertexShader: VERT, fragmentShader: FRAG, uniforms: { ...all, uCell: { value: size }, uBuilt: { value: 1 }, uThrow: { value: throwBy }, uClear: { value: clear } } });
    const mesh = new T.Mesh(geo, mat);
    mesh.frustumCulled = false;
    mesh.build = (v) => (mat.uniforms.uBuilt.value = v);
    parent.add(mesh);
    made.push(geo, mat);
    return mesh;
  };

  /**
   * A person. look: { hair: "short" | "long" | "turban", top, bottom, dress, cloth, skin, hairColour } with colours like "e0a526".
   * hairColour "e8e4e0" makes someone old, and the turban look has a beard. For a child: who.body.scale.setScalar(.65).
   * cloth is the turban, or the flower in long hair. sit: true puts the hips at 0, for a seat or a roof.
   * Move them with .body, .head, .arms[0 left on screen, 1 right] and .legs. An arm at rotation.x -1.5 points forward.
   */
  S.person = (parent = scene, look = {}, sit = false) => {
    const { hair = "short", top = "e0a526", bottom = "25407e", dress = false, cloth = "ff7aa5", skin = "a86b4c", hairColour = "191722" } = look;
    const c = 0.05 * fine, hip = sit ? 0.06 : 0.55, SKIN = hex(skin), HAIR = hex(hairColour), TOP = hex(top), legC = dress ? hex(shade(skin, 0.85)) : hex(bottom);
    const body = S.group(parent);
    const trunk = [rod([0, hip + 0.08, 0], [0, hip + 0.44, 0], 0.21, 0.17, TOP), rod([0, hip + 0.5, 0], [0, hip + 0.62, 0], 0.07, 0.07, SKIN)];
    if (dress) {
      trunk.unshift(sit ? rod([0, hip, 0.02], [0, hip + 0.02, 0.32], 0.2, 0.22, TOP) : skirt(0.07, hip + 0.2, 0.36, 0.17, TOP));
      trunk.push(box(-0.1, hip + 0.3, 0.16, 0.12, 0.42, 0.12, hex("e9dfe6")));
    }
    S.cubes(body, trunk, c);
    const head = S.group(body, 0, hip + 0.86, 0);
    const face = [ball(0, 0, 0, 0.29, 0.29, 0.27, SKIN)];
    if (hair === "turban") {
      const C = hex(cloth), D = hex(shade(cloth, 0.78));
      face.push(ball(0, -0.13, 0.02, 0.27, 0.2, 0.27, HAIR, (x, y, z) => y < 0.06 && z > -0.1 && !(Math.abs(x) < 0.08 && y > -0.02 && z > 0.1)));
      face.push(ball(0, 0.17, -0.02, 0.36, 0.27, 0.34, (x, y) => (Math.floor((y + Math.abs(x) * 0.7) / 0.1) % 2 ? D : C), (x, y, z) => y > -0.06 || z < 0.02));
    } else {
      face.push(ball(0, 0.07, -0.04, 0.325, 0.31, 0.3, HAIR, (x, y, z) => y > 0.08 || z < 0.02), ball(0, 0.27, 0.13, 0.24, 0.1, 0.16, HAIR));
    }
    for (const x of [-0.12, 0.12]) face.push(box(x, 0, 0.24, 0.075, 0.15, 0.05, hex("120f1c")), box(x + 0.02, 0.05, 0.25, 0.04, 0.05, 0.08, hex("ffffff", 0.7)));
    for (const x of [-0.19, 0.19]) face.push(box(x, -0.1, 0.22, 0.08, 0.05, 0.06, hex("cf6a5c")));
    face.push(box(0, -0.13, 0.25, 0.11, 0.04, 0.05, hex("5d2a2a")));
    if (hair === "long") face.push(rod([0, 0.02, -0.22], [0, -0.5, -0.24], 0.2, 0.13, HAIR), ball(0.24, 0.2, 0.1, 0.09, 0.09, 0.09, hex(cloth)));
    S.cubes(head, face, c);
    const limb = (x, y, len, r, paint, end, foot) => {
      const g = S.group(body, x, y, 0);
      S.cubes(g, [rod([0, 0, 0], [0, -len, 0], r, r, paint), foot ? box(0, -len - 0.01, 0.05, 0.16, 0.1, 0.27, end) : ball(0, -len - 0.02, 0, 0.08, 0.08, 0.08, end)], c);
      return g;
    };
    const who = {
      body, head,
      arms: [limb(-0.25, hip + 0.46, 0.36, 0.075, TOP, SKIN, false), limb(0.25, hip + 0.46, 0.36, 0.075, TOP, SKIN, false)],
      legs: [limb(-0.1, hip + 0.02, 0.48, 0.085, legC, hex("2a2230"), true), limb(0.1, hip + 0.02, 0.48, 0.085, legC, hex("2a2230"), true)],
      /** Swings arms and legs. steps grows by 1 each step; how: 1 is a walk, 1.6 a run, 0 stands still. */
      walk(steps, how = 1) {
        const a = Math.sin(steps * Math.PI) * 0.55 * how;
        who.legs[0].rotation.x = a;
        who.legs[1].rotation.x = -a;
        who.arms[0].rotation.x = -a * 0.7;
        who.arms[1].rotation.x = a * 0.7;
        body.position.y = Math.abs(Math.cos(steps * Math.PI)) * 0.03 * how;
      },
    };
    return who;
  };
  /** Things to hold. Put them in an arm: S.umbrella(boy.arms[1]). The hand is at y -.38. */
  S.umbrella = (parent, colour = "d9273a") => {
    const g = S.group(parent), A = hex(colour), B = hex(shade(colour, 0.84));
    S.cubes(g, [
      box(0.01, 0.6, 0.01, 0.03, 1.5, 0.03, hex("c9ccd8", 0.15)),
      ball(0, 0.86, 0, 0.92, 0.5, 0.92, (x, _y, z) => (Math.floor((Math.atan2(z, x) / Math.PI) * 4 + 8) % 2 ? A : B), (x, y, z) => y > 0.1 && (x / 0.84) ** 2 + (y / 0.41) ** 2 + (z / 0.84) ** 2 > 1),
    ], 0.06 * fine);
    return g;
  };
  S.flowers = (parent) => {
    const g = S.group(parent), tint = ["ffce4b", "ff7aa5", "e9dfff", "ff5a4d"].map((h) => hex(h));
    S.cubes(g, [rod([0, -0.14, 0], [0, 0.12, 0], 0.03, 0.11, hex("f2eee6")), ball(0, 0.18, 0, 0.16, 0.12, 0.16, (x, y, z) => tint[Math.abs(Math.round(x * 23) + Math.round(y * 31) + Math.round(z * 19)) % 4])], 0.05 * fine);
    return g;
  };
  /** Rows of houses with lit windows, from x0 to x1 and from z0 back to z1. */
  S.city = (parent, { x0 = -52, x1 = 84, z0 = -22, z1 = -92, walls = ["222a4c", "283259", "1f2a47", "30305c"], roof = "7d3044" } = {}) => {
    const city = [], pale = walls.map((h) => hex(h)), lit = ["ffd98a", "ffbd62", "ffe9b8"].map((h) => hex(h, 1)), step = light ? 11 : 8.5;
    let id = 0;
    for (let z = z0; z > z1; z -= step)
      for (let x = x0; x < x1; x += step) {
        const i = ++id, w = 4 + Math.floor(rnd() * 3), X = Math.round(x + rnd() * 3), Z = Math.round(z - rnd() * 3), h = 7 + Math.floor(rnd() * 12 + (rnd() > 0.85 ? 11 : 0));
        city.push(box(X, h / 2 - 6, Z, w, h + 6, w, (a, b, c) => {
          const q = Math.sin(Math.floor(a) * 12.9 + Math.floor(b) * 78.2 + Math.floor(c) * 37.7 + i) * 43758.5, f = q - Math.floor(q);
          return Math.floor(b) % 2 && Math.floor(a + c) % 2 && b < h - 4 && f > 0.52 ? lit[Math.floor(f * 100) % 3] : pale[i % pale.length];
        }));
        if (i % 3 === 0) city.push(box(X, h - 2, Z, 2, 2, 2, hex(roof)));
      }
    return S.cubes(parent, city, 1, { throwBy: 26 });
  };

  /* ---- light, weather, camera ---- */
  const skyMat = new T.ShaderMaterial({ vertexShader: "varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 1.0, 1.0); }", fragmentShader: SKY_FRAG, depthTest: false, depthWrite: false, uniforms: { uTop: { value: v3() }, uLow: { value: v3() }, uMoon: { value: new T.Vector2(0.5, 0.5) }, uHalo: { value: 0 }, uAspect: { value: 1 } } });
  const skyGeo = new T.PlaneGeometry(2, 2), sky = new T.Mesh(skyGeo, skyMat);
  sky.frustumCulled = false;
  sky.renderOrder = -1;
  scene.add(sky);
  made.push(skyMat, skyGeo);
  const put = (v, h, k = 1) => (h.length === 3 ? v.set(...h) : v.set(...hex(h).slice(0, 3))).multiplyScalar(k);
  /** Colours of the air. top and low: the sky. fog: what far things fade to. above and below: soft light. key: the main light. */
  S.air = ({ top, low, fog, fogAt, above, below, key }) => {
    if (top) put(skyMat.uniforms.uTop.value, top);
    if (low) put(skyMat.uniforms.uLow.value, low);
    if (fog) put(all.uFog.value, fog);
    if (fogAt) all.uFogAt.value = fogAt;
    if (above) put(all.uSky.value, above);
    if (below) put(all.uGround.value, below);
    if (key) put(all.uKey.value, key);
  };
  /** Up to three lamps, i = 0, 1, 2. power about 1 to 3. */
  S.lamp = (i, at, colour = "ffd08a", power = 1.5) => {
    all.uLampAt.value[i].set(...at);
    put(all.uLamp.value[i], colour, power);
  };
  /** A glow in the sky behind a thing such as the moon. */
  S.halo = (at, power) => {
    const v = v3(at).project(camera);
    skyMat.uniforms.uMoon.value.set(v.x * 0.5 + 0.5, v.y * 0.5 + 0.5);
    skyMat.uniforms.uHalo.value = v.z < 1 ? power : 0;
  };
  let fall = null;
  /** kind: "rain", "snow", "petals" or "clear". Then S.fall(show, seconds) each frame. */
  S.weather = (kind) => {
    const f = FALLS[kind];
    if (!f) return;
    const n = Math.round((light ? 320 : 760) * f.n), at = new Float32Array(n * 3), geo = new T.InstancedBufferGeometry(), one = new T.BoxGeometry(...f.size);
    for (let i = 0; i < n; i++) at.set([(rnd() - 0.5) * 26, rnd() * 14, -rnd() * 15], i * 3);
    geo.index = one.index;
    geo.attributes.position = one.attributes.position;
    geo.setAttribute("aAt", new T.InstancedBufferAttribute(at, 3));
    geo.instanceCount = n;
    const mat = new T.ShaderMaterial({ vertexShader: FALL_VERT, fragmentShader: FALL_FRAG, transparent: true, depthWrite: false, uniforms: { uTime: { value: 0 }, uShow: { value: 1 }, uSpeed: { value: f.speed }, uSway: { value: f.sway }, uTint: { value: put(v3(), f.tint) }, uEye: { value: camera.position } } });
    fall = new T.Mesh(geo, mat);
    fall.show = f.show;
    fall.frustumCulled = false;
    fall.renderOrder = 5;
    scene.add(fall);
    made.push(geo, one, mat);
  };
  S.fall = (show, seconds) => {
    if (!fall) return;
    fall.visible = show > 0.01;
    fall.material.uniforms.uShow.value = fall.show * show;
    fall.material.uniforms.uTime.value = seconds + 40;
  };
  let aspect = 1;
  S.size = (w, h) => {
    gl.setPixelRatio(1);
    gl.setSize(w, h, false);
    camera.aspect = aspect = w / h;
    skyMat.uniforms.uAspect.value = aspect;
    // The words are at the top, so the picture sits a little lower.
    camera.setViewOffset(w, h, 0, -h * 0.07, w, h);
  };
  /** from and at are [x, y, z]. fov: 34 is close, 46 is wide. A little hand-held drift is added. */
  S.look = (from, at, fov = 38, seconds = 0) => {
    const far = Math.hypot(...from.map((v, i) => v - at[i]));
    camera.fov = Math.min(76, fov * (aspect < 1 ? mix(1.42, 1.12, span(aspect, 0.45, 1)) : 1));
    camera.position.set(from[0] + Math.sin(seconds * 0.5) * far * 0.008, from[1] + Math.sin(seconds * 0.37) * far * 0.006, from[2]);
    camera.lookAt(...at);
    camera.updateProjectionMatrix();
    camera.updateMatrixWorld();
  };
  S.draw = () => {
    gl.clear();
    gl.render(scene, camera);
  };
  S.dispose = () => {
    made.forEach((m) => m.dispose());
  };
  return S;
}
