"""
AI Video VFX Studio — Local Web Server (Python stdlib ThreadingHTTPServer).
Runs on http://127.0.0.1:8765 with Range video streaming, instant preview caching, and async render jobs.
"""
import json
import mimetypes
import os
import re
import shutil
import threading
import time
import urllib.parse
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Dict, Tuple

import engine

ROOT = Path(__file__).resolve().parent
STATIC_DIR = ROOT / "static"
WORK_DIR = ROOT / "workspace"
UPLOADS_DIR = WORK_DIR / "uploads"
OUTPUTS_DIR = WORK_DIR / "outputs"
DESKTOP_DIR = Path.home() / "Desktop"

SAMPLES_DIR = ROOT / "samples"

for d in (STATIC_DIR, UPLOADS_DIR, OUTPUTS_DIR, SAMPLES_DIR):
    d.mkdir(parents=True, exist_ok=True)


def discover_samples():
    """Auto-discover local sample videos from ./samples/ and optional CUTLAB_SAMPLES_DIR."""
    dirs = [SAMPLES_DIR]
    extra = os.environ.get("CUTLAB_SAMPLES_DIR", "").strip()
    if extra and os.path.isdir(extra):
        dirs.append(Path(extra))
    found = []
    seen = set()
    for folder in dirs:
        for ext in ("*.mp4", "*.mov", "*.MP4", "*.MOV"):
            for p in sorted(folder.glob(ext)):
                rp = str(p.resolve())
                if rp in seen:
                    continue
                seen.add(rp)
                sid = f"sample_{uuid.uuid5(uuid.NAMESPACE_URL, rp).hex[:8]}"
                found.append({"id": sid, "name": p.stem, "path": rp})
    return found

STATE_LOCK = threading.Lock()
VIDEOS: Dict[str, Dict] = {}
AUDIOS: Dict[str, Dict] = {}
JOBS: Dict[str, Dict] = {}
# Cache decoded RGB preview frames keyed by (video_id, frame_idx) -> np.ndarray
FRAME_CACHE: Dict[Tuple[str, int], object] = {}
FRAME_CACHE_ORDER = []
MAX_FRAME_CACHE = 40


def get_preview_dims(w: int, h: int) -> Tuple[int, int]:
    # Fast high-clarity preview size (~540px short side -> ~100ms live preview!)
    short_target = 540
    if w <= h:
        pw = short_target
        ph = int(round(h * (short_target / w) / 2.0)) * 2
    else:
        ph = short_target
        pw = int(round(w * (short_target / h) / 2.0)) * 2
    return pw, ph


def register_video(path: str, display_name: str, vid_id: str = None) -> Dict:
    meta = engine.probe_video(path)
    cuts = engine.detect_cuts(path, threshold=0.28, fps=meta["fps"], total_frames=meta["total_frames"])
    vid_id = vid_id or uuid.uuid4().hex[:10]
    info = {
        "id": vid_id,
        "name": display_name,
        "path": str(path),
        "meta": meta,
        "cuts": cuts,
        "media_url": f"/api/video-stream/{vid_id}",
    }
    with STATE_LOCK:
        VIDEOS[vid_id] = info
    return info


def get_cached_frame(vid_info: Dict, fidx: int):
    key = (vid_info["id"], fidx)
    with STATE_LOCK:
        if key in FRAME_CACHE:
            return FRAME_CACHE[key]
    meta = vid_info["meta"]
    pw, ph = get_preview_dims(meta["width"], meta["height"])
    rgb = engine.extract_frame_rgb(vid_info["path"], fidx, pw, ph, meta["fps"])
    with STATE_LOCK:
        FRAME_CACHE[key] = rgb
        FRAME_CACHE_ORDER.append(key)
        while len(FRAME_CACHE_ORDER) > MAX_FRAME_CACHE:
            old = FRAME_CACHE_ORDER.pop(0)
            FRAME_CACHE.pop(old, None)
    return rgb


def sanitize_name(name: str) -> str:
    clean = re.sub(r"[^\w\u4e00-\u9fff.-]+", "_", name).strip("._")
    return clean or "video.mp4"


class StudioHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        # Keep daemon logs tidy
        pass

    def _send_json(self, obj, status=200):
        raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def _send_bytes(self, data: bytes, ctype: str, status=200, extra_headers=None):
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        if extra_headers:
            for k, v in extra_headers.items():
                self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def _stream_file(self, file_path: Path, download_name: str = None):
        if not file_path.exists():
            self._send_json({"error": "File not found"}, 404)
            return
        size = file_path.stat().st_size
        ctype = mimetypes.guess_type(str(file_path))[0] or "application/octet-stream"
        range_hdr = self.headers.get("Range")
        start, end = 0, size - 1
        status = 200
        if range_hdr and range_hdr.startswith("bytes="):
            parts = range_hdr.replace("bytes=", "").split("-")
            if parts[0]:
                start = int(parts[0])
            if len(parts) > 1 and parts[1]:
                end = min(size - 1, int(parts[1]))
            status = 206

        length = max(0, end - start + 1)
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(length))
        if status == 206:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        if download_name:
            encoded = urllib.parse.quote(download_name)
            self.send_header("Content-Disposition", f"attachment; filename*=UTF-8''{encoded}")
        self.end_headers()

        with open(file_path, "rb") as f:
            f.seek(start)
            remaining = length
            while remaining > 0:
                chunk = f.read(min(262144, remaining))
                if not chunk:
                    break
                try:
                    self.wfile.write(chunk)
                except BrokenPipeError:
                    break
                remaining -= len(chunk)

    def _read_json(self) -> Dict:
        length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(length) if length > 0 else b"{}"
        return json.loads(body.decode("utf-8"))

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if path == "/" or path == "/index.html":
            idx = STATIC_DIR / "index.html"
            if idx.exists():
                self._send_bytes(idx.read_bytes(), "text/html; charset=utf-8")
            else:
                self._send_json({"error": "index.html missing"}, 404)
            return

        if path == "/api/init":
            samples = [
                {"id": s["id"], "name": s["name"]}
                for s in discover_samples()
            ]
            self._send_json({
                "presets": engine.PRESETS,
                "samples": samples,
            })
            return

        if path.startswith("/api/video-stream/"):
            vid_id = path.split("/")[-1]
            with STATE_LOCK:
                info = VIDEOS.get(vid_id)
            if not info:
                self._send_json({"error": "Video not found"}, 404)
                return
            self._stream_file(Path(info["path"]))
            return

        if path.startswith("/api/job/"):
            parts = path.strip("/").split("/")
            job_id = parts[2] if len(parts) >= 3 else ""
            with STATE_LOCK:
                job = JOBS.get(job_id)
            if not job:
                self._send_json({"error": "Job not found"}, 404)
                return
            if len(parts) == 4 and parts[3] in ("video", "download"):
                out_p = Path(job["output_path"])
                dl_name = job["download_name"] if parts[3] == "download" else None
                self._stream_file(out_p, download_name=dl_name)
                return
            self._send_json({k: v for k, v in job.items() if k != "output_path"})
            return

        self._send_json({"error": "Not found"}, 404)

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        try:
            if path == "/api/load-sample":
                body = self._read_json()
                sid = body.get("sample_id")
                cand = next((s for s in discover_samples() if s["id"] == sid and os.path.exists(s["path"])), None)
                if not cand:
                    self._send_json({"error": "Sample not found"}, 404)
                    return
                with STATE_LOCK:
                    existing = VIDEOS.get(sid)
                if existing:
                    self._send_json(existing)
                    return
                info = register_video(cand["path"], cand["name"], vid_id=sid)
                self._send_json(info)
                return

            if path == "/api/upload":
                length = int(self.headers.get("Content-Length", "0"))
                if length <= 0:
                    self._send_json({"error": "Empty upload"}, 400)
                    return
                raw_name = urllib.parse.unquote(self.headers.get("X-Filename", "upload.mp4"))
                safe = sanitize_name(raw_name)
                vid_id = uuid.uuid4().hex[:10]
                dest = UPLOADS_DIR / f"{vid_id}_{safe}"
                remaining = length
                with open(dest, "wb") as f:
                    while remaining > 0:
                        chunk = self.rfile.read(min(262144, remaining))
                        if not chunk:
                            break
                        f.write(chunk)
                        remaining -= len(chunk)
                info = register_video(str(dest), raw_name, vid_id=vid_id)
                self._send_json(info)
                return

            if path == "/api/upload-audio":
                length = int(self.headers.get("Content-Length", "0"))
                if length <= 0:
                    self._send_json({"error": "Empty audio upload"}, 400)
                    return
                raw_name = urllib.parse.unquote(self.headers.get("X-Filename", "bgm.mp3"))
                safe = sanitize_name(raw_name)
                aid = uuid.uuid4().hex[:10]
                dest = UPLOADS_DIR / f"audio_{aid}_{safe}"
                remaining = length
                with open(dest, "wb") as f:
                    while remaining > 0:
                        chunk = self.rfile.read(min(262144, remaining))
                        if not chunk:
                            break
                        f.write(chunk)
                        remaining -= len(chunk)
                with STATE_LOCK:
                    AUDIOS[aid] = {"id": aid, "name": raw_name, "path": str(dest)}
                self._send_json({"id": aid, "name": raw_name})
                return

            if path == "/api/detect-cuts":
                body = self._read_json()
                vid_id = body.get("video_id")
                thresh = max(0.08, min(0.75, float(body.get("threshold", 0.28))))
                with STATE_LOCK:
                    info = VIDEOS.get(vid_id)
                if not info:
                    self._send_json({"error": "Video not found"}, 404)
                    return
                meta = info["meta"]
                cuts = engine.detect_cuts(info["path"], threshold=thresh, fps=meta["fps"], total_frames=meta["total_frames"])
                with STATE_LOCK:
                    info["cuts"] = cuts
                self._send_json({"cuts": cuts})
                return

            if path == "/api/preview":
                body = self._read_json()
                vid_id = body.get("video_id")
                with STATE_LOCK:
                    info = VIDEOS.get(vid_id)
                if not info:
                    self._send_json({"error": "Video not found"}, 404)
                    return
                meta = info["meta"]
                fidx = max(0, min(meta["total_frames"] - 1, int(body.get("frame", 0))))
                mode = body.get("mode", "processed")
                cuts = [int(c) for c in body.get("cuts", info["cuts"])]
                params = body.get("params", {})

                rgb = get_cached_frame(info, fidx)
                if mode == "processed":
                    out_rgb = engine.process_frame(rgb, fidx, cuts, params, fps=meta["fps"], total_frames=meta["total_frames"])
                else:
                    out_rgb = rgb
                jpg = engine.encode_rgb_to_jpeg(out_rgb, quality=4)
                self._send_bytes(jpg, "image/jpeg")
                return

            if path == "/api/render":
                body = self._read_json()
                vid_id = body.get("video_id")
                with STATE_LOCK:
                    info = VIDEOS.get(vid_id)
                if not info:
                    self._send_json({"error": "Video not found"}, 404)
                    return
                cuts = [int(c) for c in body.get("cuts", info["cuts"])]
                params = body.get("params", {})
                preset_key = str(body.get("preset", "custom"))
                resolution = str(body.get("resolution", "1080p"))
                audio_mode = str(body.get("audio_mode", "auto_trap"))
                custom_aid = body.get("custom_audio_id")
                custom_audio_path = None
                if custom_aid:
                    with STATE_LOCK:
                        a_info = AUDIOS.get(custom_aid)
                        if a_info:
                            custom_audio_path = a_info["path"]

                job_id = uuid.uuid4().hex[:10]
                stem = Path(info["name"]).stem
                dl_name = sanitize_name(f"{stem}_{preset_key}_{resolution}.mp4")
                if not dl_name.endswith(".mp4"):
                    dl_name += ".mp4"
                out_path = OUTPUTS_DIR / f"{job_id}_{dl_name}"

                job = {
                    "id": job_id,
                    "status": "running",
                    "progress": 1,
                    "frame": 0,
                    "total_frames": info["meta"]["total_frames"],
                    "message": "正在初始化渲染管线...",
                    "output_path": str(out_path),
                    "download_name": dl_name,
                    "video_url": f"/api/job/{job_id}/video",
                    "download_url": f"/api/job/{job_id}/download",
                    "desktop_saved_path": None,
                    "result": None,
                    "error": None,
                }
                with STATE_LOCK:
                    JOBS[job_id] = job

                def worker():
                    def on_prog(pct, cur, tot, msg):
                        with STATE_LOCK:
                            job["progress"] = pct
                            job["frame"] = cur
                            job["total_frames"] = tot
                            job["message"] = msg

                    try:
                        res = engine.render_full_video(
                            in_video=info["path"],
                            out_video=str(out_path),
                            cuts=cuts,
                            params=params,
                            resolution=resolution,
                            audio_mode=audio_mode,
                            custom_audio_path=custom_audio_path,
                            progress_cb=on_prog,
                        )
                        with STATE_LOCK:
                            job["status"] = "done"
                            job["progress"] = 100
                            job["result"] = res
                    except Exception as e:
                        with STATE_LOCK:
                            job["status"] = "failed"
                            job["error"] = str(e)
                            job["message"] = f"渲染失败: {e}"

                threading.Thread(target=worker, daemon=True).start()
                self._send_json({"job_id": job_id})
                return

            if path.startswith("/api/job/") and path.endswith("/save-desktop"):
                parts = path.strip("/").split("/")
                job_id = parts[2]
                with STATE_LOCK:
                    job = JOBS.get(job_id)
                if not job or job["status"] != "done":
                    self._send_json({"error": "Render job not finished"}, 400)
                    return
                src = Path(job["output_path"])
                dest = DESKTOP_DIR / job["download_name"]
                shutil.copy2(src, dest)
                with STATE_LOCK:
                    job["desktop_saved_path"] = str(dest)
                self._send_json({"saved_path": str(dest)})
                return

            self._send_json({"error": "Not found"}, 404)
        except Exception as e:
            self._send_json({"error": str(e)}, 500)


def main():
    port = int(os.environ.get("PORT", "8765"))
    server = ThreadingHTTPServer(("127.0.0.1", port), StudioHandler)
    print(f"AI Video VFX Studio running at http://127.0.0.1:{port}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
