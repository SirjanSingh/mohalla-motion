"""Put a name on a wall in a 3D gali.

  python gali.py setup                        once: installs two small Python packages into ~/.raat-ki-gali
  python gali.py doctor                       checks Blender, FFmpeg and Python
  python gali.py still   FOLDER --name SIMRAN one picture to approve (add --at 2.8 for another second)
  python gali.py preview FOLDER               small, fast video
  python gali.py final   FOLDER               1080 x 1920, 30 fps, silent
  python gali.py beat    SONG [START]         lists strong beats after START seconds

FOLDER keeps your settings in gali.json, so next time you only pass what changes:
  --name TEXT        up to 24 characters, English or Hindi. A name or a short phrase, never song lyrics
  --mood             night, sunset, rain
  --camera           push, cup, lantern
  --colour ffe2a8    colour of the letters
  --beat 2.6         the second when the name appears
  --seconds 6        length, 4 to 10
  --song FILE --song-start 0     finds the beat for you, and adds a sound check copy
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
HOME = Path(os.environ.get("RAAT_KI_GALI_HOME") or Path.home() / ".raat-ki-gali")
LIBS = HOME / ("py%d%d" % sys.version_info[:2])
sys.path.insert(0, str(LIBS))
FPS, MAX_NAME = 30, 24
DEFAULTS = dict(name="", mood="night", camera="push", colour="ffe2a8", beat=2.6, seconds=6.0, song=None, song_start=0.0)
for stream in (sys.stdout, sys.stderr):
    stream.reconfigure(encoding="utf-8", errors="replace")


def die(msg):
    raise SystemExit("STOPPED: " + msg)


def blender():
    found = [os.environ.get("BLENDER"), shutil.which("blender"), "/Applications/Blender.app/Contents/MacOS/Blender"]
    for root in (os.environ.get("ProgramFiles"), os.environ.get("ProgramFiles(x86)")):
        if root:
            found += sorted(map(str, Path(root).glob("Blender Foundation/Blender */blender.exe")), key=lambda p: [int(n) for n in Path(p).parent.name.split()[-1].split(".") if n.isdigit()], reverse=True)
    return next((p for p in found if p and Path(p).is_file()), None)


def doctor():
    b, good = blender(), True

    def say(ok, text, fix=""):
        nonlocal good
        good &= bool(ok)
        print(("ok    " if ok else "NEED  ") + text + ("" if ok else ". " + fix))
    version = subprocess.run([b, "--version"], capture_output=True, text=True).stdout.split("\n")[0] if b else ""
    num = tuple(int(n) for n in version.split()[1].split(".")[:2]) if len(version.split()) > 1 else (0, 0)
    say(num >= (4, 2), version or "Blender", "Install Blender 4.2 or newer from blender.org, or set BLENDER to its full path")
    say(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg", "Install it from ffmpeg.org, then open a new terminal")
    say(sys.version_info >= (3, 9), "Python %d.%d" % sys.version_info[:2], "Use Python 3.9 or newer")
    try:
        import numpy, uharfbuzz  # noqa: F401,E401
        say(True, "Python packages")
    except ImportError:
        say(False, "Python packages", "Run: python gali.py setup")
    return good


def load(folder, a):
    f = folder / "gali.json"
    s = {**DEFAULTS, **(json.loads(f.read_text(encoding="utf-8")) if f.exists() else {})}
    given = {k: v for k, v in vars(a).items() if k in DEFAULTS and v is not None}
    s.update(given)
    s["name"], s["colour"] = " ".join(s["name"].split()), s["colour"].lstrip("#").lower()
    if not s["name"]:
        die("say whose name goes on the wall: --name SIMRAN")
    if len(s["name"]) > MAX_NAME:
        die("%d characters is too long. The wall holds a name or a short phrase of up to %d. This tool does not make lyric videos." % (len(s["name"]), MAX_NAME))
    if len(s["colour"]) != 6 or any(c not in "0123456789abcdef" for c in s["colour"]):
        die("--colour needs six characters, such as ffe2a8")
    if not 4 <= s["seconds"] <= 10:
        die("--seconds must be from 4 to 10")
    if s["song"]:
        s["song"] = str(Path(s["song"]).resolve())
        if not Path(s["song"]).is_file():
            die("song not found: " + s["song"])
        if "beat" not in given and ("song" in given or "song_start" in given):
            import beat
            s["beat"] = beat.best(beat.beats(s["song"], s["song_start"], s["seconds"]), hi=s["seconds"] - 1.8)
            print("the name appears at %.2f s, on a strong beat" % s["beat"])
    if not 1.1 <= s["beat"] <= s["seconds"] - 1.5:
        die("--beat must be from 1.1 to %.1f, so the window can light up first and the name can be read" % (s["seconds"] - 1.5))
    folder.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(s, indent=2, ensure_ascii=False), encoding="utf-8")
    return s


def render(folder, s, mode, frames=None):
    """Draws the frames. The same settings carry on where they stopped; new settings start clean."""
    b = blender() or die("Blender not found. Run: python gali.py doctor")
    try:
        import letters
        look = {**{k: s[k] for k in ("name", "mood", "camera", "colour", "beat", "seconds")}, "letters": letters.build(s["name"])}
    except ImportError:
        die("two Python packages are missing. Run: python gali.py setup")
    text = json.dumps(look)
    key = hashlib.sha1((text + (HERE / "scene.py").read_text(encoding="utf-8")).encode()).hexdigest()[:8]
    work = folder / "work" / ("%s-%s" % (mode, key))
    work.mkdir(parents=True, exist_ok=True)
    (work / "settings.json").write_text(text, encoding="utf-8")
    total, done, tail, check = len(frames) if frames else round(s["seconds"] * FPS), 0, [], ""
    p = subprocess.Popen([b, "-b", "--factory-startup", "--python-exit-code", "3", "-P", str(HERE / "scene.py"), "--", str(work / "settings.json"), str(work), mode]
                         + ([",".join(map(str, frames))] if frames else []), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace")
    finished = False
    for line in p.stdout:
        tail = (tail + [line.rstrip()])[-25:]
        if line.startswith("FRAME"):
            done += 1
            if done % 15 == 0:
                print("  %d frames drawn" % done, flush=True)
        elif line.startswith("CHECK"):
            check = line.strip()
        elif line.startswith("SCENE DONE"):
            finished = True
    if p.wait() or not finished:
        die("Blender stopped early. Its last words:\n" + "\n".join(tail))
    print(check)
    if "FAIL" in check:
        die("the name does not fit the safe part of the picture")
    return work, total


GLOW = "format=gbrpf32le,split[a][b];[b]curves=all='0/0 0.55/0 1/1',format=gbrpf32le,gblur=sigma={r}[g];[a][g]blend=all_mode=screen:all_opacity=0.55,format={f}"


def ff(*args):
    r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", *map(str, args)], capture_output=True, text=True)
    if r.returncode:
        die("FFmpeg failed:\n" + r.stderr[-1500:])


def still(folder, s, at):
    at = s["seconds"] - .5 if at is None else at
    if not 0 <= at < s["seconds"]:
        die("--at must be inside the video")
    f = round(at * FPS)
    work, _ = render(folder, s, "still", [f])
    out = folder / ("still-%.1fs.jpg" % at)
    ff("-i", work / ("%04d.jpg" % f), "-vf", GLOW.format(r=16, f="yuvj420p"), "-q:v", 2, out)
    print("picture: %s" % out)


def video(folder, s, mode):
    work, total = render(folder, s, mode)
    ext = "png" if mode == "final" else "jpg"
    missing = [i for i in range(total) if not (work / ("%04d.%s" % (i, ext))).exists()]
    if missing:
        die("%d frames are missing. Run the same command again" % len(missing))
    out = folder / ("gali-%s.mp4" % mode)
    ff("-framerate", FPS, "-i", work / ("%04d." + ext), "-vf", GLOW.format(r=26 if mode == "final" else 10, f="yuv420p"), "-frames:v", total, "-an",
       "-c:v", "libx264", "-crf", 16 if mode == "final" else 21, "-preset", "medium", "-movflags", "+faststart", out)
    info = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,r_frame_rate,nb_frames", "-of", "json", str(out)], capture_output=True, text=True, check=True).stdout)["streams"]
    v = info[0]
    ok = len(info) == 1 and v["r_frame_rate"] == "30/1" and int(v["nb_frames"]) == total and (mode != "final" or (v["width"], v["height"]) == (1080, 1920))
    print("CHECK file %s: %dx%d, %s frames, no sound" % ("PASS" if ok else "FAIL", v["width"], v["height"], v["nb_frames"]))
    if not ok:
        die("the video file is not what was asked for")
    print("video: %s" % out)
    if s["song"]:
        test = folder / "SOUND-CHECK-not-for-posting.mp4"
        ff("-i", out, "-ss", s["song_start"], "-t", s["seconds"], "-i", s["song"], "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-shortest", test)
        print("listen to this one: %s\nin Instagram, start the song at %.1f s" % (test, s["song_start"]))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("command", choices=("setup", "doctor", "still", "preview", "final", "beat"))
    p.add_argument("target", nargs="?")
    p.add_argument("start", nargs="?", type=float, default=0.0)
    p.add_argument("--name")
    p.add_argument("--mood", choices=("night", "sunset", "rain"))
    p.add_argument("--camera", choices=("push", "cup", "lantern"))
    p.add_argument("--colour", "--color", dest="colour")
    p.add_argument("--beat", type=float)
    p.add_argument("--seconds", type=float)
    p.add_argument("--song")
    p.add_argument("--song-start", type=float)
    p.add_argument("--at", type=float)
    a = p.parse_args()
    if a.command == "setup":
        import importlib.util
        need = [m for m in ("numpy", "uharfbuzz") if not importlib.util.find_spec(m)]
        if need:
            LIBS.mkdir(parents=True, exist_ok=True)
            subprocess.run([sys.executable, "-m", "pip", "install", "--quiet", "--disable-pip-version-check", "--no-cache-dir", "--target", str(LIBS), *need], check=True)
            print("installed %s in %s" % (", ".join(need), LIBS))
        raise SystemExit(0 if subprocess.run([sys.executable, __file__, "doctor"]).returncode == 0 else 1)
    if a.command == "doctor":
        raise SystemExit(0 if doctor() else 1)
    if not a.target:
        die("this command needs a %s" % ("song" if a.command == "beat" else "folder, such as my-gali"))
    if a.command == "beat":
        import beat
        found = beat.beats(a.target, a.start, a.seconds or 6)
        for t, k in found:
            print("%5.2f s  %s" % (t, "#" * round(k * 20)))
        print("suggested: --beat %.2f" % beat.best(found))
        return
    folder = Path(a.target).resolve()
    s = load(folder, a)
    still(folder, s, a.at) if a.command == "still" else video(folder, s, a.command)


if __name__ == "__main__":
    main()
