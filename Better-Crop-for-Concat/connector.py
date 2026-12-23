import base64, json, os, platform, shutil, socket, subprocess, tempfile
from pathlib import Path

DEFAULT_ADDRESS = "127.0.0.1:7420"

def read_token_file():
    folder = Path(__file__).parent
    names = (
        "Concat-Token-DO-NOT-SHARE",
        "Concat-Token-DO-NOT-SHARE.txt",
        "Concat-token-DO-NOT-SHARE",
        "Concat-token-DO-NOT-SHARE.txt",
    )
    for name in names:
        p = folder / name
        if not p.exists():
            continue
        raw = p.read_text("utf-8").strip()
        if not raw:
            continue
        if raw.startswith("{"):
            data = json.loads(raw)
            return {
                "address": (data.get("address") or DEFAULT_ADDRESS).replace("tcp://", ""),
                "token": data.get("token") or data.get("auth_token") or "",
            }
        addr, token = DEFAULT_ADDRESS, ""
        for line in raw.splitlines():
            line = line.strip()
            low = line.lower()
            if low.startswith(("ip address", "address", "ip")):
                addr = line.split(":", 1)[1].strip().replace("tcp://", "")
            elif low.startswith("token"):
                token = line.split(":", 1)[1].strip()
            elif ":" in line and not token and "." in line.split(":")[0]:
                addr = line
            elif line and not token:
                token = line
        if token and token != "paste_your_token_here":
            return {"address": addr, "token": token}
    return None

def find_credentials():
    local = read_token_file()
    if local and local.get("token"):
        return local
    sys = platform.system()
    candidates = []
    if sys == "Windows":
        for env in ("APPDATA", "LOCALAPPDATA"):
            if os.environ.get(env):
                candidates += [
                    Path(os.environ[env]) / "app.concat.editor/automation.json",
                    Path(os.environ[env]) / "concat/automation.json",
                    Path(os.environ[env]) / "Concat/automation.json",
                ]
    elif sys == "Darwin":
        candidates += [
            Path.home() / "Library/Application Support/app.concat.editor/automation.json",
            Path.home() / "Library/Application Support/concat/automation.json",
        ]
    else:
        candidates += [
            Path.home() / ".config/app.concat.editor/automation.json",
            Path.home() / ".config/concat/automation.json",
        ]
    for path in candidates:
        if path.exists():
            data = json.loads(path.read_text("utf-8"))
            return {
                "address": (data.get("address") or DEFAULT_ADDRESS).replace("tcp://", ""),
                "token": data.get("token") or data.get("auth_token") or "",
            }
    return None

def pick_active_project(items):
    paths = []
    for item in items:
        p = item if isinstance(item, str) else (item.get("path") or item.get("projectPath"))
        if p:
            paths.append(Path(p))
    if not paths:
        return None
    for p in paths:
        if (p / "concat.lock").exists():
            return str(p)
    paths.sort(key=lambda p: p.stat().st_mtime if p.exists() else 0, reverse=True)
    return str(paths[0])

def find_media_files(obj, found=None):
    if found is None:
        found = []
    if isinstance(obj, dict):
        for k in ("path", "filePath", "sourcePath", "src"):
            val = obj.get(k)
            if isinstance(val, str) and val.lower().endswith((".mp4", ".mov", ".mkv", ".webm", ".avi", ".png", ".jpg", ".jpeg", ".webp")):
                found.append(val)
        for v in obj.values():
            find_media_files(v, found)
    elif isinstance(obj, list):
        for item in obj:
            find_media_files(item, found)
    return found

def find_clip_ids(obj, found=None):
    if found is None:
        found = []
    if isinstance(obj, dict):
        if obj.get("id") and any(k in obj for k in ("mediaId", "media_id", "timelineStart", "sourceStart", "crop")):
            found.append((obj["id"], str(obj.get("kind", obj.get("type", "")))))
        for v in obj.values():
            find_clip_ids(v, found)
    elif isinstance(obj, list):
        for item in obj:
            find_clip_ids(item, found)
    return found

def extract_frame_fallback(proj_path):
    """Reads concat.json directly and grabs a frame from the video/image without touching Concat's lock."""
    cjson = Path(proj_path) / "concat.json"
    if not cjson.exists():
        return None
    data = json.loads(cjson.read_text("utf-8"))
    media_list = [Path(m) for m in find_media_files(data) if Path(m).exists()]
    if not media_list:
        return None

    target = media_list[0]
    if target.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp"):
        b64 = base64.b64encode(target.read_bytes()).decode("ascii")
        return f"data:image/{target.suffix.lstrip('.').lower()};base64,{b64}"

    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return None

    tmp_out = Path(tempfile.gettempdir()) / "better_crop_ffmpeg.png"
    tmp_out.unlink(missing_ok=True)
    subprocess.run(
        [ffmpeg, "-y", "-ss", "00:00:01", "-i", str(target), "-frames:v", "1", str(tmp_out)],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=0x08000000 if os.name == "nt" else 0
    )
    if tmp_out.exists():
        b64 = base64.b64encode(tmp_out.read_bytes()).decode("ascii")
        tmp_out.unlink(missing_ok=True)
        return f"data:image/png;base64,{b64}"
    return None

