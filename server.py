#!/usr/bin/env python3
"""Local server for the vanish demo.

Serves the page on http://127.0.0.1:8765/ and, when a v4l2loopback device labelled
"Vanish Cam" exists, forwards the frames the page sends to it, so any app (Teams, Zoom,
a browser) can pick "Vanish Cam" as its camera. Standard library + GStreamer only.
Listens on 127.0.0.1 only: nothing is reachable from other machines.
"""
import glob, json, os, shlex, subprocess, threading, time
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

PORT = 8765
LABEL = "Vanish Cam"
ROOT = os.path.dirname(os.path.abspath(__file__))
# Override for testing without a camera device, e.g. VANISH_SINK="filesink location=/tmp/out.yuv"
SINK = os.environ.get("VANISH_SINK")

lock = threading.Lock()
gst = None
last_start = 0.0
frames = 0


def find_device():
    for name_file in glob.glob("/sys/class/video4linux/video*/name"):
        try:
            if open(name_file).read().strip() == LABEL:
                return "/dev/" + name_file.split("/")[-2]
        except OSError:
            pass
    return None


def ensure_gst():
    """Start (or restart) the GStreamer process that writes into the virtual camera."""
    global gst, last_start
    if gst and gst.poll() is None:
        return True
    if time.time() - last_start < 2:          # do not respawn in a tight loop
        return False
    last_start = time.time()
    dev = find_device()
    if not dev and not SINK:
        return False
    sink = shlex.split(SINK) if SINK else ["v4l2sink", "device=" + dev, "sync=false"]
    cmd = ["gst-launch-1.0", "-q", "fdsrc", "fd=0", "do-timestamp=true", "!", "jpegparse", "!", "jpegdec", "!",
           "videoconvert", "!", "video/x-raw,format=YUY2", "!"] + sink
    gst = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    return True


class Handler(SimpleHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def __init__(self, *a, **kw):
        super().__init__(*a, directory=ROOT, **kw)

    def log_message(self, *a):
        pass

    def _send(self, code, body=b"", ctype="application/json"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def end_headers(self):
        if self.command == "GET":
            self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def do_GET(self):
        if self.path.split("?")[0] == "/status":
            dev = find_device()
            body = json.dumps({"camera": bool(dev or SINK), "device": dev, "label": LABEL, "frames": frames}).encode()
            return self._send(200, body)
        return super().do_GET()

    def do_POST(self):
        global frames, gst
        n = int(self.headers.get("Content-Length") or 0)
        data = self.rfile.read(n) if 0 < n <= 4_000_000 else b""
        if self.path != "/frame" or data[:2] != b"\xff\xd8":
            return self._send(400)
        with lock:
            if not ensure_gst():
                return self._send(503)
            try:
                gst.stdin.write(data)
                gst.stdin.flush()
                frames += 1
            except (BrokenPipeError, OSError):
                gst = None
                return self._send(503)
        self._send(204)


if __name__ == "__main__":
    dev = find_device()
    print(f"Vanish demo: http://127.0.0.1:{PORT}/")
    print(f"Virtual camera: {dev + ' (' + LABEL + ')' if dev else 'not loaded - the page still works as a preview'}")
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
