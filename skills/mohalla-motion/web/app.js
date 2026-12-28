/**
 * The page: what people pick, the preview, and saving the MP4. Everything happens on their device.
 * For AI apps: ?auto=film saves the video to web.py, ?auto=sheet saves a sheet of pictures. Settings come from reel.json.
 */
import { AudioBufferSource, BufferTarget, CanvasSource, Mp4OutputFormat, Output, canEncodeAudio, canEncodeVideo } from "./lib.js";
import { clamp, openStage } from "./kit.js";
import { SHOTS, SKIES, STORIES, build } from "./story.js";

const $ = (id) => document.getElementById(id);
const FPS = 30, auto = new URLSearchParams(location.search).get("auto");
const phone = matchMedia("(pointer: coarse)").matches && Math.min(screen.width, screen.height) < 820;
const TONES = {
  one: ["e0a526", "d9552e", "e9e2d2", "3c8a5a", "2f6fb3", "7a4bb0", "22243a"],
  two: ["12808a", "b03a6b", "d9552e", "e0a526", "2f6fb3", "7a4bb0", "f0ece2"],
  umbrella: ["d9273a", "ffc23d", "2f8fd0", "ff7aa5", "3aa66a", "f0ece2"],
  train: ["a3202e", "1f5fa8", "1f7a5a", "c7641c", "6b3a9a", "33364a"],
};
const HAIR = { short: "Short hair", long: "Long hair", turban: "Turban" };
const COLOUR = { e0a526: "yellow", d9552e: "orange", e9e2d2: "cream", "3c8a5a": "green", "2f6fb3": "blue", "7a4bb0": "purple", "22243a": "black", "12808a": "teal", b03a6b: "pink", f0ece2: "white", d9273a: "red", ffc23d: "yellow", "2f8fd0": "blue", ff7aa5: "pink", "3aa66a": "green", a3202e: "red", "1f5fa8": "blue", "1f7a5a": "green", c7641c: "orange", "6b3a9a": "purple", "33364a": "grey" };
const WEATHER = { rain: "Rain", snow: "Snow", petals: "Petals", clear: "Clear" };

const o = { story: STORIES[0].id, words: [], one: {}, two: {}, heart: true, umbrella: "d9273a", train: "a3202e", weather: "rain", sky: "night", seconds: 15 };
const view = $("view"), pen = view.getContext("2d"), film = document.createElement("canvas");
let stage = null, draw = null, cuts = [], song = null, start = 0, clock = 0, playing = true, saving = false, seen = 0, touched = false;

