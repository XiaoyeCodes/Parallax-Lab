#!/usr/bin/env python3
"""Local HTTP server for Parallax Lab with Google Antigravity ConversationService bridge.

Serves the web/ studio frontend, hosts generated task scenes dynamically, and lets
users submit wallpaper generation requests directly to Antigravity so the agent
runs the full banana3-25d-parallax pipeline and streams progress back to the page.
"""

from __future__ import annotations

import argparse
import base64
import json
import mimetypes
import os
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
WEB_DIR = REPO_ROOT / "web"
TASKS_DIR = REPO_ROOT / "25d-tasks"
PYTHON_EXE = (
    REPO_ROOT / ".venv" / "Scripts" / "python.exe"
    if (REPO_ROOT / ".venv" / "Scripts" / "python.exe").is_file()
    else Path(sys.executable)
)

ASPECT_DIMENSIONS = {
    "9:16": (1080, 1920),
    "16:9": (1920, 1080),
    "2:3": (1080, 1620),
    "3:4": (1080, 1440),
    "1:1": (1080, 1080),
}

ALLOWED_FX = {"auto", "fairy_motes", "embers", "stars", "rain", "none"}
ALLOWED_MODELS = {"pro", "flash", "flash_lite"}
JOB_ID_RE = re.compile(r"^[A-Za-z0-9_-]{4,64}$")


def get_ag_config() -> dict[str, str]:
    return {
        "ls_address": os.environ.get("ANTIGRAVITY_LS_ADDRESS", "").strip(),
        "csrf_token": os.environ.get("ANTIGRAVITY_CSRF_TOKEN", "").strip(),
        "project_id": os.environ.get("ANTIGRAVITY_PROJECT_ID", "").strip(),
    }


def call_conversation_service(method: str, payload: dict[str, Any], timeout: float = 20.0) -> dict[str, Any]:
    cfg = get_ag_config()
    if not cfg["ls_address"] or not cfg["csrf_token"]:
        raise RuntimeError(
            "未检测到 Antigravity 服务环境变量（ANTIGRAVITY_LS_ADDRESS / ANTIGRAVITY_CSRF_TOKEN）。"
            "请从 Antigravity 内启动 studio_server.py。"
        )
    url = f"http://{cfg['ls_address']}/product.v1.ConversationService/{method}"
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Connect-Protocol-Version": "1",
            "x-antigravity-csrf-token": cfg["csrf_token"],
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            return json.loads(raw) if raw.strip() else {}
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Antigravity API HTTP {exc.code}: {body[:400]}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"无法连接到本地 Antigravity 服务: {exc.reason}") from exc


