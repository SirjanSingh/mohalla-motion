"""Song videos without Blender. A browser draws the film in cubes and saves the MP4. Needs only Python and Chrome or Edge.

  python web.py new   FOLDER    makes FOLDER with story.js (the film) and reel.json (words, song, colours)
  python web.py sheet FOLDER    FOLDER/all-shots.jpg: three pictures of every shot
  python web.py final FOLDER    FOLDER/reel.mp4: 1080 x 1920, 30 fps, with the song if there is one
  python web.py open  FOLDER    the page itself, to change things by hand. Ctrl+C stops it
"""
import base64, json, os, shutil, socket, subprocess, sys, tempfile, threading, time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

WEB = Path(__file__).resolve().parent.parent / "web"
SETTINGS = {"story": "love", "words": ["Will you come?", "The last train", "You came", "Come with me", "To the moon and back"],
            "seconds": 15, "weather": "rain", "sky": "night", "song": "", "song_start": 0}


def die(text):
    sys.exit("STOPPED: " + text)


def browser():
    names = ["google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge", "chrome", "msedge"]
    places = ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"]
    for base in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
        if os.environ.get(base):
            places += [os.environ[base] + "/Google/Chrome/Application/chrome.exe", os.environ[base] + "/Microsoft/Edge/Application/msedge.exe"]
    for p in [os.environ.get("MOHALLA_BROWSER")] + places + [shutil.which(n) for n in names]:
        if p and Path(p).is_file():
            return p
    die("Chrome or Edge was not found. Install one, or put its path in MOHALLA_BROWSER")


class Page(SimpleHTTPRequestHandler):
    """Files from the film's folder first, then the ones every film shares."""
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, ".js": "text/javascript", ".woff2": "font/woff2"}

    def __init__(self, folder, box, *a):
        self.film, self.box = folder, box
        super().__init__(*a, directory=str(WEB))

    def translate_path(self, path):
        name = path.split("?")[0].strip("/")
        if name == "song":
            return str(self.box["song"] or WEB / "none")
        mine = self.film / name
        return str(mine) if name in ("story.js", "kit.js", "reel.json") and mine.is_file() else super().translate_path(path)

    def do_POST(self):
        self.box["seen"] = time.time()
        name, body = self.path.strip("/"), self.rfile.read(int(self.headers.get("Content-Length") or 0))
        if name.startswith("progress"):
            part = int(float(name.split("?")[1]) * 10)
            if part > self.box["part"]:
                self.box["part"] = part
                print("  %d%% drawn" % (part * 10), flush=True)
        elif name in ("reel.mp4", "all-shots.jpg"):
            (self.film / name).write_bytes(body)
            self.box["done"] = self.film / name
        elif name == "failed":
            self.box["bad"] = body.decode("utf-8", "replace")
        self.send_response(204)
        self.end_headers()

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, *a):
        pass


def serve(folder):
    try:
        s = json.loads((folder / "reel.json").read_text(encoding="utf-8"))
    except FileNotFoundError:
        die("no film in %s. Start with: web.py new %s" % (folder, folder))
    except ValueError as e:
        die("reel.json is not written correctly: %s" % e)
    song = (folder / s["song"]).resolve() if s.get("song") else None
    if song and not song.is_file():
        die("the song was not found: %s" % song)
    box = {"song": song, "seen": time.time(), "part": 0, "done": None, "bad": None}
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Page, folder, box))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, box, "http://127.0.0.1:%d/index.html" % server.server_port


