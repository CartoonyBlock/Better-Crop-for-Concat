import base64, json, os, shutil, subprocess, threading, webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

def get_latest_saved_frame():
    folder = Path(__file__).parent / "saved-frames"
    folder.mkdir(exist_ok=True)
    exts = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}
    files = [f for f in folder.iterdir() if f.is_file() and f.suffix.lower() in exts]
    if not files:
        return {"ok": False, "msg": "No images in saved-frames folder yet."}
    newest = max(files, key=lambda f: f.stat().st_mtime)
    mime = "jpeg" if newest.suffix.lower() in (".jpg", ".jpeg") else newest.suffix.lstrip(".").lower()
    b64 = base64.b64encode(newest.read_bytes()).decode("ascii")
    return {"ok": True, "img": f"data:image/{mime};base64,{b64}", "name": newest.name}

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        if self.path == "/":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write((Path(__file__).parent / "index.html").read_bytes())
        elif self.path in ("/favicon.ico", "/icon.ico"):
            icon = Path(__file__).parent / "ASSets" / "Better Crop.ico"
            if icon.exists():
                self.send_response(200)
                self.send_header("Content-Type", "image/x-icon")
                self.end_headers()
                self.wfile.write(icon.read_bytes())
            else:
                self.send_response(404)
                self.end_headers()
        elif self.path == "/api/latest-frame":
            data = json.dumps(get_latest_saved_frame()).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(data)

def open_app_window(url):
    local = os.environ.get("LOCALAPPDATA", "")
    browsers = [
        r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe",
        str(Path(local) / r"BraveSoftware\Brave-Browser\Application\brave.exe"),
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        str(Path(local) / r"Google\Chrome\Application\chrome.exe"),
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        shutil.which("brave"), shutil.which("google-chrome"), shutil.which("chromium"), shutil.which("msedge")
    ]
    for b in browsers:
        if b and Path(b).exists():
            subprocess.Popen([b, f"--app={url}", "--window-size=1220,780"])
            return
    webbrowser.open(url)

if __name__ == "__main__":
    server = HTTPServer(("127.0.0.1", 0), Handler)
    port = server.server_address[1]
    threading.Thread(target=server.serve_forever, daemon=True).start()
    open_app_window(f"http://127.0.0.1:{port}")
    server.serve_forever()