def run_session(callback):
    creds = find_credentials()
    if not creds or not creds.get("token"):
        return {"ok": False, "error": "Put your token in Concat-Token-DO-NOT-SHARE.txt first."}
    try:
        host, port = creds["address"].split(":")
        with socket.create_connection((host, int(port)), timeout=4) as s:
            f = s.makefile("rb")
            req_id = 0

            def call(method, params=None):
                nonlocal req_id
                req_id += 1
                msg = {"jsonrpc": "2.0", "id": req_id, "token": creds["token"], "method": method, "params": params or {}}
                s.sendall((json.dumps(msg) + "\n").encode("utf-8"))
                res = json.loads(f.readline().decode("utf-8"))
                if "error" in res:
                    return {"ok": False, "error": str(res["error"])}
                return {"ok": True, "result": res.get("result")}

            auth = call("auth", {"token": creds["token"]})
            if not auth["ok"]:
                return {"ok": False, "error": f"Token rejected: {auth['error']}"}

            plist = call("project.list")
            proj_path = None
            if plist["ok"]:
                items = plist["result"] if isinstance(plist["result"], list) else plist["result"].get("projects", [])
                proj_path = pick_active_project(items)

            if not proj_path:
                return {"ok": False, "error": "No project found in Concat."}

            op = call("project.open", {"path": proj_path})
            return callback(call, proj_path, op)
    except Exception as e:
        return {"ok": False, "error": f"Connection failed ({e})"}

def grab_live_frame():
    def task(call, proj_path, op):
        if op["ok"]:
            t = 0.0
            proj = call("project.get", {"path": proj_path})
            if proj["ok"] and isinstance(proj["result"], dict):
                t = proj["result"].get("playhead", proj["result"].get("time", 0.0))
            res = call("preview.frame", {"path": proj_path, "time": t})
            if res["ok"]:
                r = res["result"]
                b64 = r if isinstance(r, str) else (r.get("png") or r.get("data") or r.get("image") or r.get("base64"))
                if b64:
                    return {"ok": True, "img": b64 if b64.startswith("data:") else f"data:image/png;base64,{b64}"}

        # Fallback: extract frame directly from the project's video/image file while Concat UI has it open
        fallback_img = extract_frame_fallback(proj_path)
        if fallback_img:
            return {"ok": True, "img": fallback_img}
        return {"ok": False, "msg": "Concat locked project—press Ctrl+S in Concat or paste (Ctrl+V) a screenshot!"}

    return run_session(task)

def push_crop(vals):
    def task(call, proj_path, op):
        if not op["ok"]:
            return {
                "ok": False,
                "msg": "Concat blocks direct edits while project is open in UI—use 'Copy Values' and paste into Concat!"
            }

        clips = []
        doc_res = call("project.document", {"path": proj_path})
        if doc_res["ok"]:
            clips = find_clip_ids(doc_res["result"])
        if not clips and isinstance(op.get("result"), dict):
            clips = find_clip_ids(op["result"])
        if not clips:
            cjson = Path(proj_path) / "concat.json"
            if cjson.exists():
                clips = find_clip_ids(json.loads(cjson.read_text("utf-8")))

        if not clips:
            return {"ok": False, "msg": f"Press Ctrl+S in Concat first so '{Path(proj_path).name}' saves your clip!"}

        clip_id = next((cid for cid, kind in clips if "audio" not in kind.lower()), clips[0][0])

        crop_patch = {
            "left": round(vals["left"] / 100.0, 6),
            "top": round(vals["top"] / 100.0, 6),
            "right": round(vals["right"] / 100.0, 6),
            "bottom": round(vals["bottom"] / 100.0, 6),
        }

        res = call("edit.apply", {
            "path": proj_path,
            "command": {
                "op": "updateClip",
                "clipId": clip_id,
                "patch": {"crop": crop_patch}
            }
        })
        if res["ok"]:
            return {"ok": True, "msg": f"Applied crop to clip {clip_id}!"}
        return {"ok": False, "msg": str(res.get("error"))}

    return run_session(task)
