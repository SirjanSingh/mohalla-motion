"""Check a short video and build a visual cue review sheet. Requires Pillow and FFmpeg."""
import argparse
import json
import math
import subprocess
from fractions import Fraction
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageStat


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("--cues", type=Path, help="UTF-8 lines of seconds followed by words")
    parser.add_argument("--sheet", type=Path, required=True, help="New .jpg or .png file")
    parser.add_argument("--size", default="1080x1920")
    parser.add_argument("--fps", type=Fraction, default=Fraction(30))
    parser.add_argument("--allow-audio", action="store_true")
    args = parser.parse_args()
    if args.sheet.exists() or args.sheet.suffix.lower() not in (".jpg", ".png"):
        parser.error("Choose an unused .jpg or .png output path")
    probe = subprocess.check_output(["ffprobe", "-v", "error", "-show_streams",
                                     "-of", "json", str(args.video.resolve())])
    streams = json.loads(probe)["streams"]
    videos = [s for s in streams if s["codec_type"] == "video"]
    if len(videos) != 1:
        parser.error("Expected one video stream")
    v = videos[0]
    fps = Fraction(v["avg_frame_rate"])
    count = int(v["nb_frames"]) if v.get("nb_frames","").isdigit() else round(float(v["duration"]) * float(fps))
    duration = count / float(fps)
    audio = sum(s["codec_type"] == "audio" for s in streams)
    errors = []
    if "{}x{}".format(v["width"], v["height"]) != args.size:
        errors.append(f"Expected {args.size}")
    if fps != args.fps or Fraction(v["r_frame_rate"]) != args.fps:
        errors.append(f"Expected {args.fps} fps")
    if audio and not args.allow_audio:
        errors.append("Remove all audio streams")
    starts = []
    if args.cues:
        for i, line in enumerate(args.cues.read_text(encoding="utf-8-sig").splitlines(), 1):
            if not line.strip():
                continue
            parts = line.split(maxsplit=1)
            try:
                t = float(parts[0])
            except ValueError:
                parser.error(f"Invalid seconds on cue line {i}")
            if len(parts) != 2 or not 0 <= t < duration or (starts and t <= starts[-1]):
                parser.error(f"Check text, order and time on cue line {i}")
            starts.append(t)
        if not starts:
            parser.error("Empty cue file")
    else:
        starts = [duration*i/12 for i in range(12)]
    frames = [0, count-1] + [min(count-1, round((a+b)*float(fps)/2))
                            for a,b in zip(starts, starts[1:]+[duration])]
    unique = sorted(set(frames))
    select = "+".join(f"eq(n\\,{i})" for i in unique)
    w,h = 180,round(180*v["height"]/v["width"])
    raw = subprocess.check_output(["ffmpeg","-v","error","-i",str(args.video.resolve()),
          "-an","-vf",f"select={select},scale={w}:{h}","-fps_mode","passthrough",
          "-pix_fmt","rgb24","-f","rawvideo","pipe:1"])
    size = w*h*3
    if len(raw) != size*len(unique):
        parser.error("Decoded frame count differs from metadata. Inspect the stream")
    images = {n:Image.frombytes("RGB",(w,h),raw[i*size:(i+1)*size]) for i,n in enumerate(unique)}
    sheet = Image.new("RGB",(w*5,(h+24)*math.ceil(len(frames)/5)),"#161524")
    pen = ImageDraw.Draw(sheet)
    for i,n in enumerate(frames):
        x,y = i%5*w, i//5*(h+24)
        sheet.paste(images[n],(x,y))
        label = ("FIRST","LAST")[i] if i<2 else f"Cue {i-1}"
        pen.text((x+6,y+h+4),f"{label}  {n/float(fps):.2f}s",fill="white")
    with args.sheet.open("xb") as output:
        sheet.save(output,format="PNG" if args.sheet.suffix.lower()==".png" else "JPEG",quality=93)
    diff = ImageStat.Stat(ImageChops.difference(images[0],images[count-1])).mean
    print(f"{v['width']}x{v['height']} {fps} fps, {count} frames, {duration:.3f}s, {audio} audio streams")
    print(f"{len(starts)} midpoints. Mean thumbnail difference across seam {sum(diff)/3:.2f}/255.")
    print("Review timing, legibility and loop motion manually.")
    if errors:
        raise SystemExit(" / ".join(errors))


if __name__ == "__main__":
    main()
