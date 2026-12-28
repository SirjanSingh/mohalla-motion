/**
 * The film. This one is The Last Train: someone waits, a train comes, they meet, it takes off, and there is the moon.
 * To make another film, change this file only. kit.js has the parts. See "Without Blender" in ../SKILL.md.
 *
 * A story gives: STORIES (what people can pick), SHOTS (in order, share is the part of the time) and build(S, o),
 * which makes everything once and returns draw(shot, u, t): shot counts from 0, u goes 0 to 1 inside the shot, t is seconds.
 */
import { ball, box, clamp, ease, heart, hex, mix, rod, shade, span } from "./kit.js";

const HIM = { hair: "short", top: "e0a526", bottom: "25407e" };
const HER = { hair: "long", dress: true, top: "12808a" };
export const STORIES = [
  { id: "love", name: "Love story", words: ["Will you come?", "The last train", "You came", "Come with me", "To the moon and back"], one: HIM, two: HER, heart: true, sky: "night", weather: "rain", train: "a3202e", umbrella: "d9273a" },
  { id: "friends", name: "Best friends", words: ["Same place, same time", "Is that you?", "Finally!", "Just like old times", "Friends for life"], one: { ...HIM, top: "d9552e" }, two: { hair: "turban", cloth: "e8743b", top: "2f6fb3", bottom: "2f3a5c" }, heart: false, sky: "sunset", weather: "clear", train: "1f5fa8", umbrella: "ffc23d" },
  { id: "home", name: "Coming home", words: ["Counting the days", "Almost here", "Welcome home", "I missed you", "Home is you"], one: { hair: "turban", cloth: "c22f45", top: "e9e2d2", bottom: "4a3b2e" }, two: { ...HER, top: "b03a6b" }, heart: true, sky: "dawn", weather: "petals", train: "1f7a5a", umbrella: "ff7aa5" },
];
export const SHOTS = [
  { name: "Waiting", share: 0.2 },
  { name: "The train comes", share: 0.19 },
  { name: "They meet", share: 0.22 },
  { name: "Take off", share: 0.19 },
  { name: "The moon", share: 0.2 },
];
/** Which part of the ride each shot shows. The jumps between them are the cuts. */
const PART = [[0, 0.13], [0.165, 0.31], [0.375, 0.5], [0.6, 0.78], [0.865, 1]];

export const SKIES = {
  night: { name: "Night", low: ["21455c", "2a4468", "26367e", "2a44a0"], top: ["0d1f33", "10203e", "0a1138", "0b1650"], fog: ["1c3a52", "22385a", "152058", "18286e"], above: [["6f8fb0", 0.86], ["7a90b8", 0.9], ["7d8de0", 0.8], ["a8b4ee", 0.86]], disc: ["fbf1d2", "d6cba8"] },
  sunset: { name: "Sunset", low: ["d0624a", "c4586a", "a24a80", "f0874e"], top: ["4a2a5e", "40265e", "2d1e5c", "5a3278"], fog: ["84465c", "743f62", "4c3470", "93506e"], above: [["b48aa0", 0.95], ["b88a9c", 0.95], ["b088c0", 0.9], ["e0a8b8", 0.92]], disc: ["ffb648", "f79a3c"] },
  dawn: { name: "Dawn", low: ["f0b098", "e8a8a4", "b898cc", "f8c0ac"], top: ["6488c0", "6480be", "5a74c0", "7898d4"], fog: ["a89cb8", "9c94bc", "8a90c8", "b4a4c4"], above: [["c4c8dc", 1], ["ccc4d8", 1], ["c0c4ec", 0.98], ["e4d4e4", 1]], disc: ["fff6e6", "f3dcd2"] },
};
const STOPS = [0, 0.5, 0.78, 1];