/* ---- the film ---- */
function pick(id) {
  const s = STORIES.find((x) => x.id === id) || STORIES[0];
  Object.assign(o, { story: s.id, heart: s.heart, one: { ...s.one }, two: { ...s.two }, sky: s.sky, weather: s.weather, train: s.train, umbrella: s.umbrella });
  // Never throw away words someone has written.
  if (!touched) o.words = [...s.words];
}
function rebuild(light = phone) {
  stage?.dispose();
  stage = openStage(film, light);
  draw = build(stage, o);
  stage.size(view.width, view.height);
}
/** When each shot starts, moved to the strongest beat close by. */
function plan() {
  let t = 0;
  cuts = SHOTS.map((s) => ((t += s.share), (t - s.share) * o.seconds));
  if (song) {
    const rate = song.sampleRate, data = song.getChannelData(0), hop = Math.round(rate / 50), n = Math.floor(o.seconds * 50), loud = [];
    let low = 0;
    for (let i = 0; i < n; i++) {
      let e = 0;
      for (let k = 0; k < hop; k += 4) {
        low += ((data[Math.floor(start * rate) + i * hop + k] || 0) - low) * 0.12;
        e += low * low;
      }
      loud.push(Math.sqrt(e));
    }
    const hit = loud.map((v, i) => Math.max(0, v - (loud[i - 1] ?? v)) + Math.max(0, v - (loud[i - 3] ?? v)));
    for (let c = 1; c < cuts.length; c++) {
      const mid = Math.round(cuts[c] * 50);
      let best = mid, top = 0;
      for (let i = Math.max(1, mid - 32); i <= Math.min(n - 60, mid + 32); i++) {
        const v = hit[i] * (1 - Math.abs(i - mid) / 80);
        if (v > top) [top, best] = [v, i];
      }
      cuts[c] = best / 50;
    }
  }
}
const now = (t) => {
  let i = cuts.length - 1;
  while (i > 0 && t < cuts[i]) i--;
  const end = cuts[i + 1] ?? o.seconds;
  return [i, clamp((t - cuts[i]) / (end - cuts[i])), t - cuts[i]];
};
/** The words: big, near the top, with a dark edge, inside the part Instagram keeps free. */
function write(text, since, w, h) {
  if (!text?.trim() || since < 0.12) return;
  const face = (px) => `800 ${px}px "Baloo 2", "Nirmala UI", "Noto Sans", system-ui, sans-serif`;
  const fit = (lines, px) => {
    pen.font = face(px);
    return Math.max(...lines.map((l) => pen.measureText(l).width)) <= w * 0.8;
  };
  const all = text.trim().split(/\s+/);
  let best = [[text.trim()], 0], one = 0;
  for (let k = 0; k < Math.min(all.length, 12); k++) {
    const lines = k ? [all.slice(0, k).join(" "), all.slice(k).join(" ")] : [all.join(" ")];
    let px = w * 0.135;
    while (px > w * 0.045 && !fit(lines, px)) px *= 0.95;
    if (!k) one = px;
    // Two lines only when the words get clearly bigger.
    if (px > best[1] && (!k || px > one * 1.3)) best = [lines, px];
  }
  const [lines, px] = best, pop = clamp((since - 0.12) / 0.32), s = pop < 1 ? 1 + 1.9 * (pop - 1) ** 3 + 0.9 * (pop - 1) ** 2 : 1;
  pen.save();
  pen.translate(w / 2, h * 0.235);
  pen.scale(s, s);
  pen.font = face(px);
  pen.textAlign = "center";
  pen.textBaseline = "middle";
  pen.lineJoin = "round";
  lines.forEach((l, i) => {
    const y = (i - (lines.length - 1) / 2) * px * 1.06;
    pen.lineWidth = px * 0.2;
    pen.strokeStyle = pen.fillStyle = "#1a1030";
    pen.strokeText(l, 0, y + px * 0.06);
    pen.strokeText(l, 0, y);
    pen.fillStyle = "#ffe7ae";
    pen.fillText(l, 0, y);
  });
  pen.restore();
}
function paint(t) {
  const [shot, u, since] = now(t), w = view.width, h = view.height;
  draw(shot, u, t);
  pen.drawImage(film, 0, 0, w, h);
  write(o.words[shot], since, w, h);
  // A short flash of light on each cut, and a soft end.
  if (shot && since < 0.1) {
    pen.fillStyle = `rgba(255,240,210,${0.34 * (1 - since / 0.1)})`;
    pen.fillRect(0, 0, w, h);
  }
}
function loop(ms) {
  requestAnimationFrame(loop);
  if (saving || !draw || !$("done").hidden) return;
  if (playing && !document.hidden) clock = (clock + Math.min(0.1, (ms - seen) / 1000)) % o.seconds;
  seen = ms;
  paint(clock);
  $("seek").value = (clock / o.seconds) * 1000;
}

