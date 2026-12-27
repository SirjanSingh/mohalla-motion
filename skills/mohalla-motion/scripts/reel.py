"""Makes a song video with a story: several 3D shots that change on the beat.

  python reel.py new     FOLDER --song song.mp3 --song-start 42 --seconds 15 --shots 5    plans the cuts and writes a film.py to fill in
  python reel.py sheet   FOLDER              three pictures of every shot, to check and show
  python reel.py still   FOLDER --at 4.2     one bigger picture
  python reel.py preview FOLDER              small, fast video
  python reel.py final   FOLDER              1080 x 1920, 30 fps, silent
  python reel.py example FOLDER              the example film, ready to look at and learn from

Add --words FILE to any of them: a text file, one line each, with or without times such as [0:42.5]. They may be the song's words or your own.
Add --style voxel to build everything from small cubes, or --style smooth to go back.
FOLDER/film.json keeps the settings and FOLDER/film.py is the film. Needs Blender and a graphics card."""
import argparse
import json
import shutil
from pathlib import Path

import gali
from gali import FPS, GLOW, HERE, die, ff

START = '''"""%s"""
from movie import *

# One function for each shot, in order. What each part can do is written in movie.py. examples/last_train.py is a whole film.
'''
BLANK = '''

@shot("night")                                      # shot %d: %.2f to %.2f s
def shot_%d(s):
    ground("2a3350")
    who = person(0, 0, top="d8433c")

    def move(t, u):
        who.look(15 * u)
        return glide(u, (0, -6, 1.5), (0, 0, 1.1), (0, -4.5, 1.4), (0, 0, 1.2))
    return move
'''


def cut(s, shots):
    """Start of every shot: evenly spread, each moved to the strongest beat close by."""
    gap, hits, out = s["seconds"] / shots, [], [0.0]
    if s["song"]:
        import beat
        hits = beat.beats(s["song"], s["song_start"], s["seconds"])
    for i in range(1, shots):
        want = i * gap
        near = [(k - abs(t - want) / gap, t) for t, k in hits if abs(t - want) < gap * .3 and t - out[-1] > gap * .65]
        out.append(round(round((max(near)[1] if near else want) * FPS) / FPS, 4))
    return out


def load(folder, a):
    f = folder / "film.json"
    fresh = a.command in ("new", "example")
    if not fresh and not f.exists():
        die("there is no film in %s. Start with: python reel.py new %s" % (folder, a.target))
    if fresh and (folder / "film.py").exists():
        die("there is already a film in %s. Use another folder" % folder)
    s = {"song": None, "song_start": 0.0, "seconds": 15.0, "colour": "fff0c8", "cuts": None, "words": False, "style": "smooth", **({} if fresh else json.loads(f.read_text(encoding="utf-8")))}
    given = {k: v for k, v in vars(a).items() if k in ("song", "song_start", "seconds", "colour", "style") and v is not None}
    s.update(given)
    s["colour"] = s["colour"].lstrip("#").lower()
    if len(s["colour"]) != 6 or any(c not in "0123456789abcdef" for c in s["colour"]):
        die("--colour needs six characters, such as ffe2a8")
    if not 4 <= s["seconds"] <= 60:
        die("--seconds must be from 4 to 60. 10 to 20 works best for a Reel")
    if s["song"]:
        s["song"] = str(Path(s["song"]).resolve())
        if not Path(s["song"]).is_file():
            die("song not found: " + s["song"])
    shots = a.shots or (len(s["cuts"]) if s["cuts"] else max(3, round(s["seconds"] / 3)))
    if not 1 <= shots <= 20 or s["seconds"] / shots < 1:
        die("every shot needs at least one second. Ask for fewer --shots")
    if s["cuts"] is None or a.shots or {"song", "song_start", "seconds"} & set(given):
        s["cuts"] = cut(s, shots)
    c = s["cuts"]
    if c[0] != 0 or any(b - x < .5 for x, b in zip(c, c[1:] + [s["seconds"]])):
        die("the cuts in film.json must start at 0 and be at least half a second apart")
    folder.mkdir(parents=True, exist_ok=True)
    s["words"] = bool(a.words or s["words"])
    cards = gali.cards(folder, dict(s), Path(a.words).resolve() if a.words else None) if s["words"] else []
    f.write_text(json.dumps(s, indent=2, ensure_ascii=False), encoding="utf-8")
    return {**s, "cards": cards, "beat": 0, "lyrics": True, "film": folder / "film.py"}


def sheet(folder, s):
    ends, picks = s["cuts"][1:] + [s["seconds"]], []
    for a, b in zip(s["cuts"], ends):
        picks += [min(round(s["seconds"] * FPS) - 1, round((a + (b - a) * k) * FPS)) for k in (.08, .5, .92)]
    work, _ = gali.render(folder, s, "sheet", picks)
    (work / "sheet.txt").write_text("".join("file '%04d.jpg'\n" % f for f in picks), encoding="utf-8")
    out = folder / "all-shots.jpg"
    across = 6 if len(picks) > 9 else 3
    ff("-f", "concat", "-safe", 0, "-i", work / "sheet.txt", "-vf", GLOW.format(r=16, f="yuvj420p") + ",scale=360:-2,tile=%dx%d:padding=6" % (across, -(-len(picks) // across)), "-frames:v", 1, "-q:v", 3, out)
    print("three pictures of each of the %d shots, left to right: %s" % (len(s["cuts"]), out))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("command", choices=("new", "example", "sheet", "still", "preview", "final"))
    p.add_argument("target", help="the folder of this film")
    p.add_argument("--song")
    p.add_argument("--song-start", type=float)
    p.add_argument("--seconds", type=float)
    p.add_argument("--shots", type=int)
    p.add_argument("--words", "--lyrics", dest="words")
    p.add_argument("--colour", "--color", dest="colour")
    p.add_argument("--style", choices=("smooth", "voxel"))
    p.add_argument("--at", type=float)
    a = p.parse_args()
    if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
        die("FFmpeg is missing. Install it from ffmpeg.org, close this app, open it again and run the same command")
    if not gali.blender():
        die("a song video with a story needs Blender, from blender.org. Without it you can still put a name or lyrics on the wall with gali.py")
    if not gali.graphics():
        print("no graphics card found, so this will be very slow. gali.py can make a name or lyrics video without one")
    folder = Path(a.target).resolve()
    if a.command == "example":
        a.colour = a.colour or "ffd34d"
        a.shots, a.seconds, a.words = 5, a.seconds or 15.0, a.words or str(HERE.parent / "examples" / "last_train.txt")
    s = load(folder, a)
    if a.command == "example":
        shutil.copy(HERE.parent / "examples" / "last_train.py", folder / "film.py")
    if a.command == "new":
        ends = s["cuts"][1:] + [s["seconds"]]
        (folder / "film.py").write_text(START % folder.name + "".join(BLANK % (i + 1, x, y, i + 1) for i, (x, y) in enumerate(zip(s["cuts"], ends))), encoding="utf-8")
    if a.command in ("new", "example"):
        print("shots start at: %s\nthe film to write: %s\nthen: python reel.py sheet %s" % (", ".join("%.2f" % c for c in s["cuts"]), folder / "film.py", a.target))
    elif a.command == "sheet":
        sheet(folder, s)
    elif a.command == "still":
        gali.still(folder, s, a.at)
    else:
        gali.video(folder, s, a.command)


if __name__ == "__main__":
    main()
