"""Put a name, or the lyrics of a song, on a wall in a 3D gali.

  python gali.py setup                        once: installs three small Python packages into ~/.mohalla-motion
  python gali.py doctor                       checks Blender, FFmpeg and Python
  python gali.py still   FOLDER --name SIMRAN one picture to approve (add --at 2.8 for another second)
  python gali.py preview FOLDER               small, fast video
  python gali.py final   FOLDER               1080 x 1920, 30 fps, silent
  python gali.py beat    SONG [START]         lists strong beats after START seconds

FOLDER keeps your settings in gali.json, so next time you only pass what changes:
  --name TEXT        a name or a short phrase, up to 24 characters, English or Hindi
  --lyrics FILE      instead of a name: a text file, one line of the song per line. The wall shows them one by one.
                     Lines may start with their time in the song, [0:42.5]. Without times they are spread out evenly.
                     The times used are saved in FOLDER/lyrics-timed.txt. Edit that file to move one line.
  --mood             night, sunset, rain
  --camera           push, cup, lantern
  --colour ffe2a8    colour of the letters
  --beat 2.6         the second when the name appears
  --seconds 6        length, 4 to 10 for a name, up to 180 for lyrics
  --draw blender     blender or code. Without this, code is used when there is no graphics card or no Blender
  --song FILE --song-start 0     finds the beat for you, and adds a sound check copy
"""
import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
HOME = Path(os.environ.get("MOHALLA_MOTION_HOME") or Path.home() / ".mohalla-motion")
LIBS = HOME / ("py%d%d" % sys.version_info[:2])
sys.path.insert(0, str(LIBS))
FPS, MAX_NAME, MAX_SONG = 30, 24, 180
TIME = re.compile(r"\s*\[(?:(\d+):)?(\d+(?:\.\d+)?)\]")
DEFAULTS = dict(name="", mood="night", camera="push", colour="ffe2a8", beat=2.6, seconds=None, lyrics=False, draw=None, song=None, song_start=0.0)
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


def graphics():
    """The name of a graphics card fast enough for Blender, or None. Graphics built into the processor do not count."""
    if sys.platform == "darwin":
        return "Apple graphics" if platform.machine() == "arm64" else None
    ask = ["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_VideoController).Name"] if os.name == "nt" else ["lspci"]
    try:
        found = subprocess.run(ask, capture_output=True, text=True, errors="replace", timeout=30).stdout.splitlines()
    except (OSError, subprocess.TimeoutExpired):
        found = []
    if os.name == "nt" and not any(l.strip() for l in found):                # some AI apps may not ask Windows that way, so read its list of drivers
        import winreg
        for i in range(8):
            try:
                with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}\%04d" % i) as k:
                    found.append(winreg.QueryValueEx(k, "DriverDesc")[0])
            except OSError:
                pass
    return next((l.strip() for l in found if re.search(r"NVIDIA|GeForce|Quadro|Radeon (RX|Pro)|Arc(\(TM\))? [AB]\d", l, re.I)), None)