/* ---- saving ---- */
async function cutSong() {
  const n = Math.round(o.seconds * 48000), off = new OfflineAudioContext(2, n, 48000), src = off.createBufferSource(), vol = off.createGain();
  src.buffer = song;
  src.connect(vol).connect(off.destination);
  vol.gain.setValueAtTime(0, 0);
  vol.gain.linearRampToValueAtTime(1, 0.04);
  vol.gain.setValueAtTime(1, o.seconds - 0.7);
  vol.gain.linearRampToValueAtTime(0, o.seconds);
  src.start(0, start, o.seconds);
  return off.startRendering();
}
let stopped = false;
async function save(tell) {
  let size = null;
  if ("VideoEncoder" in window) for (const [w, h] of [[1080, 1920], [720, 1280]]) if (!size && (await canEncodeVideo("avc", { width: w, height: h }))) size = [w, h];
  if (!size) throw new Error("This browser can’t save videos. Open this page in the newest Chrome or Safari, or on a laptop.");
  const was = [view.width, view.height];
  let lock = null;
  try {
    lock = await navigator.wakeLock?.request("screen").catch(() => null);
    [view.width, view.height] = size;
    stage.size(...size);
    const out = new Output({ format: new Mp4OutputFormat({ fastStart: "in-memory" }), target: new BufferTarget() });
    const video = new CanvasSource(view, { codec: "avc", bitrate: size[0] === 1080 ? 10e6 : 6e6, keyFrameInterval: 1 });
    out.addVideoTrack(video, { frameRate: FPS });
    let sound = null;
    const wanted = song && $("keep").checked;
    if (wanted && "AudioEncoder" in window && (await canEncodeAudio("aac", { numberOfChannels: 2, sampleRate: 48000 }))) {
      sound = new AudioBufferSource({ codec: "aac", bitrate: 192e3 });
      out.addAudioTrack(sound);
    }
    await out.start();
    if (sound) await sound.add(await cutSong());
    const n = Math.round(o.seconds * FPS), began = performance.now();
    for (let f = 0; f < n; f++) {
      if (stopped) {
        await out.cancel();
        return null;
      }
      paint(f / FPS);
      await video.add(f / FPS, 1 / FPS);
      if (f % 5 === 4) {
        tell((f + 1) / n, ((performance.now() - began) / (f + 1)) * (n - f - 1) / 1000);
        await new Promise((r) => setTimeout(r));
      }
    }
    await out.finalize();
    return { blob: new Blob([out.target.buffer], { type: "video/mp4" }), sound: !!sound, wanted, size };
  } finally {
    [view.width, view.height] = was;
    stage.size(...was);
    lock?.release?.();
  }
}