def close(profile, p):
    """Asks the browser to close. On Windows it can restart itself under another number, so stopping p alone would leave it running."""
    try:
        port, path = (Path(profile) / "DevToolsActivePort").read_text().split()
        with socket.create_connection(("127.0.0.1", int(port)), 5) as c:
            c.sendall(("GET %s HTTP/1.1\r\nHost: 127.0.0.1:%s\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: %s\r\nSec-WebSocket-Version: 13\r\n\r\n" % (path, port, base64.b64encode(os.urandom(16)).decode())).encode())
            c.recv(1024)
            body, mask = b'{"id":1,"method":"Browser.close"}', os.urandom(4)
            c.sendall(bytes([129, 128 | len(body)]) + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(body)))
            c.recv(1024)
    except (OSError, ValueError):
        pass
    try:
        p.wait(5)
    except subprocess.TimeoutExpired:
        p.kill()
    for _ in range(20):
        shutil.rmtree(profile, ignore_errors=True)
        if not os.path.exists(profile):
            return
        time.sleep(.25)


def draw(folder, what):
    server, box, url = serve(folder)
    profile = tempfile.mkdtemp(prefix="mohalla-")
    flags = ["--headless=new", "--user-data-dir=" + profile, "--remote-debugging-port=0", "--no-first-run", "--disable-extensions", "--disable-component-update", "--disable-background-networking", "--no-default-browser-check", "--ignore-gpu-blocklist", "--enable-unsafe-swiftshader",
             "--autoplay-policy=no-user-gesture-required", "--window-size=900,1200"] + (["--use-angle=d3d11"] if os.name == "nt" else [])
    p = subprocess.Popen([browser()] + flags + [url + "?auto=" + what], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    began = box["seen"] = time.time()
    try:
        while not (box["done"] or box["bad"]):
            if p.poll() is not None and time.time() - max(box["seen"], began) > 30:
                die("the browser closed before the film was finished")
            if time.time() - box["seen"] > 180:
                die("nothing was drawn for 3 minutes. Try fewer seconds, or a computer with a graphics card")
            time.sleep(.1)
    finally:
        close(profile, p)
        server.shutdown()
    if box["bad"]:
        die("there is a mistake in the film:\n" + box["bad"])
    print("DONE in %d seconds: %s" % (time.time() - began, box["done"]))
    return box["done"]


def check(file):
    if not shutil.which("ffprobe"):
        return print("CHECK skipped: FFmpeg is not installed. Play the video once to be sure")
    v = json.loads(subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-show_entries", "stream=codec_name,width,height,nb_read_packets:format=duration", "-of", "json", str(file)], capture_output=True, text=True, check=True).stdout)
    pic, sound = v["streams"][0], [s["codec_name"] for s in v["streams"][1:]]
    want = json.loads((file.parent / "reel.json").read_text(encoding="utf-8")).get("seconds", 15)
    ok = pic["codec_name"] == "h264" and int(pic["nb_read_packets"]) == round(want * 30) and pic["width"] * 16 == pic["height"] * 9
    print("CHECK file %s: %dx%d, %s frames, %s" % ("PASS" if ok else "FAIL", pic["width"], pic["height"], pic["nb_read_packets"], "sound: " + sound[0] if sound else "no sound"))
    if not ok:
        sys.exit(1)


def main():
    if len(sys.argv) != 3 or sys.argv[1] not in ("new", "sheet", "final", "open"):
        sys.exit(__doc__)
    what, folder = sys.argv[1], Path(sys.argv[2]).resolve()
    if what == "new":
        if (folder / "story.js").exists():
            die("%s already has a film" % folder)
        folder.mkdir(parents=True, exist_ok=True)
        shutil.copy(WEB / "story.js", folder)
        (folder / "reel.json").write_text(json.dumps(SETTINGS, indent=2, ensure_ascii=False), encoding="utf-8")
        print("DONE: %s\nWrite the film in story.js and the words in reel.json, then: web.py sheet %s" % (folder, sys.argv[2]))
    elif what == "open":
        _, _, url = serve(folder)
        print("Open this in Chrome: %s\nCtrl+C stops it." % url, flush=True)
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            pass
    else:
        done = draw(folder, "film" if what == "final" else "sheet")
        if what == "final":
            check(done)


if __name__ == "__main__":
    main()