def doctor():
    b, good, card = blender(), True, graphics()

    def say(ok, text, fix=""):
        nonlocal good
        good &= bool(ok)
        print(("ok    " if ok else "NEED  ") + text + ("" if ok else ". " + fix))
    version = subprocess.run([b, "--version"], capture_output=True, text=True).stdout.split("\n")[0] if b else ""
    num = tuple(int(n) for n in version.split()[1].split(".")[:2]) if len(version.split()) > 1 else (0, 0)
    print("ok    " + (card or "No graphics card. Names and lyrics are made with code, so they need no Blender. A song video with a story does need Blender and a graphics card"))
    if card:
        say(num >= (4, 2), version or "Blender", "Install Blender 4.2 or newer from blender.org, or set BLENDER to its full path")
    say(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg", "Install it from ffmpeg.org, then open a new terminal")
    say(sys.version_info >= (3, 9), "Python %d.%d" % sys.version_info[:2], "Use Python 3.9 or newer")
    try:
        import numpy, PIL, uharfbuzz  # noqa: F401,E401
        say(True, "Python packages")
    except PermissionError:
        say(False, "Python packages", "They are there, but this app may not read %s. Allow that folder" % LIBS)
    except ImportError:
        say(False, "Python packages", "Run: python gali.py setup")
    return good


def read_lyrics(path):
    """[(second in the song or None, words)]. Knows plain text and .lrc files. A time with no words empties the wall."""
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        die("cannot read %s. It must be a text file saved as UTF-8" % path)
    timed, plain = [], []
    for line in text.splitlines():
        times = []
        while (m := TIME.match(line)):
            times.append(int(m[1] or 0) * 60 + float(m[2]))
            line = line[m.end():]
        words = " ".join(line.split())
        if times:
            timed += [(t, words) for t in times]
        elif words and not re.fullmatch(r"\[.*\]", words):                    # [Chorus] and [ar: ...] are not sung
            plain.append((None, words))
    if timed and plain:
        die("some lines have a time and some do not. Add one to: " + plain[0][1])
    if not any(w for _, w in timed + plain):
        die("there are no words in %s" % path)
    return sorted(timed, key=lambda x: x[0]) or plain


def spread(lines, s):
    """Times for lines that have none: evenly spaced, each moved to a strong beat close by. A guess, not the singing."""
    hits = []
    if s["song"]:
        import beat
        hits = [t for t, k in beat.beats(s["song"], s["song_start"], s["seconds"]) if k >= .35]
    gap, out = (s["seconds"] - 1.6) / len(lines), []
    for i, (_, words) in enumerate(lines):
        t = 1.6 + i * gap
        near = min(hits, key=lambda h: abs(h - t), default=t)
        out.append((s["song_start"] + (near if abs(near - t) <= gap * .3 else t), words))
    return out


def cards(folder, s, source):
    """What the wall says and when, counted from the start of the video."""
    kept = folder / "lyrics-timed.txt"
    lines, start = read_lyrics(source or kept), s["song_start"]
    if s["seconds"] is None:
        s["seconds"] = float(min(MAX_SONG, max(4, round(lines[-1][0] - start + 3, 1) if lines[0][0] is not None else 1.6 + 2.5 * len(lines))))
    if lines[0][0] is None:
        lines = spread(lines, s)
        print("the lines have no times, so they are spread out evenly. Move them in %s" % kept)
    if source:
        kept.write_text("".join("[%d:%05.2f] %s\n" % (*divmod(round(t, 2), 60), w) for t, w in lines), encoding="utf-8")
    inside = [(t - start, w) for t, w in lines if 0 <= t - start <= s["seconds"] - 1]
    if len(inside) < len(lines):
        print("%d of %d lines fall outside this part of the song and are left out" % (len(lines) - len(inside), len(lines)))
    import letters
    out = []
    for (t, words), (end, _) in zip(inside, inside[1:] + [(s["seconds"] + 9, "")]):
        if words and end - t < .5:
            die("this line is on the wall for only %.2f seconds. Join it with the next one: %s" % (end - t, words))
        if words:
            out.append({"at": t, "until": end, "letters": letters.build_line(words)})
    if not out:
        die("no line falls inside this part of the song. Check --song-start and the times")
    return out


def load(folder, a):
    f = folder / "gali.json"
    s = {**DEFAULTS, **(json.loads(f.read_text(encoding="utf-8")) if f.exists() else {})}
    given = {k: v for k, v in vars(a).items() if k in DEFAULTS and v is not None}
    if "name" in given or "lyrics" in given:             # changing between a name and lyrics starts the length again
        if "name" in given and "lyrics" in given:
            die("use --name or --lyrics, not both")
        if ("lyrics" in given) or s["lyrics"]:
            s["seconds"] = None
        s["lyrics"] = False
    s.update(given)
    source = Path(a.lyrics).resolve() if a.lyrics else None
    s["lyrics"] = bool(s["lyrics"])
    s["name"], s["colour"] = " ".join(s["name"].split()), s["colour"].lstrip("#").lower()
    if not s["lyrics"]:
        s["seconds"] = 6.0 if s["seconds"] is None else s["seconds"]
        if not s["name"]:
            die("say what goes on the wall: --name SIMRAN, or --lyrics FILE")
        if len(s["name"]) > MAX_NAME:
            die("%d characters is too long for a name, which can have %d. For more words, put them in a text file and use --lyrics" % (len(s["name"]), MAX_NAME))
    elif a.beat is not None:
        die("with lyrics, every line has its own time. Change it in %s" % (folder / "lyrics-timed.txt"))
    if len(s["colour"]) != 6 or any(c not in "0123456789abcdef" for c in s["colour"]):
        die("--colour needs six characters, such as ffe2a8")
    longest = MAX_SONG if s["lyrics"] else 10
    if s["seconds"] is not None and not 4 <= s["seconds"] <= longest:
        die("--seconds must be from 4 to %d" % longest)
    if s["song"]:
        s["song"] = str(Path(s["song"]).resolve())
        if not Path(s["song"]).is_file():
            die("song not found: " + s["song"])
        if not s["lyrics"] and "beat" not in given and ("song" in given or "song_start" in given):
            import beat
            s["beat"] = beat.best(beat.beats(s["song"], s["song_start"], s["seconds"]), hi=s["seconds"] - 1.8)
            print("the name appears at %.2f s, on a strong beat" % s["beat"])
    if not s["lyrics"] and not 1.1 <= s["beat"] <= s["seconds"] - 1.5:
        die("--beat must be from 1.1 to %.1f, so the window can light up first and the name can be read" % (s["seconds"] - 1.5))
    folder.mkdir(parents=True, exist_ok=True)
    wall = None
    if s["lyrics"]:
        try:
            wall = cards(folder, s, source)
        except ImportError:
            die("the Python packages are missing. Run: python gali.py setup")
        s["beat"] = wall[0]["at"]
    f.write_text(json.dumps(s, indent=2, ensure_ascii=False), encoding="utf-8")
    if wall:
        s["cards"] = wall
    return s


def by_code(s):
    """True when the video is made by flat.py, False when Blender makes it."""
    if "by_code" not in s:
        s["by_code"] = s["draw"] == "code" or (s["draw"] is None and not (blender() and graphics()))
        print("made with %s" % ("code, no graphics card needed" if s["by_code"] else "Blender"))
    return s["by_code"]


def keeps_png(s, mode):
    return mode == "final" and not s["lyrics"] and not by_code(s)


def render(folder, s, mode, frames=None):
    """Draws the frames. The same settings carry on where they stopped; new settings start clean."""
    film = s.get("film")                                 # a song video from reel.py: its own scene file, always Blender
    code = False if film else by_code(s)
    b = None if code else blender() or die("Blender not found. Run: python gali.py doctor")
    try:
        import letters
        if film:
            look = {k: s[k] for k in ("colour", "beat", "seconds", "cuts", "cards", "style")}
        else:
            look = {k: s[k] for k in ("name", "mood", "camera", "colour", "beat", "seconds")}
            look.update({"cards": s["cards"]} if s["lyrics"] else {"letters": letters.build(s["name"])})
    except ImportError:
        die("the Python packages are missing. Run: python gali.py setup")
    text = json.dumps(look)
    key = hashlib.sha1((text + "".join((HERE / n).read_text(encoding="utf-8") for n in ([film, "movie.py", "stage.py", "voxel.py"] if film else ["flat.py"] if code else ["scene.py", "stage.py"]))).encode()).hexdigest()[:8]
    work = folder / "work" / ("%s-%s" % (mode, key))
    work.mkdir(parents=True, exist_ok=True)
    (work / "settings.json").write_text(text, encoding="utf-8")
    total, done, tail, checks = len(frames) if frames else round(s["seconds"] * FPS), 0, [], []
    left = total - sum(1 for _ in work.glob("[0-9]*.[jp][pn]g"))
    need, free = left * (3.5 if keeps_png(s, mode) else 1.2 if mode == "final" else .3) / 1024, shutil.disk_usage(work).free / 1024**3
    if need + .5 > free:
        die("this needs about %.1f GB of free disk space and there is %.1f GB" % (need + .5, free))
    start = ["--python-expr", "import sys, runpy; sys.path.insert(0, %r); runpy.run_path(%r); import movie; movie.play()" % (str(HERE), str(film))] if film else ["-P", str(HERE / "scene.py")]
    p = None if code else subprocess.Popen([b, "-b", "--factory-startup", "--python-exit-code", "3", *start, "--", str(work / "settings.json"), str(work), mode]
                         + ([",".join(map(str, frames))] if frames else []), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace")
    finished = False
    if code:
        import flat
    for line in flat.run(look, work, mode, frames) if code else p.stdout:
        tail = (tail + [line.rstrip()])[-25:]
        if line.startswith("FRAME"):
            done += 1
            if done % 15 == 0:
                print("  %d frames drawn" % done, flush=True)
        elif line.startswith("CHECK"):
            checks.append(line.strip())
        elif line.startswith("SCENE DONE"):
            finished = True
    if not code and (p.wait() or not finished):
        die("Blender stopped early. Its last words:\n" + "\n".join(tail))
    if film and not s["cards"]:
        return work, total
    bad = [c for c in checks if "FAIL" in c]
    print("\n".join(bad or checks[:1]) if len(checks) < 2 or bad else "CHECK all %d lines PASS" % len(checks))
    if bad or not checks:
        die("the words do not fit the safe part of the picture" + (". Move words(...) in that shot, or take it out so they float in front of the camera" if film else ". If it is line 1, the camera is still moving: use --camera push, or start the song a little earlier" if s["lyrics"] else ""))
    return work, total


GLOW = "format=gbrpf32le,split[a][b];[b]curves=all='0/0 0.55/0 1/1',format=gbrpf32le,gblur=sigma={r}[g];[a][g]blend=all_mode=screen:all_opacity=0.55,format={f}"


def ff(*args):
    r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", *map(str, args)], capture_output=True, text=True)
    if r.returncode:
        die("FFmpeg failed:\n" + r.stderr[-1500:])


def sheet(folder, s):
    """One picture of every line, to read before making the video."""
    last = round(s["seconds"] * FPS) - 1
    picks = [min(last, int((min(c["until"], s["seconds"]) - .25) * FPS)) for c in s["cards"]]
    work, _ = render(folder, s, "still", picks)
    (work / "sheet.txt").write_text("".join("file '%04d.jpg'\n" % f for f in picks), encoding="utf-8")
    out, across = folder / "all-lines.jpg", min(4, len(picks))
    ff("-f", "concat", "-safe", 0, "-i", work / "sheet.txt", "-vf", GLOW.format(r=16, f="yuvj420p") + ",scale=360:-2,tile=%dx%d" % (across, -(-len(picks) // across)), "-frames:v", 1, "-q:v", 3, out)
    print("picture of all %d lines: %s" % (len(picks), out))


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
    ext = "png" if keeps_png(s, mode) else "jpg"
    missing = [i for i in range(total) if not (work / ("%04d.%s" % (i, ext))).exists()]
    if missing:
        die("%d frames are missing. Run the same command again" % len(missing))
    out = folder / ("%s-%s.mp4" % ("reel" if s.get("film") else "gali", mode))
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
    p.add_argument("--lyrics")
    p.add_argument("--mood", choices=("night", "sunset", "rain"))
    p.add_argument("--camera", choices=("push", "cup", "lantern"))
    p.add_argument("--colour", "--color", dest="colour")
    p.add_argument("--beat", type=float)
    p.add_argument("--seconds", type=float)
    p.add_argument("--draw", choices=("blender", "code"))
    p.add_argument("--song")
    p.add_argument("--song-start", type=float)
    p.add_argument("--at", type=float)
    a = p.parse_args()
    if a.command == "setup":
        import importlib.util
        need = [pip for m, pip in (("numpy", "numpy"), ("PIL", "pillow"), ("uharfbuzz", "uharfbuzz")) if not importlib.util.find_spec(m)]
        if need:
            LIBS.mkdir(parents=True, exist_ok=True)
            subprocess.run([sys.executable, "-m", "pip", "install", "--quiet", "--disable-pip-version-check", "--no-cache-dir", "--target", str(LIBS), *need], check=True)
            print("installed %s in %s" % (", ".join(need), LIBS))
        raise SystemExit(0 if subprocess.run([sys.executable, __file__, "doctor"]).returncode == 0 else 1)
    if a.command == "doctor":
        raise SystemExit(0 if doctor() else 1)
    if not a.target:
        die("this command needs a %s" % ("song" if a.command == "beat" else "folder, such as my-gali"))
    if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
        die("FFmpeg is missing, and it makes the pictures and the video. Install it from ffmpeg.org, close this app, open it again and run the same command")
    if a.command == "beat":
        import beat
        found = beat.beats(a.target, a.start, a.seconds or 6)
        for t, k in found:
            print("%5.2f s  %s" % (t, "#" * round(k * 20)))
        print("suggested: --beat %.2f" % beat.best(found))
        return
    folder = Path(a.target).resolve()
    s = load(folder, a)
    if a.command != "still":
        video(folder, s, a.command)
    elif s["lyrics"] and a.at is None:
        sheet(folder, s)
    else:
        still(folder, s, a.at)


if __name__ == "__main__":
    main()
