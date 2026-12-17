import base64
import ctypes
import io
import json
import mimetypes
import sys
import threading
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

import webview
from PIL import Image

BASE = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent.parent / "ship"
DATA = BASE / "data"
USER_CONFIG = BASE / "user-config.js"
MAX_SIDE = {"bg": 3840, "icon": 512}
MIME = {
    ".html": "text/html; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".webp": "image/webp",
    ".woff2": "font/woff2",
    ".otf": "font/otf",
}
PORT = 8790
MUTEX_NAME = "NewTabModConfigSingleInstance"
ERROR_ALREADY_EXISTS = 183
K32 = ctypes.WinDLL("kernel32", use_last_error=True)


def to_webp(raw, kind):
    head = raw[:1024].lower()
    if b"<svg" in head:
        return "image/svg+xml", raw
    im = Image.open(io.BytesIO(raw))
    im.seek(0)
    alpha = im.mode in ("RGBA", "LA", "PA") or "transparency" in im.info
    im = im.convert("RGBA" if alpha else "RGB")
    im.thumbnail((MAX_SIDE[kind], MAX_SIDE[kind]), Image.LANCZOS)
    out = io.BytesIO()
    im.save(out, "WEBP", quality=90, method=6, alpha_quality=100)
    return "image/webp", out.getvalue()


def to_uri(raw, kind):
    mime, data = to_webp(raw, kind)
    return {"data": f"data:{mime};base64,{base64.b64encode(data).decode('ascii')}", "size": len(data)}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send_bytes(self, code, body, ctype):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, code, obj):
        self.send_bytes(code, json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def read_body(self):
        return self.rfile.read(int(self.headers.get("Content-Length", 0)))

    def do_GET(self):
        path = unquote(urlparse(self.path).path)
        if path == "/favicon.ico":
            return self.send_response(204) or self.end_headers()
        if path in ("", "/"):
            target = DATA / "config.html"
        elif path.startswith("/data/"):
            target = DATA / path[len("/data/"):]
        else:
            target = BASE / path.lstrip("/")
        try:
            target = target.resolve()
            target.relative_to(BASE.resolve())
        except ValueError:
            return self.send_json(403, {"error": "forbidden"})
        if not target.is_file():
            return self.send_json(404, {"error": "not found"})
        ctype = MIME.get(target.suffix.lower()) or mimetypes.guess_type(target.name)[0] or "application/octet-stream"
        self.send_bytes(200, target.read_bytes(), ctype)

    def do_POST(self):
        url = urlparse(self.path)
        try:
            if url.path in ("/api/image", "/api/fetch"):
                kind = parse_qs(url.query).get("kind", ["icon"])[0]
                if kind not in MAX_SIDE:
                    raise ValueError("unknown kind")
                if url.path == "/api/image":
                    raw = self.read_body()
                else:
                    src = json.loads(self.read_body())["url"]
                    req = urllib.request.Request(src, headers={"User-Agent": "Mozilla/5.0"})
                    with urllib.request.urlopen(req, timeout=20) as r:
                        raw = r.read(30_000_000)
                return self.send_json(200, to_uri(raw, kind))
            if url.path == "/api/config":
                cfg = json.loads(self.read_body())
                if not isinstance(cfg, dict) or not {"background", "side", "dock"} <= cfg.keys():
                    raise ValueError("bad config")
                USER_CONFIG.write_text("window.USER_CONFIG=" + json.dumps(cfg, ensure_ascii=False) + ";\n", encoding="utf-8")
            elif url.path == "/api/reset":
                USER_CONFIG.write_text("window.USER_CONFIG=null;\n", encoding="utf-8")
            else:
                return self.send_json(404, {"error": "not found"})
            self.send_json(200, {"ok": True})
        except Exception as e:
            self.send_json(400, {"error": str(e)})


def alert(text, title, icon=0x10):
    ctypes.windll.user32.MessageBoxW(0, text, title, icon)


def main():
    if not DATA.is_dir():
        alert(f"Не найдена папка data рядом с программой:\n{DATA}", "Ошибка")
        return
    mutex = K32.CreateMutexW(None, False, MUTEX_NAME)
    if ctypes.get_last_error() == ERROR_ALREADY_EXISTS:
        alert("Настройки уже открыты в другом окне.\nЗакройте старое окно программы, прежде чем запускать новое.", "Уже запущено", 0x30)
        return
    try:
        server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    except OSError:
        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    url = f"http://127.0.0.1:{server.server_address[1]}/"
    threading.Thread(target=server.serve_forever, daemon=True).start()
    webview.create_window("Стартовая страница — настройки", url, width=1240, height=860)
    webview.start()
    server.shutdown()
    K32.CloseHandle(mutex)


if __name__ == "__main__":
    main()