// when, camera at, looking at, field of view
const PATH = [
  [0, [-4.6, 2.5, 8.4], [-0.3, 1.5, -1], 38],
  [0.14, [-2.2, 1.6, 5.0], [-0.55, 1.45, 0], 36],
  [0.165, [-5.6, 1.4, 4.8], [1.0, 1.7, -2.4], 46],
  [0.32, [-3.4, 1.7, 5.2], [0.6, 1.6, -1.6], 44],
  [0.375, [0.9, 1.7, 7.4], [0.05, 1.45, 0], 36],
  [0.5, [0.1, 1.45, 5.4], [0.05, 1.5, 0], 34],
  [0.6, [-3, 3, 13], [5, 7, -5], 46],
  [0.7, [2, 15, 13], [13, 15, -14], 46],
  [0.79, [14, 36, 6], [23, 38, -26], 46],
  [0.865, [39, 57.5, -17], [34, 56.4, -34], 42],
  [1, [33.6, 55.4, -23.6], [34, 56.3, -34], 38],
];
const END = [34, 52, -34];

export function build(S, o) {
  const { light, fine } = S, rnd = S.rnd;
  const sky = SKIES[o.sky] || SKIES.night;

  /* the station */
  const station = S.group();
  const stones = ["4a4c63", "52546c", "45465c"].map((h) => hex(h));
  const floor = S.cubes(station, [box(0, -0.4, 1.9, light ? 22 : 30, 0.8, 7.2, (x, _y, z) => (z < -1.4 ? hex("f0b03a", 0.25) : stones[Math.abs(Math.floor(x / 0.9) * 3 + Math.floor(z / 0.9) * 5) % 3]))], light ? 0.3 : 0.225, { throwBy: 4 });
  const iron = hex("23263a");
  const things = S.cubes(station, [
    box(-3.3, 0.5, 0.1, 1.7, 0.1, 0.5, hex("8a4b2c")), box(-3.3, 0.88, -0.14, 1.7, 0.42, 0.1, hex("97542f")), box(-3.95, 0.24, 0.1, 0.1, 0.48, 0.45, iron), box(-2.65, 0.24, 0.1, 0.1, 0.48, 0.45, iron),
    box(-2, 1.65, -0.7, 0.12, 3.3, 0.12, iron), box(-2, 0.12, -0.7, 0.4, 0.24, 0.4, iron), box(-1.72, 3.28, -0.7, 0.7, 0.1, 0.12, iron), ball(-1.42, 3.05, -0.7, 0.21, 0.21, 0.21, hex("ffdf96", 1)),
    box(4.1, 1.2, -0.6, 0.12, 2.4, 0.12, iron), box(6.1, 1.2, -0.6, 0.12, 2.4, 0.12, iron), box(5.1, 2.3, -0.6, 2.5, 0.7, 0.14, hex("ffc23d", 0.55)), box(5.1, 2.3, -0.52, 2.2, 0.42, 0.12, hex("17224a")),
  ], 0.1 * fine, { throwBy: 5 });
  const L = light ? 60 : 90;
  S.cubes(station, [box(0, -1.05, -3.2, L, 0.2, 3.4, hex("2c2b3a")), box(0, -0.85, -2.5, L, 0.18, 0.2, hex("8b90a8")), box(0, -0.85, -3.9, L, 0.18, 0.2, hex("8b90a8"))], light ? 0.4 : 0.3);
  const town = S.city(undefined, o.sky === "dawn" ? { walls: ["6a6f9c", "7478a4", "61668f", "8078a8"] } : o.sky === "sunset" ? { walls: ["45305c", "523666", "3c2a54", "5c3a62"] } : {});
  town.position.y = -1;

  /* the train */
  const train = S.group(), red = o.train;
  const carriage = (x, engine) => {
    const g = S.group(train, x);
    const parts = [
      box(0, 1.35, 0, 8.4, 2.5, 2.6, (_x, y) => (y > 0.55 && y < 0.8 ? hex("f5c069") : y < 0.35 ? hex(shade(red, 0.72)) : hex(red))),
      box(0, 2.68, 0, 8.6, 0.26, 2.3, hex("39203a")),
      box(0, 0, 0, 7.9, 0.24, 2.2, hex("1c1a28")),
    ];
    for (let i = -3; i <= 3; i++)
      if (!engine && i === 0) parts.push(box(0, 1.2, 1.25, 1.25, 2.1, 0.16, hex(shade(red, 0.58))), box(0, 1.5, 1.27, 0.7, 0.9, 0.16, hex("ffe2a0", 1)));
      else parts.push(box(i * 1.14, 1.62, 1.26, 0.9, 0.95, 0.16, hex("f0b765")), box(i * 1.14, 1.62, 1.28, 0.7, 0.75, 0.16, hex("ffe9b4", 1)));
    for (const w of [-3, -2, 2, 3]) parts.push(ball(w * 1.1, -0.28, 1, 0.36, 0.36, 0.14, hex("3a3d52")), ball(w * 1.1, -0.28, 1.1, 0.12, 0.12, 0.14, hex("c9a25a")));
    if (engine) parts.push(box(4.4, 1, 0, 0.7, 1.7, 2.3, hex(shade(red, 0.86))), box(4.8, 0.9, 0.7, 0.2, 0.36, 0.36, hex("fff3c4", 1)), box(4.8, 0.9, -0.7, 0.2, 0.36, 0.36, hex("fff3c4", 1)), box(4.8, 1.55, 0, 0.16, 0.3, 1.3, hex("ffc23d", 0.6)));
    S.cubes(g, parts, 0.14 * fine);
    return g;
  };
  const cars = [carriage(8.8, true), carriage(0, false), carriage(-8.8, false)];
  if (!light) cars.push(carriage(-17.6, false));

  /* the two of them: once on the platform, once on the roof */
  const one = S.person(undefined, o.one), two = S.person(undefined, o.two);
  const brolly = S.umbrella(one.arms[1], o.umbrella);
  const bunch = o.heart ? S.flowers(one.arms[0]) : null;
  const pair = S.group(cars[1], 0, 2.82, 0.85);
  const sit1 = S.person(pair, o.one, true), sit2 = S.person(pair, o.two, true);
  sit1.body.position.x = -0.42;
  sit2.body.position.x = 0.42;
  const roofBrolly = S.umbrella(sit1.arms[0], o.umbrella);
  const love = o.heart ? S.cubes(undefined, heart(hex("ff5c80", 0.85)), 0.06 * fine, { throwBy: 2.4 }) : null;

  /* the end */
  const pits = [[-4, 3, 2.6], [5, 5, 1.7], [3, -5, 3], [-6, -4, 1.6], [0, 8, 1.5], [8, -1, 1.4]];
  const moon = S.cubes(undefined, [ball(0, 0, 0, 13, 13, 5, (x, y) => (pits.some(([a, b, r]) => (x - a) ** 2 + (y - b) ** 2 < r * r) ? hex(sky.disc[1], 0.92) : hex(sky.disc[0], 0.95)), (_x, _y, z) => z > -0.5)], light ? 0.62 : 0.5, { throwBy: 16, clear: 1 });
  moon.position.set(END[0] + 0.3, END[1] + 7.5, END[2] - 34);
  const clouds = S.group();
  const soft = { night: ["5c7fe0", "4d6fd2", "6b8df0"], sunset: ["e88a9a", "d4708c", "f7a69a"], dawn: ["ffffff", "e8e4f4", "fff2ec"] }[o.sky] || ["5c7fe0", "4d6fd2", "6b8df0"];
  for (const [x, y, z, s] of [[26, 51.4, -39, 1.1], [42.5, 50.8, -38, 1.2], [35, 48.8, -32.5, 1], [16, 24, -26, 1.3]])
    S.cubes(clouds, [ball(x, y, z, 3 * s, 1.3 * s, 1.4 * s, hex(soft[0])), ball(x - 2.2 * s, y - 0.4 * s, z, 2 * s, 0.9 * s, 1.2 * s, hex(soft[1])), ball(x + 2.3 * s, y - 0.3 * s, z + 0.3, 2.2 * s, 1.1 * s, 1.2 * s, hex(soft[2]))], 0.36 * fine, { throwBy: 5 });
  const stars = S.cubes(undefined, Array.from({ length: light ? 90 : 170 }, () => box(END[0] + (rnd() - 0.5) * 150, 26 + rnd() * 74, END[2] - 62 - rnd() * 8, 0.3, 0.3, 0.3, hex("ffffff", 1))), 0.4, { clear: 1, throwBy: 0 });
  S.weather(o.weather);

  const curve = (t, a, b, c, d) => 0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t * t * t);
  function camera(p, shot, s) {
    // Two stops for each shot, three for the flight.
    const mine = PATH.filter(([w]) => w >= PART[shot][0] - 0.001 && w <= PART[shot][1] + 0.021);
    let i = 0;
    while (i < mine.length - 2 && p > mine[i + 1][0]) i++;
    const q = [mine[Math.max(0, i - 1)], mine[i], mine[i + 1], mine[Math.min(mine.length - 1, i + 2)]];
    const t = clamp((p - q[1][0]) / (q[2][0] - q[1][0]));
    const at = (n) => [0, 1, 2].map((k) => curve(t, q[0][n][k], q[1][n][k], q[2][n][k], q[3][n][k]));
    S.look(at(1), at(2), mix(q[1][3], q[2][3], t), s);
  }
  const tint = (list, p) => {
    let i = 0;
    while (i < 2 && p > STOPS[i + 1]) i++;
    const k = span(p, STOPS[i], STOPS[i + 1]), get = (v) => (Array.isArray(v) ? hex(v[0]).slice(0, 3).map((n) => n * v[1]) : hex(v).slice(0, 3));
    const a = get(list[i]), b = get(list[i + 1]);
    return a.map((v, n) => mix(v, b[n], k));
  };
  const fly = (t) => [mix(0, END[0], t ** 1.15), END[1] * ease(t) ** 1.25, mix(-3.2, END[2], ease(t))];

  return function draw(shot, u, s) {
    const p = mix(PART[shot][0], PART[shot][1], u);
    S.air({ low: tint(sky.low, p), top: tint(sky.top, p), fog: tint(sky.fog, p), above: tint(sky.above, p), below: tint(["2f3550", "4a3b4e", "3b3f8a", "6a5a86"], p), key: tint([["5a7aa8", 0.5], ["8a86a8", 0.5], ["c0b0a8", 0.55], ["ffe9c0", 0.62]], p), fogAt: mix(52, 120, span(p, 0.52, 0.72)) });

    // The platform puts itself together, then the train arrives.
    const built = span(p, -0.05, 0.06);
    floor.build(built);
    things.build(built);
    town.build(span(p, -0.07, 0.08));
    const come = 1 - (1 - clamp((p - 0.15) / 0.13)) ** 3, up = clamp((p - 0.56) / 0.34);
    const here = fly(up), next = fly(clamp(up + 0.02)), d = next.map((v, i) => v - here[i]);
    const level = Math.min(span(up, 0, 0.12), 1 - span(up, 0.74, 0.92));
    train.visible = p > 0.14;
    train.position.set(here[0] - 58 * (1 - come), here[1] + (up > 0 ? Math.sin(s * 1.3) * 0.12 * span(up, 0.1, 0.4) : 0), here[2]);
    train.rotation.set(0, Math.atan2(-d[2], Math.max(d[0], 0.4)) * 0.55 * level, Math.atan2(d[1], Math.hypot(d[0], d[2]) + 0.01) * 0.62 * level);
    cars.forEach((c, i) => (c.position.y = up > 0 ? Math.sin(s * 1.7 - i * 0.9) * 0.16 * level : come < 0.98 ? Math.sin(s * 31 + i) * 0.012 : 0));

    // They meet.
    const ground = shot < 3, out = span(p, 0.375, 0.43);
    one.body.visible = ground;
    two.body.visible = shot === 2;
    one.body.position.set(-0.62, 0, 0.3);
    one.body.rotation.y = shot === 0 ? mix(0.35, -0.5, span(p, 0.08, 0.12)) : shot === 1 ? mix(-0.75, 0.3, span(p, 0.2, 0.28)) : 0.95;
    one.head.rotation.set(Math.sin(s * 1.6) * 0.03, shot === 0 ? Math.sin(s * 1.5) * 0.35 : 0.1, 0.04 * Math.sin(s * 1.1));
    one.body.scale.y = 1 + Math.sin(s * 2.2) * 0.008;
    one.arms[1].rotation.set(-1.75, 0, 0.12);
    brolly.position.set(0, -0.36, 0);
    brolly.rotation.set(1.72, 0, -0.1);
    // With flowers the arm holds them out. With a friend it waves.
    if (bunch) {
      one.arms[0].rotation.set(mix(-0.7, -1.35, out), 0, 0);
      bunch.position.set(0, -0.44, 0.02);
      bunch.rotation.x = 1.2;
    } else one.arms[0].rotation.set(shot === 2 ? -2.6 : -0.1, 0, shot === 2 ? -0.35 + Math.sin(s * 11) * 0.3 : 0);
    two.walk(out * 6, 1 - span(p, 0.42, 0.435));
    two.body.position.x = mix(0.2, 0.72, out);
    two.body.position.z = mix(-2.4, 0.3, out);
    two.body.rotation.y = mix(0, -0.95, span(p, 0.41, 0.44));
    if (out > 0.98) two.arms[0].rotation.x = mix(0, -1.15, span(p, 0.435, 0.46));
    if (!o.heart && out > 0.98) two.arms[1].rotation.set(-2.6 * span(p, 0.44, 0.46), 0, 0.35 + Math.sin(s * 10) * 0.3);
    two.head.rotation.z = 0.09 * Math.sin(s * 1.3);
    if (love) {
      love.visible = shot === 2 && p > 0.43;
      love.build(span(p, 0.435, 0.47));
      love.position.set(0.06, 1.62 + Math.sin(s * 2) * 0.04, 0.42);
      love.scale.setScalar(0.72 + Math.max(0, Math.sin(s * 5)) * 0.08);
      love.rotation.y = Math.sin(s * 0.9) * 0.4;
    }

    // On the roof.
    pair.visible = shot > 2;
    [sit1, sit2].forEach((who, k) => {
      who.legs[0].rotation.x = -1.05 + Math.sin(s * 2 + k) * 0.2;
      who.legs[1].rotation.x = -1.05 + Math.sin(s * 2 + 1.9 + k) * 0.2;
      who.head.rotation.set(0.02, (k ? -0.28 : 0.28) + Math.sin(s * 0.7 + k) * 0.12, k ? 0.1 : -0.06);
    });
    sit2.arms[0].rotation.set(-0.5, 0, 0.2);
    sit2.arms[1].rotation.set(-0.35, 0, 0.1);
    sit1.arms[1].rotation.set(-0.5, 0, -0.2);
    sit1.arms[0].rotation.set(-1.9, 0, -0.15);
    roofBrolly.position.set(0, -0.36, 0);
    roofBrolly.rotation.set(1.86, 0, 0.26);

    moon.visible = clouds.visible = shot > 2;
    stars.visible = shot > 2 && o.sky !== "dawn";
    moon.build(span(p, 0.8, 0.925));
    clouds.children.forEach((c, i) => (c.position.x = Math.sin(s * 0.16 + i * 2) * 0.7));
    station.visible = shot < 4;

    S.lamp(0, [-1.4, 2.9, -0.4], "ffb357", 2.4 * built * (o.sky === "dawn" ? 0.4 : 1));
    S.lamp(1, [train.position.x, train.position.y + 1.5, train.position.z + 2.6], "ffb462", p < 0.14 ? 0 : 1.7 - 1.1 * span(p, 0.6, 0.85));
    S.lamp(2, [moon.position.x, moon.position.y, END[2] - 6], sky.disc[0], 4.6 * span(p, 0.75, 0.95));
    S.fall(o.weather === "rain" ? (shot < 3 ? 1 : 0) : 1, s);
    if (shot === 3) {
      // Fly along beside them.
      const [x, y, z] = train.position.toArray();
      S.look([x - 7 + u * 5, y + 5.5 - u * 3.5, z + 13 + u], [x + 1.2, y + 2.4 + u * 0.5, z], 42, s);
    } else camera(p, shot, s);
    S.halo(moon.position.toArray(), moon.visible ? span(p, 0.8, 0.95) * 0.75 : 0);
    S.draw();
  };
}