def parse_scene_js(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    text = path.read_text(encoding="utf-8-sig").strip()
    match = re.search(r"window\.parallaxScene\s*=\s*(\{.*\})\s*;?\s*$", text, re.S)
    if not match:
        return None
    try:
        return json.loads(match.group(1))
    except json.JSONDecodeError:
        return None


def rewrite_scene_urls(scene: dict[str, Any], base_url: str, scene_id: str) -> dict[str, Any]:
    prefix = base_url.rstrip("/") + "/" if base_url else ""
    out = dict(scene)
    out["id"] = scene_id
    out["baseUrl"] = prefix

    def fix(rel: str | None) -> str | None:
        if not rel:
            return rel
        if rel.startswith(("http://", "https://", "data:", "/")):
            return rel
        return prefix + rel.lstrip("/")

    out["backdrop"] = fix(scene.get("backdrop"))
    out["cover"] = fix("media/wallpaper.jpg")
    if scene.get("movie"):
        out["movie"] = fix(scene.get("movie"))
    out["downloads"] = {
        "lively": fix("media/lively-wallpaper.zip"),
        "html": fix("media/wallpaper.html"),
        "jpg": fix("media/wallpaper.jpg"),
        "movie": fix(scene.get("movie")) if scene.get("movie") else None,
    }
    out["layers"] = [
        {
            **layer,
            "src": fix(layer.get("src")),
            "thumb": fix(layer.get("thumb")),
        }
        for layer in scene.get("layers", [])
    ]
    return out


def list_available_scenes() -> list[dict[str, Any]]:
    scenes: list[dict[str, Any]] = []
    seen_titles: set[tuple[str, str]] = set()

    # 1. Dynamic generated scenes in 25d-tasks/*/output/site/scene.js (newest first)
    if TASKS_DIR.is_dir():
        task_dirs = sorted(
            [p for p in TASKS_DIR.iterdir() if p.is_dir() and JOB_ID_RE.match(p.name)],
            key=lambda p: p.name,
            reverse=True,
        )
        for task_dir in task_dirs:
            scene_js = task_dir / "output" / "site" / "scene.js"
            parsed = parse_scene_js(scene_js)
            if not parsed:
                continue
            item = rewrite_scene_urls(parsed, f"/scenes/{task_dir.name}", task_dir.name)
            meta_file = task_dir / "job_meta.json"
            if meta_file.is_file():
                try:
                    meta = json.loads(meta_file.read_text(encoding="utf-8"))
                    item["createdAt"] = meta.get("created_at")
                    item["prompt"] = meta.get("prompt")
                except json.JSONDecodeError:
                    pass
            scenes.append(item)
            seen_titles.add((item.get("title", ""), item.get("subject", "")))

    # 2. Featured built-in scene in web/scene.js (skip if already present with same title+subject)
    featured_raw = parse_scene_js(WEB_DIR / "scene.js")
    if featured_raw:
        key = (featured_raw.get("title", ""), featured_raw.get("subject", ""))
        if key not in seen_titles or not scenes:
            featured = rewrite_scene_urls(featured_raw, "", "featured")
            featured["featured"] = True
            scenes.append(featured)

    return scenes


def maybe_auto_package(task_dir: Path) -> bool:
    """If layers + scene_config exist but site hasn't been packaged yet, package it automatically."""
    site_scene = task_dir / "output" / "site" / "scene.js"
    if site_scene.is_file():
        return True
    cfg_path = task_dir / "scene_config.json"
    layers_dir = task_dir / "layers"
    if not cfg_path.is_file() or not layers_dir.is_dir():
        return False
    layer_pngs = list(layers_dir.glob("L*.png"))
    if len(layer_pngs) < 2:
        return False

    profile_path = task_dir / "profile.json"
    if not profile_path.is_file():
        meta = {}
        meta_file = task_dir / "job_meta.json"
        if meta_file.is_file():
            try:
                meta = json.loads(meta_file.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                pass
        prompts_data = {}
        prompts_file = task_dir / "prompts.json"
        if prompts_file.is_file():
            try:
                prompts_data = json.loads(prompts_file.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                pass
        layer_names = [
            str(item.get("name", f"图层 {idx + 1}"))
            for idx, item in enumerate(prompts_data.get("layers", []))
        ]
        fallback_profile = {
            "title": meta.get("title") or "AI 视差壁纸",
            "subtitle": "Generated by Antigravity",
            "subject": meta.get("subject") or "AI 创作",
            "description": meta.get("prompt") or "由 Antigravity 与 Nano Banana 3 生成的多层 2.5D 视差壁纸。",
            "layers": layer_names,
        }
        profile_path.write_text(json.dumps(fallback_profile, ensure_ascii=False, indent=2), encoding="utf-8")

    cmd = [
        str(PYTHON_EXE),
        str(REPO_ROOT / "scripts" / "build_wallpaper_site.py"),
        "--task",
        str(task_dir),
        "--profile",
        str(profile_path),
        "--out",
        str(task_dir / "output" / "site"),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    return res.returncode == 0 and site_scene.is_file()


def inspect_job(job_id: str, poll_ag: bool = True) -> dict[str, Any] | None:
    task_dir = TASKS_DIR / job_id
    meta_path = task_dir / "job_meta.json"
    if not meta_path.is_file():
        return None
    meta = json.loads(meta_path.read_text(encoding="utf-8"))

    # Inspect filesystem milestones
    clean_img = task_dir / "original_clean.png"
    prompts_json = task_dir / "prompts.json"
    layers_dir = task_dir / "layers"
    qa_layers = task_dir / "qa" / "qa_layers_composite.png"
    qa_video = task_dir / "qa" / "qa_video_keyframes.png"
    output_mp4 = task_dir / "output" / "parallax_25d_60fps.mp4"
    site_scene_js = task_dir / "output" / "site" / "scene.js"

    planned_layers = 0
    layer_names: list[str] = []
    if prompts_json.is_file():
        try:
            pdata = json.loads(prompts_json.read_text(encoding="utf-8"))
            pl = pdata.get("layers", [])
            planned_layers = len(pl)
            layer_names = [str(x.get("name", f"L{i+1}")) for i, x in enumerate(pl)]
        except json.JSONDecodeError:
            pass

    extracted_layers = sorted([p.name for p in layers_dir.glob("L*.png")]) if layers_dir.is_dir() else []

    # Query Antigravity ConversationService state
    ag_run_state = meta.get("last_run_state", "RUN_STATE_RUNNING")
    ag_summary = meta.get("last_summary", "")
    ag_update_time = meta.get("last_update_time", "")
    ag_error = None
    conv_id = meta.get("conversation_id")
    if poll_ag and conv_id and not site_scene_js.is_file():
        try:
            conv = call_conversation_service("GetConversation", {"conversationId": conv_id}, timeout=8.0)
            state_obj = conv.get("state") or {}
            ag_run_state = state_obj.get("runState", ag_run_state)
            ag_summary = state_obj.get("summary", ag_summary)
            ag_update_time = state_obj.get("updateTime", ag_update_time)
            meta["last_run_state"] = ag_run_state
            meta["last_summary"] = ag_summary
            meta["last_update_time"] = ag_update_time
            meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception as exc:
            ag_error = str(exc)

    # Check latest activity age (subagents run asynchronously while parent temporarily shows RUN_STATE_IDLE)
    now_ts = datetime.now().timestamp()
    latest_mtime = float(meta.get("created_epoch", 0))
    for p in task_dir.rglob("*"):
        if p.is_file() and p.name != "job_meta.json":
            try:
                latest_mtime = max(latest_mtime, p.stat().st_mtime)
            except OSError:
                pass
    if ag_update_time:
        try:
            iso = ag_update_time.replace("Z", "+00:00")
            latest_mtime = max(latest_mtime, datetime.fromisoformat(iso).timestamp())
        except ValueError:
            pass
    idle_seconds = max(0.0, now_ts - latest_mtime)

    # Safety fallback: if agent finished rendering/layers and became IDLE without running build_wallpaper_site.py
    if not site_scene_js.is_file() and ag_run_state == "RUN_STATE_IDLE" and output_mp4.is_file() and idle_seconds > 20:
        maybe_auto_package(task_dir)

    has_artwork = clean_img.is_file()
    has_prompts = prompts_json.is_file()
    has_all_layers = planned_layers > 0 and len(extracted_layers) >= planned_layers
    has_verify = qa_layers.is_file()
    has_video = output_mp4.is_file() and output_mp4.stat().st_size > 10_000
    has_site = site_scene_js.is_file()

    stages = [
        {"key": "artwork", "label": "原画生成与裁边", "done": has_artwork},
        {"key": "prompts", "label": f"景深分层设计{f'（{planned_layers} 层）' if planned_layers else ''}", "done": has_prompts},
        {
            "key": "layers",
            "label": (
                f"Nano Banana 3 并行 RGBA 拆层（{len(extracted_layers)}/{planned_layers}）"
                if planned_layers
                else "Nano Banana 3 并行 RGBA 拆层"
            ),
            "done": has_all_layers or has_verify,
        },
        {"key": "verify", "label": "Alpha 透明通道校验", "done": has_verify},
        {"key": "render", "label": "60fps 2.5D 视差渲染", "done": has_video},
        {"key": "package", "label": "壁纸站点与全平台包导出", "done": has_site},
    ]

    # Determine current active stage & overall status
    done_count = sum(1 for s in stages if s["done"])
    waiting_subagents = False
    if has_site:
        status = "completed"
        progress = 100
        active_stage = None
    elif ag_run_state == "RUN_STATE_CANCELLING":
        status = "cancelled"
        progress = int(round((done_count / len(stages)) * 100))
        active_stage = None
    elif ag_run_state == "RUN_STATE_IDLE" and done_count < len(stages) and idle_seconds > 300:
        # Only mark incomplete after 5 minutes of zero parent or filesystem activity
        status = "incomplete"
        progress = int(round((done_count / len(stages)) * 100))
        active_stage = next((s["key"] for s in stages if not s["done"]), None)
    else:
        status = "running"
        waiting_subagents = ag_run_state == "RUN_STATE_IDLE"
        layer_frac = (len(extracted_layers) / planned_layers) if planned_layers else 0.0
        progress = min(96, int(round(((done_count + (0.5 * layer_frac if not has_all_layers else 0.25)) / len(stages)) * 100)))
        active_stage = next((s["key"] for s in stages if not s["done"]), None)

    scene_data = None
    if has_site:
        parsed = parse_scene_js(site_scene_js)
        if parsed:
            scene_data = rewrite_scene_urls(parsed, f"/scenes/{job_id}", job_id)

    previews: dict[str, str] = {}
    if has_artwork:
        previews["artwork"] = f"/tasks/{job_id}/original_clean.png"
    if has_verify:
        previews["layersQa"] = f"/tasks/{job_id}/qa/qa_layers_composite.png"
    if qa_video.is_file():
        previews["videoQa"] = f"/tasks/{job_id}/qa/qa_video_keyframes.png"

    return {
        "id": job_id,
        "title": meta.get("title") or "AI 视差壁纸",
        "subject": meta.get("subject") or "",
        "prompt": meta.get("prompt") or "",
        "aspectRatio": meta.get("aspect_ratio") or "9:16",
        "fx": meta.get("fx") or "auto",
        "model": meta.get("model") or "pro",
        "hasUploadedImage": bool(meta.get("uploaded_image")),
        "createdAt": meta.get("created_at"),
        "conversationId": conv_id,
        "agRunState": ag_run_state,
        "waitingSubagents": waiting_subagents,
        "agError": ag_error,
        "status": status,
        "progress": progress,
        "activeStage": active_stage,
        "stages": stages,
        "layerNames": layer_names,
        "previews": previews,
        "scene": scene_data,
    }


def list_jobs(limit: int = 12) -> list[dict[str, Any]]:
    if not TASKS_DIR.is_dir():
        return []
    dirs = sorted(
        [p for p in TASKS_DIR.iterdir() if p.is_dir() and (p / "job_meta.json").is_file()],
        key=lambda p: p.name,
        reverse=True,
    )
    out = []
    for idx, d in enumerate(dirs[:limit]):
        info = inspect_job(d.name, poll_ag=(idx < 2))
        if info:
            out.append(info)
    return out


def build_agent_prompt(
    job_id: str,
    user_prompt: str,
    title: str,
    subject: str,
    aspect_ratio: str,
    fx: str,
    uploaded_image: Path | None,
) -> str:
    width, height = ASPECT_DIMENSIONS.get(aspect_ratio, (1080, 1920))
    task_dir = (TASKS_DIR / job_id).resolve()
    py = str(PYTHON_EXE)
    repo = str(REPO_ROOT)

    fx_instruction = (
        "Choose the best atmospheric FX (`fairy_motes`, `embers`, `stars`, `rain`, or `none`) matching the scene mood."
        if fx == "auto"
        else f"Set `fx.type` in `scene_config.json` to `\"{fx}\"`."
    )

    if uploaded_image:
        step1_instruction = (
            f"The user uploaded a reference image already saved at:\n"
            f"`{uploaded_image}`\n"
            f"Use this exact image as the source image (do NOT generate a new base artwork unless the user prompt explicitly asks to restyle it). "
            f"Run `init_task.py` on it with `--timestamp {job_id}`."
        )
    else:
        step1_instruction = (
            f"Generate a breathtaking, borderless, full-bleed `{aspect_ratio}` base illustration matching the user's wallpaper request below "
            f"using `invoke_subagent` (`TypeName: \"image-generator\"`). Design it with 3–5 clear physical depth planes (far background, midground, "
            f"hero subject, extreme foreground framing), NO borders/frames/watermarks/text/static rain streaks. "
            f"Then run `init_task.py` on that generated image with `--timestamp {job_id}`."
        )

    return f"""You are executing an automated **Parallax Lab** wallpaper generation job triggered from the local web studio.

### User Request
- **Job ID**: `{job_id}`
- **Target Task Directory**: `{task_dir}`
- **Wallpaper Prompt**: {user_prompt}
- **Preferred Title**: {title or "(auto-create a poetic Chinese title + English subtitle)"}
- **Subject Tag**: {subject or "(auto-create a concise 2–6 char Chinese subject tag)"}
- **Aspect Ratio**: `{aspect_ratio}` (render target `{width}x{height}`)
- **Atmospheric FX**: `{fx}` ({fx_instruction})

### Mandatory End-to-End Execution Steps
First read `{repo}\\SKILL.md` and `{repo}\\references\\prompting-and-depth-guide.md`, then execute every step without pausing for confirmation:

1. **Source Artwork & Task Init**:
   {step1_instruction}
   Command:
   `& "{py}" "{repo}\\scripts\\init_task.py" --image "<source-image-path>" --base-dir "{TASKS_DIR}" --timestamp "{job_id}"`

2. **Dynamic Depth Analysis & Prompt Saving**:
   Visually inspect `{task_dir}\\original_clean.png`, dynamically choose 3–6 real spatial depth planes, and save BOTH `{task_dir}\\prompts.md` and `{task_dir}\\prompts.json`.

3. **Parallel Native RGBA Layer Extraction**:
   Launch one `invoke_subagent` (`TypeName: "image-generator"`) per layer IN PARALLEL using `{task_dir}\\original_clean.png` as the pixel-locked reference and exact aspect ratio `{aspect_ratio}`.
   NEVER mention green screen or solid-color fallback; strictly request 100% true transparent alpha PNGs for `L2..LN`.
   Save layers as `{task_dir}\\layers\\L1.png` .. `LN.png` (convert `.jpg` to `.png` if L1 is JPEG).

4. **Alpha & Alignment Verification**:
   Run:
   `& "{py}" "{repo}\\scripts\\verify_layers.py" --task-dir "{task_dir}"`
   Visually inspect `{task_dir}\\qa\\qa_layers_composite.png` to confirm crisp RGBA transparency and painter's order.

5. **60fps 2.5D Parallax Video Render**:
   Write `{task_dir}\\scene_config.json` with `width: {width}`, `height: {height}`, `fps: 60`, `duration: 8.0`, `output_name: "parallax_25d_60fps.mp4"`, well-tuned Z-depths, camera sweep, subtle layer micro-motion, and FX.
   Run:
   `& "{py}" "{repo}\\scripts\\render_25d_parallax.py" --config "{task_dir}\\scene_config.json"`

6. **Export Web Studio Scene & Offline Wallpapers (CRITICAL — the web page polls for this!)**:
   Write `{task_dir}\\profile.json` with UTF-8 JSON:
   ```json
   {{
     "title": "<concise poetic Chinese title>",
     "subtitle": "<short English subtitle>",
     "subject": "<short Chinese subject tag>",
     "description": "<1-2 sentence vivid Chinese description of the parallax scene>",
     "layers": ["<L1 Chinese name>", "<L2 Chinese name>", "..."]
   }}
   ```
   Then run:
   `& "{py}" "{repo}\\scripts\\build_wallpaper_site.py" --task "{task_dir}" --profile "{task_dir}\\profile.json" --out "{task_dir}\\output\\site"`

7. **Verify Final Output**:
   Confirm `{task_dir}\\output\\site\\scene.js`, `lively-wallpaper.zip`, `wallpaper.html`, `wallpaper.jpg`, and `scene.mp4` all exist, and finish cleanly.
"""


def save_uploaded_image(task_dir: Path, data_url: str) -> Path:
    match = re.match(r"^data:image/(png|jpeg|jpg|webp);base64,(.+)$", data_url.strip(), re.I | re.S)
    if not match:
        raise ValueError("不支持的图片格式，请上传 PNG、JPG 或 WebP 图片。")
    ext = match.group(1).lower()
    if ext == "jpeg":
        ext = "jpg"
    raw = base64.b64decode(match.group(2))
    if len(raw) > 15 * 1024 * 1024:
        raise ValueError("上传图片不能超过 15 MB。")
    out_path = task_dir / f"uploaded_input.{ext}"
    out_path.write_bytes(raw)
    return out_path


def safe_resolve_under(base: Path, rel_parts: list[str]) -> Path | None:
    try:
        candidate = (base.joinpath(*rel_parts)).resolve()
        candidate.relative_to(base.resolve())
        return candidate
    except (ValueError, OSError):
        return None


class StudioHandler(BaseHTTPRequestHandler):
    server_version = "ParallaxLabStudio/1.0"

    def log_message(self, fmt: str, *args: Any) -> None:
        sys.stderr.write(f"[studio] {self.address_string()} - {fmt % args}\n")

    def send_json(self, status: int, data: Any) -> None:
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def serve_file(self, path: Path, cache_control: str = "no-cache") -> None:
        if not path.is_file():
            self.send_error(HTTPStatus.NOT_FOUND, "File not found")
            return
        ctype, _ = mimetypes.guess_type(str(path))
        if path.suffix.lower() == ".webp":
            ctype = "image/webp"
        elif path.suffix.lower() == ".js":
            ctype = "application/javascript; charset=utf-8"
        elif path.suffix.lower() == ".css":
            ctype = "text/css; charset=utf-8"
        elif path.suffix.lower() == ".html":
            ctype = "text/html; charset=utf-8"
        elif not ctype:
            ctype = "application/octet-stream"

        data = path.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", cache_control)
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:
        parsed = urllib.parse.urlsplit(self.path)
        path = urllib.parse.unquote(parsed.path)

        # API endpoints
        if path == "/api/status":
            cfg = get_ag_config()
            self.send_json(
                HTTPStatus.OK,
                {
                    "ok": True,
                    "connected": bool(cfg["ls_address"] and cfg["csrf_token"]),
                    "projectId": cfg["project_id"],
                    "scenes": list_available_scenes(),
                    "jobs": list_jobs(),
                },
            )
            return

        if path.startswith("/api/jobs/"):
            job_id = path[len("/api/jobs/"):].strip("/")
            if not JOB_ID_RE.match(job_id):
                self.send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "无效的 job_id"})
                return
            info = inspect_job(job_id, poll_ag=True)
            if not info:
                self.send_json(HTTPStatus.NOT_FOUND, {"ok": False, "error": "任务不存在"})
                return
            self.send_json(HTTPStatus.OK, {"ok": True, "job": info})
            return

        # Dynamic generated scene static files: /scenes/<job_id>/<rel...>
        if path.startswith("/scenes/"):
            parts = [p for p in path[len("/scenes/"):].split("/") if p]
            if len(parts) >= 2 and JOB_ID_RE.match(parts[0]):
                site_dir = TASKS_DIR / parts[0] / "output" / "site"
                target = safe_resolve_under(site_dir, parts[1:])
                if target:
                    self.serve_file(target)
                    return
            self.send_error(HTTPStatus.NOT_FOUND, "Scene asset not found")
            return

        # Live intermediate task previews: /tasks/<job_id>/<original_clean.png | qa/...>
        if path.startswith("/tasks/"):
            parts = [p for p in path[len("/tasks/"):].split("/") if p]
            if len(parts) >= 2 and JOB_ID_RE.match(parts[0]):
                allowed_top = {"original_clean.png", "qa", "layers"}
                if parts[1] in allowed_top:
                    target = safe_resolve_under(TASKS_DIR / parts[0], parts[1:])
                    if target:
                        self.serve_file(target, cache_control="no-store")
                        return
            self.send_error(HTTPStatus.NOT_FOUND, "Task preview not found")
            return

        # Default web/ static files
        rel = "index.html" if path in ("", "/") else path.lstrip("/")
        target = safe_resolve_under(WEB_DIR, rel.split("/"))
        if target and target.is_file():
            self.serve_file(target)
            return
        self.send_error(HTTPStatus.NOT_FOUND, "Not found")

    def do_POST(self) -> None:
        parsed = urllib.parse.urlsplit(self.path)
        path = urllib.parse.unquote(parsed.path)
        if path != "/api/generate":
            self.send_json(HTTPStatus.NOT_FOUND, {"ok": False, "error": "Unknown API endpoint"})
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 25 * 1024 * 1024:
                self.send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "请求体大小无效"})
                return
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
        except Exception as exc:
            self.send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": f"JSON 解析失败: {exc}"})
            return

        user_prompt = str(payload.get("prompt", "")).strip()
        title = str(payload.get("title", "")).strip()[:40]
        subject = str(payload.get("subject", "")).strip()[:20]
        aspect_ratio = str(payload.get("aspectRatio", "9:16")).strip()
        fx = str(payload.get("fx", "auto")).strip()
        model = str(payload.get("model", "pro")).strip()
        image_data_url = payload.get("imageDataUrl")

        if not user_prompt and not image_data_url:
            self.send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "请填写壁纸创意描述，或上传一张参考图。"})
            return
        if aspect_ratio not in ASPECT_DIMENSIONS:
            aspect_ratio = "9:16"
        if fx not in ALLOWED_FX:
            fx = "auto"
        if model not in ALLOWED_MODELS:
            model = "pro"

        cfg = get_ag_config()
        if not cfg["ls_address"] or not cfg["csrf_token"]:
            self.send_json(
                HTTPStatus.SERVICE_UNAVAILABLE,
                {
                    "ok": False,
                    "error": "当前服务未连接到 Antigravity 环境（缺少 ANTIGRAVITY_LS_ADDRESS / ANTIGRAVITY_CSRF_TOKEN）。请通过 Antigravity 启动 studio_server.py。",
                },
            )
            return

        job_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        task_dir = TASKS_DIR / job_id
        suffix = 1
        while task_dir.exists():
            job_id = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{suffix}"
            task_dir = TASKS_DIR / job_id
            suffix += 1
        task_dir.mkdir(parents=True, exist_ok=True)

        uploaded_path: Path | None = None
        if isinstance(image_data_url, str) and image_data_url.strip():
            try:
                uploaded_path = save_uploaded_image(task_dir, image_data_url)
            except Exception as exc:
                self.send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": str(exc)})
                return

        if not user_prompt and uploaded_path:
            user_prompt = "基于用户上传的图片进行原生 RGBA 分层并生成完整 2.5D 视差壁纸。"

        agent_prompt = build_agent_prompt(
            job_id=job_id,
            user_prompt=user_prompt,
            title=title,
            subject=subject,
            aspect_ratio=aspect_ratio,
            fx=fx,
            uploaded_image=uploaded_path,
        )

        conv_title = f"Parallax Lab · {title or user_prompt[:18]}"
        create_req: dict[str, Any] = {
            "title": conv_title,
            "model": model,
            "tags": ["parallax-lab", "wallpaper-generator"],
            "prompt": [{"text": agent_prompt}],
        }
        if cfg["project_id"]:
            create_req["projectId"] = cfg["project_id"]

        try:
            created = call_conversation_service("CreateConversation", create_req, timeout=20.0)
            conv_obj = created.get("conversation") or created
            conv_id = conv_obj.get("id", "")
            if not conv_id:
                raise RuntimeError(f"Antigravity 未返回 conversation id: {created}")
        except Exception as exc:
            self.send_json(HTTPStatus.BAD_GATEWAY, {"ok": False, "error": str(exc)})
            return

        now = datetime.now()
        meta = {
            "job_id": job_id,
            "title": title or user_prompt[:16],
            "subject": subject or "AI 创作",
            "prompt": user_prompt,
            "aspect_ratio": aspect_ratio,
            "fx": fx,
            "model": model,
            "uploaded_image": str(uploaded_path) if uploaded_path else None,
            "conversation_id": conv_id,
            "created_at": now.strftime("%Y-%m-%d %H:%M:%S"),
            "created_epoch": now.timestamp(),
            "last_run_state": "RUN_STATE_RUNNING",
        }
        (task_dir / "job_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

        job_info = inspect_job(job_id, poll_ag=False)
        self.send_json(HTTPStatus.ACCEPTED, {"ok": True, "job": job_info})


def main() -> None:
    parser = argparse.ArgumentParser(description="Start Parallax Lab Studio server with Antigravity bridge.")
    parser.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8787, help="Bind port (default: 8787)")
    args = parser.parse_args()

    cfg = get_ag_config()
    connected = bool(cfg["ls_address"] and cfg["csrf_token"])
    server = ThreadingHTTPServer((args.host, args.port), StudioHandler)
    print(f"Parallax Lab Studio running at http://{args.host}:{args.port}/", flush=True)
    print(f"Antigravity bridge: {'CONNECTED' if connected else 'OFFLINE (static preview only)'}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
