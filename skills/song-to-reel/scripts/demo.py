"""Render an original, silent two-dimensional practice loop with Pillow and FFmpeg."""
import math
import random
import shutil
import subprocess
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
TAU = 2*math.pi
sin, cos = math.sin, math.cos
CUES = [(0, "DRIFT"), (2, "TURN"), (4, "RETURN")]
FONT = ImageFont.load_default(size=85)


def sky():
    image = Image.new("RGB", (W,H))
    draw = ImageDraw.Draw(image)
    stops = [(0,(12,19,51)), (690,(94,75,148)), (1170,(255,155,111)),
             (1171,(61,88,135)), (1919,(9,18,48))]
    for (a,c),(b,d) in zip(stops,stops[1:]):
        for y in range(a,b+1):
            draw.line((0,y,W,y),tuple(round(x+(z-x)*(y-a)/(b-a)) for x,z in zip(c,d)))
    return image


def frame(base, i):
    im = base.copy()
    pen = ImageDraw.Draw(im)
    rng = random.Random(11)
    t = TAU*i/180
    for j in range(155):
        x,y = rng.randrange(W), rng.randrange(900)
        r = 1.8 + 1.6*sin(t*2+j)
        pen.ellipse((x-r,y-r,x+r,y+r),fill="#ffead0")
    mx,my = 695+65*cos(t), 489+45*sin(t)
    for r in range(292,160,-4):
        ImageDraw.Draw(im,"RGBA").ellipse((mx-r,my-r,mx+r,my+r), fill=(255,207,139,4))
    pen.ellipse((mx-160,my-160,mx+160,my+160),fill="#ffdfac")
    for layer in range(3):
        points=[(x,1040+layer*58+74*sin(x*.008+layer+.28*sin(t))+32*cos(x*.021+layer))
                for x in range(0,W+8,8)]
        pen.polygon(points+[(W,1171),(0,1171)],fill=["#ad6780","#704b74","#393763"][layer])
    for j in range(245):
        y=rng.randrange(1172,H)
        x=(rng.randrange(W)+46*sin(t+j))%W
        pen.line((x,y,x+rng.randrange(12,115),y),fill="#67789c" if j%4 else "#343959",width=3)
    for j in range(110):
        x=mx+140*sin(31*j+t)+46*cos(j*11+2*t)
        y=1178+5*j+5*sin(t*3+j)
        pen.line((x,y,x+48+36*cos(t*2+j),y),fill="#efa583",width=5)
    x,y=514+156*sin(t),1294+21*sin(3*t)
    pen.polygon([(x-334,y),(x+325,y),(x+202,y+111),(x-223,y+111)],fill="#221c40")
    pen.line((x-330,y,x+325,y),fill="#ffc977",width=11)
    pen.line((x-122,y,x-122,y-646),fill="#362442",width=15)
    tip=x-125+26*sin(t*3)
    pen.polygon([(x-122,y-646),(tip+145,y-609),(x-122,y-570)],fill="#ff6656")
    pen.polygon([(x-148,y-492),(x-317,y-43),(x-148,y-43)],fill="#ffd697")
    # The fabric and the glyphs share a local coordinate system and wind displacement.
    sail=Image.new("RGBA",(438,590))
    brush=ImageDraw.Draw(sail)
    brush.polygon([(0,0),(438,590),(0,590)],fill="#ff735e")
    brush.line((8,579,413,579),fill="#ffd487",width=6)
    letters=Image.new("RGBA",sail.size)
    brush=ImageDraw.Draw(letters)
    word=CUES[i//60][1]
    for k,letter in enumerate(word):
        offset=min(1,max(0,(i%60-k*1.25)/6))
        if i%60>49:
            offset=min(offset,(59-i%60)/10)
        brush.text((36+k*54,512+26*(1-offset)),letter,font=FONT,anchor="mm",
                   fill=(40,25,66,int(255*offset)))
    sail.alpha_composite(letters)
    for row in range(0,590,4):
        dx=17*sin(2*t+row*.011)*sin(math.pi*row/590)
        strip=sail.crop((0,row,438,row+4))
        im.paste(strip,(round(x-99+dx),round(y-625+row)),strip)
    for j in range(5):
        wave=[(a,1396+114*j+17*sin(a*.013+t*2+j)+11*sin(a*.021-t))
              for a in range(0,W+8,8)]
        pen.polygon(wave+[(W,H),(0,H)],fill=["#334e7c","#273c68","#202f59","#17264a","#101c39"][j])
        pen.line(wave,fill="#587597",width=4)
    return im


def main():
    if not shutil.which("ffmpeg"):
        sys.exit("Install FFmpeg and put ffmpeg on PATH.")
    out=Path(sys.argv[1] if len(sys.argv)>1 else "demo-output")
    out.mkdir(parents=True,exist_ok=False)
    (out/"cues.txt").write_text("\n".join(f"{start} {word}" for start,word in CUES),encoding="utf-8")
    base=sky()
    cmd=["ffmpeg","-v","error","-n","-f","rawvideo","-pix_fmt","rgb24","-s","1080x1920",
         "-r","30","-i","-","-an","-c:v","libx264","-preset","veryfast","-crf","17",
         "-pix_fmt","yuv420p","-movflags","+faststart",str(out/"demo.mp4")]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        for i in range(180):
            proc.stdin.write(frame(base,i).tobytes())
    if proc.returncode:
        sys.exit(proc.returncode)
    print(out/"demo.mp4")


if __name__=="__main__":
    main()