/* ---- the form ---- */
const el = (tag, set = {}, ...kids) => {
  const e = Object.assign(document.createElement(tag), set);
  e.append(...kids);
  return e;
};
function choices(box, name, list, get, set) {
  box.replaceChildren(...list.map(([value, label]) => {
    const input = el("input", { type: "radio", name, value, checked: get() === value });
    input.onchange = () => set(value);
    return el("label", {}, input, el("span", { textContent: label }));
  }));
}
function tones(name, get, set) {
  document.querySelector(`[data-tone="${name}"]`).replaceChildren(...TONES[name].map((c) => {
    const input = el("input", { type: "radio", name: "tone-" + name, checked: get() === c, ariaLabel: COLOUR[c] });
    input.onchange = () => set(c);
    const dot = el("span");
    dot.style.setProperty("--c", "#" + c);
    return el("label", { title: COLOUR[c] }, input, dot);
  }));
}
let later = 0;
const change = (more) => (value) => {
  more(value);
  clearTimeout(later);
  later = setTimeout(rebuild, 60);
};
function form() {
  choices($("stories"), "story", STORIES.map((s) => [s.id, s.name]), () => o.story, change((v) => (pick(v), form(), (clock = 0))));
  $("words").replaceChildren(...SHOTS.map((s, i) => {
    const input = el("input", { value: o.words[i] || "", maxLength: 60, autocomplete: "off", enterKeyHint: "next" });
    input.oninput = () => ((o.words[i] = input.value), (touched = true));
    input.onfocus = () => (clock = cuts[i] + 0.6);
    return el("label", { textContent: `${i + 1}. ${s.name}` }, input);
  }));
  for (const w of ["one", "two"]) {
    choices(document.querySelector(`[data-who="${w}"]`), "who-" + w, Object.entries(HAIR), () => o[w].hair, change((v) => Object.assign(o[w], { hair: v, dress: v === "long", bottom: o[w].bottom || "2f3a5c", cloth: v === "turban" ? (w === "one" ? "c22f45" : "e8743b") : "ff7aa5" })));
    tones(w, () => o[w].top, change((v) => (o[w].top = v)));
  }
  tones("umbrella", () => o.umbrella, change((v) => (o.umbrella = v)));
  tones("train", () => o.train, change((v) => (o.train = v)));
  choices($("weather"), "weather", Object.entries(WEATHER), () => o.weather, change((v) => (o.weather = v)));
  choices($("sky"), "sky", Object.entries(SKIES).map(([k, v]) => [k, v.name]), () => o.sky, change((v) => (o.sky = v)));
  choices($("seconds"), "seconds", [[10, "10 seconds"], [15, "15 seconds"], [20, "20 seconds"], [30, "30 seconds"]], () => o.seconds, (v) => ((o.seconds = v), room(), plan()));
}
const say = (text) => {
  $("oops").textContent = text;
  $("oops").hidden = !text;
};
const clockText = (t) => `${Math.floor(t / 60)}:${String(Math.floor(t % 60)).padStart(2, "0")}`;
function room() {
  if (!song) return;
  $("start").max = Math.max(0, song.duration - o.seconds);
  start = Math.min(start, +$("start").max);
  $("start").value = start;
  $("startout").textContent = clockText(start);
}
let ears = null, voice = null;
/** Plays the song under the preview, only after the person asks. */
function hear() {
  voice?.stop();
  voice = null;
  if (!song || !playing || saving) return;
  ears ??= new AudioContext();
  ears.resume();
  voice = ears.createBufferSource();
  voice.buffer = song;
  voice.connect(ears.destination);
  voice.start(0, start, o.seconds);
}
async function takeSong(data, name) {
  ears ??= new AudioContext();
  song = await ears.decodeAudioData(data);
  if (song.duration < 3) throw new Error("short");
  $("songname").textContent = name;
  $("songmore").hidden = false;
  start = 0;
  room();
  plan();
}
$("song").onchange = async (e) => {
  const file = e.target.files[0];
  if (!file) return;
  say("");
  $("songname").textContent = "Reading the song…";
  try {
    await takeSong(await file.arrayBuffer(), file.name);
    clock = 0;
    hear();
  } catch {
    song = null;
    $("songmore").hidden = true;
    $("songname").textContent = "Choose a song";
    say("That file didn’t open as a song. Try an MP3 or M4A file.");
  }
};
$("start").oninput = () => ((start = +$("start").value), ($("startout").textContent = clockText(start)));
$("start").onchange = () => (plan(), (clock = 0), hear());
$("play").onclick = () => {
  playing = !playing;
  $("play").textContent = playing ? "Pause" : "Play";
  if (playing) clock = song ? 0 : clock;
  hear();
};
$("seek").oninput = () => {
  playing = false;
  $("play").textContent = "Play";
  hear();
  clock = (+$("seek").value / 1000) * o.seconds;
};
let link = "";
$("form").onsubmit = async (e) => {
  e.preventDefault();
  if (saving) return;
  if (document.activeElement?.matches("#words input")) document.activeElement.blur();
  say("");
  saving = true;
  stopped = false;
  hear();
  $("make").hidden = true;
  $("busy").hidden = false;
  try {
    const got = await save((part, left) => {
      $("bar").value = part;
      $("left").textContent = `${Math.round(part * 100)}% done, about ${Math.max(1, Math.round(left))} seconds left.`;
    });
    if (!got) return void ($("make").hidden = false);
    URL.revokeObjectURL(link);
    link = URL.createObjectURL(got.blob);
    $("done").src = $("save").href = link;
    $("done").hidden = false;
    $("save").download = `my-reel-${o.story}.mp4`;
    const file = new File([got.blob], $("save").download, { type: "video/mp4" });
    $("share").hidden = !(phone && navigator.canShare?.({ files: [file] }));
    $("share").onclick = () => navigator.share({ files: [file] }).catch(() => {});
    $("sound").textContent = got.sound ? "Your song is in the video." : got.wanted ? "Your browser can’t put songs in a video, so this one has no sound. Add the song in Instagram." : "The video has no sound. Add a song when you post it.";
    $("after").hidden = false;
    document.body.classList.add("ready");
    $("after").focus({ preventScroll: true });
    scrollTo({ top: 0 });
    $("done").play().catch(() => {});
  } catch (err) {
    console.error(err);
    say(/browser/.test(err.message) ? err.message : "The video stopped before it was finished. Close other apps, then try again with 10 seconds.");
    $("make").hidden = false;
  } finally {
    saving = false;
    $("busy").hidden = true;
    $("bar").value = 0;
  }
};
$("stop").onclick = () => (stopped = true);
$("again").onclick = () => {
  $("done").pause();
  $("done").hidden = $("after").hidden = true;
  document.body.classList.remove("ready");
  $("make").hidden = false;
  clock = 0;
  scrollTo({ top: 0 });
};
film.addEventListener("webglcontextlost", () => say("The picture stopped. Close other apps and open this page again."));

