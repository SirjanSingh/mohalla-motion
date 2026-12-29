"""Makes the two files people upload in a chat: python chat/pack.py [another folder to copy them to]"""
import shutil, sys, zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent / "skills/song-to-reel"
FONTS = HERE.parent / "skills/mohalla-motion/fonts"
read = lambda p: p.read_text(encoding="utf-8")

one = HERE / "song-to-reel.txt"
one.write_text(read(SKILL / "references/chat.md") + "\n#### code_reel.py\n````python\n" + read(SKILL / "scripts/code_reel.py") + "````\n", encoding="utf-8", newline="\n")
pack = HERE / "song-to-reel.zip"
with zipfile.ZipFile(pack, "w", zipfile.ZIP_DEFLATED) as z:
    files = [(p, p.relative_to(SKILL)) for p in sorted(SKILL.rglob("*")) if p.is_file() and "__pycache__" not in p.parts]
    for p, name in files + [(FONTS / n, "scripts/" + n) for n in ("Baloo2.ttf", "OFL.txt")]:
        z.writestr(zipfile.ZipInfo("song-to-reel/" + Path(name).as_posix(), (2026, 1, 1, 0, 0, 0)), p.read_bytes(), zipfile.ZIP_DEFLATED)
for p in (one, pack):
    print(p.name, p.stat().st_size // 1024, "KB")
    if len(sys.argv) > 1:
        shutil.copy(p, sys.argv[1])
