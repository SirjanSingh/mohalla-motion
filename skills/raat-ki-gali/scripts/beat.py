"""Finds strong beats in a song: beat.py SONG [START] [LENGTH]. Needs FFmpeg and numpy."""
import subprocess
import sys

import numpy as np

SR, HOP, N = 22050, 256, 1024


def beats(song, start=0.0, length=6.0):
    """Seconds from START of clear hits, with strength 0 to 1."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(start), "-t", str(length), "-i", str(song), "-vn", "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
                         capture_output=True, check=True, stdin=subprocess.DEVNULL).stdout
    x = np.frombuffer(raw, "<i2").astype("f") / 32768
    if len(x) < SR:
        raise SystemExit("That part of the song is shorter than one second.")
    x = np.concatenate([np.zeros(N, "f"), x])
    f = np.lib.stride_tricks.sliding_window_view(x, N)[::HOP] * np.hanning(N)
    s = np.log1p(60 * np.abs(np.fft.rfft(f, axis=1)))
    rise = np.maximum(0, s[1:] - s[:-1]).sum(1)
    rise = np.maximum(0, rise - np.convolve(rise, np.ones(43) / 43, "same"))
    rise /= rise.max() or 1
    out = []
    for i in range(len(rise)):
        a, b = max(0, i - 12), i + 13
        if rise[i] > .25 and rise[i] == rise[a:b].max():
            out.append((round(max(0, ((i + 1) * HOP + N / 2 - N) / SR), 2), round(float(rise[i]), 2)))
    return out


def best(found, lo=1.2, hi=3.6):
    """The first big beat that leaves time for the window to light up before it."""
    ok = [b for b in found if lo <= b[0] <= hi]
    big = [b for b in ok if b[1] >= .6]
    return (big or sorted(ok, key=lambda b: -b[1]) or [(2.6, 0)])[0][0]


if __name__ == "__main__":
    a = sys.argv
    r = beats(a[1], float(a[2]) if len(a) > 2 else 0, float(a[3]) if len(a) > 3 else 6)
    for t, k in r:
        print("%5.2f s  %s" % (t, "#" * round(k * 20)))
    print("suggested: %.2f" % best(r))