/* ---- start ---- */
async function robot() {
  const send = (name, body) => fetch(name, { method: "POST", body });
  try {
    if (auto === "film") {
      const got = await save((part) => fetch("progress?" + part.toFixed(2), { method: "POST" }));
      await send("reel.mp4", got.blob);
    } else {
      const w = 270, h = 480, across = SHOTS.length, sheet = el("canvas", { width: across * w, height: 3 * h }), g = sheet.getContext("2d");
      [view.width, view.height] = [w * 2, h * 2];
      stage.size(w * 2, h * 2);
      SHOTS.forEach((_, i) => [0.08, 0.5, 0.96].forEach((u, k) => {
        const end = cuts[i + 1] ?? o.seconds;
        paint(cuts[i] + Math.max(0.5, (end - cuts[i]) * u));
        g.drawImage(view, i * w, k * h, w, h);
      }));
      await send("all-shots.jpg", await new Promise((r) => sheet.toBlob(r, "image/jpeg", 0.9)));
    }
  } catch (e) {
    await send("failed", String(e?.stack || e));
  }
}
(async () => {
  try {
    pick(o.story);
    if (auto) {
      const mine = await fetch("reel.json").then((r) => (r.ok ? r.json() : {}));
      if (mine.story) pick(mine.story);
      for (const k of ["one", "two"]) Object.assign(o[k], mine[k]), delete mine[k];
      Object.assign(o, mine);
      if (mine.song) {
        await takeSong(await (await fetch("song")).arrayBuffer(), "song");
        start = +mine.song_start || 0;
      }
    }
    $("inapp").hidden = !/Instagram|FBAN|FBAV|Line\//.test(navigator.userAgent);
    await Promise.race([document.fonts.load('800 40px "Baloo 2"', "Aa आ"), new Promise((r) => setTimeout(r, 4000))]);
    form();
    plan();
    rebuild();
    paint(0);
    $("wait").hidden = true;
    if (auto) return robot();
    requestAnimationFrame(loop);
  } catch (e) {
    console.error(e);
    if (auto) fetch("failed", { method: "POST", body: String(e?.stack || e) });
    $("wait").textContent = "This phone or browser can’t draw 3D. Try the newest Chrome or Safari, or a laptop.";
  }
})();
