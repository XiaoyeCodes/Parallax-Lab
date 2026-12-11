#!/usr/bin/env python3
"""Local HTTP server for Parallax Lab with Google Antigravity ConversationService bridge.

Supports a two-phase human-in-the-loop workflow:
  Phase 1 (Draft & Review):
    - POST /api/generate          -> generates a draft for text input, or starts production with an uploaded original
    - POST /api/jobs/<id>/revise  -> edits a chosen draft version per user feedback (drafts/v2.png...)
  Phase 2 (2.5D Parallax Production):
    - POST /api/jobs/<id>/approve -> locks the approved draft and runs full RGBA splitting,
                                     60fps 2.5D rendering, and wallpaper site export.
"""

from __future__ import annotations

import argparse
import base64
import json
import mimetypes
import os
import re
import shutil
import subprocess
import sys
import threading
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
DRAFT_FILE_RE = re.compile(r"^v(\d+)\.(png|jpg|jpeg|webp)$", re.I)
RESERVE_LOCK = threading.Lock()
JOB_LOCKS = [threading.Lock() for _ in range(32)]


def write_job_meta(path: Path, meta: dict[str, Any]) -> None:
    # All writers hold this job's lock. Gallery reads can continue during dispatch.
    pending = path.with_suffix(".tmp")
    pending.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    pending.replace(path)


def reserve_submission(key: str) -> Path:
    """Retries of one form submission reuse its directory, including after a restart."""
    with RESERVE_LOCK:
        if key:
            previous = next(TASKS_DIR.glob(f"*/.submission-{key}"), None)
            if previous:
                return previous.parent
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        suffix = 0
        while True:
            path = TASKS_DIR / (f"{stamp}_{suffix}" if suffix else stamp)
            try:
                path.mkdir(parents=True)
                break
            except FileExistsError:
                suffix += 1
        if key:
            (path / f".submission-{key}").touch()
        return path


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


def rewrite_scene_urls(scene: dict[str, Any], base_url: str, scene_id: str, asset_root: Path | None = None) -> dict[str, Any]:
    prefix = base_url.rstrip("/") + "/" if base_url else ""
    out = dict(scene)
    out["id"] = scene_id
    out["baseUrl"] = prefix

    def fix(rel: str | None, bust: bool = False) -> str | None:
        if not rel:
            return rel
        if rel.startswith(("http://", "https://", "data:", "/")):
            return rel
        clean = rel.lstrip("/")
        url = prefix + clean
        if bust and asset_root is not None:
            fp = asset_root / clean
            if fp.is_file():
                try:
                    url = f"{url}?v={int(fp.stat().st_mtime * 1000)}"
                except OSError:
                    pass
        return url

    out["backdrop"] = fix(scene.get("backdrop"), bust=True)
    out["cover"] = fix("media/wallpaper.jpg", bust=True)
    if scene.get("movie"):
        out["movie"] = fix(scene.get("movie"), bust=True)
    out["downloads"] = {
        "lively": fix("media/lively-wallpaper.zip", bust=True),
        "html": fix("media/wallpaper.html", bust=True),
        "jpg": fix("media/wallpaper.jpg", bust=True),
        "movie": fix(scene.get("movie"), bust=True) if scene.get("movie") else None,
    }
    out["layers"] = [
        {
            **layer,
            "src": fix(layer.get("src"), bust=True),
            "thumb": fix(layer.get("thumb"), bust=True),
        }
        for layer in scene.get("layers", [])
    ]
    return out


def list_available_scenes() -> list[dict[str, Any]]:
    scenes: list[dict[str, Any]] = []
    seen_titles: set[tuple[str, str]] = set()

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
            item = rewrite_scene_urls(parsed, f"/scenes/{task_dir.name}", task_dir.name, asset_root=task_dir / "output" / "site")
            item["deletable"] = True
            cfg_file = task_dir / "scene_config.json"
            if cfg_file.is_file():
                try:
                    cfg_layers = json.loads(cfg_file.read_text(encoding="utf-8")).get("layers", [])
                    for idx, lyr in enumerate(item.get("layers", [])):
                        if idx < len(cfg_layers):
                            if not lyr.get("file"):
                                lyr["file"] = cfg_layers[idx].get("file")
                            if "blur_sigma" not in lyr and cfg_layers[idx].get("blur_sigma"):
                                lyr["blur_sigma"] = cfg_layers[idx].get("blur_sigma")
                            if "motion" not in lyr and cfg_layers[idx].get("motion"):
                                lyr["motion"] = cfg_layers[idx].get("motion")
                except json.JSONDecodeError:
                    pass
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

    featured_raw = parse_scene_js(WEB_DIR / "scene.js")
    if featured_raw:
        key = (featured_raw.get("title", ""), featured_raw.get("subject", ""))
        if key not in seen_titles or not scenes:
            featured = rewrite_scene_urls(featured_raw, "", "featured")
            featured["featured"] = True
            featured["deletable"] = False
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


def scan_drafts(task_dir: Path, job_id: str, meta: dict[str, Any]) -> list[dict[str, Any]]:
    drafts_dir = task_dir / "drafts"
    notes_by_ver = {int(item["version"]): item for item in meta.get("draft_notes", []) if "version" in item}
    found: dict[int, Path] = {}
    if drafts_dir.is_dir():
        for p in drafts_dir.iterdir():
            if not p.is_file():
                continue
            m = DRAFT_FILE_RE.match(p.name)
            if not m:
                continue
            try:
                # Uploaded v1 is written in full before its metadata is published.
                if p.stat().st_size < 4096 and str(p) != meta.get("uploaded_image"):
                    continue
            except OSError:
                continue
            ver = int(m.group(1))
            # Prefer png if multiple extensions exist for same version
            if ver not in found or p.suffix.lower() == ".png":
                found[ver] = p

    drafts: list[dict[str, Any]] = []
    for ver in sorted(found.keys()):
        p = found[ver]
        note = notes_by_ver.get(ver, {})
        drafts.append({
            "version": ver,
            "file": p.name,
            "url": f"/tasks/{job_id}/drafts/{p.name}",
            "feedback": note.get("feedback") or "",
            "createdAt": note.get("created_at") or "",
        })
    return drafts


def inspect_job(job_id: str, poll_ag: bool = True) -> dict[str, Any] | None:
    task_dir = TASKS_DIR / job_id
    meta_path = task_dir / "job_meta.json"
    if not meta_path.is_file():
        return None
    meta = json.loads(meta_path.read_text(encoding="utf-8"))

    phase = meta.get("phase") or "parallax"  # "draft" | "parallax"
    expected_draft_ver = int(meta.get("expected_draft_version", 1))
    drafts = scan_drafts(task_dir, job_id, meta)
    latest_draft = drafts[-1] if drafts else None
    draft_ready = any(d["version"] >= expected_draft_ver for d in drafts)

    # Filesystem milestones for Phase 2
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

    # Query Antigravity ConversationService state for the active conversation
    active_conv_id = meta.get("conversation_id")
    ag_run_state = meta.get("last_run_state", "RUN_STATE_RUNNING")
    ag_summary = meta.get("last_summary", "")
    ag_update_time = meta.get("last_update_time", "")
    ag_error = None

    need_poll = (
        poll_ag
        and bool(active_conv_id)
        and not site_scene_js.is_file()
        and not (phase == "draft" and draft_ready)
    )
    if need_poll:
        try:
            conv = call_conversation_service("GetConversation", {"conversationId": active_conv_id}, timeout=8.0)
            state_obj = conv.get("state") or {}
            ag_run_state = state_obj.get("runState", ag_run_state)
            ag_summary = state_obj.get("summary", ag_summary)
            ag_update_time = state_obj.get("updateTime", ag_update_time)
            with JOB_LOCKS[hash(job_id) % len(JOB_LOCKS)]:
                latest = json.loads(meta_path.read_text(encoding="utf-8"))
                if latest.get("conversation_id") != active_conv_id or latest.get("phase") != meta.get("phase"):
                    return inspect_job(job_id, poll_ag=False)
                updates = dict(last_run_state=ag_run_state, last_summary=ag_summary, last_update_time=ag_update_time)
                if any(latest.get(k) != v for k, v in updates.items()):
                    write_job_meta(meta_path, {**latest, **updates})
        except Exception as exc:
            ag_error = str(exc)

    now_ts = datetime.now().timestamp()
    latest_mtime = float(meta.get("phase_started_epoch") or meta.get("created_epoch") or 0)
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

    # Safety fallback in Phase 2
    if phase == "parallax" and not site_scene_js.is_file() and ag_run_state == "RUN_STATE_IDLE" and output_mp4.is_file() and idle_seconds > 20:
        maybe_auto_package(task_dir)

    has_artwork = clean_img.is_file() or (draft_ready and (phase == "draft" or bool(meta.get("approved_version"))))
    has_prompts = prompts_json.is_file()
    has_all_layers = planned_layers > 0 and len(extracted_layers) >= planned_layers
    has_verify = qa_layers.is_file()
    has_video = output_mp4.is_file() and output_mp4.stat().st_size > 10_000
    has_site = site_scene_js.is_file()

    if phase == "draft":
        draft_label = (
            f"原画底图生成（v{expected_draft_ver} 待确认）"
            if draft_ready
            else f"原画底图生成中（v{expected_draft_ver}）"
        )
    else:
        approved_v = meta.get("approved_version")
        draft_label = ("已采用上传原图" if meta.get("uploaded_image") and approved_v == 1
                       else f"原画底图已确认{f'（v{approved_v}）' if approved_v else ''}")

    stages = [
        {"key": "artwork", "label": draft_label, "done": has_artwork},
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

    done_count = sum(1 for s in stages if s["done"])
    waiting_subagents = False

    if has_site:
        status = "completed"
        progress = 100
        active_stage = None
    elif phase == "draft":
        if draft_ready:
            status = "awaiting_approval"
            progress = 18
            active_stage = None
        elif ag_run_state == "RUN_STATE_CANCELLING":
            status = "cancelled"
            progress = 5
            active_stage = None
        elif ag_run_state == "RUN_STATE_IDLE" and idle_seconds > 240:
            status = "incomplete"
            progress = 8
            active_stage = "artwork"
        else:
            status = "draft_generating"
            waiting_subagents = ag_run_state == "RUN_STATE_IDLE"
            progress = 10
            active_stage = "artwork"
    else:
        if ag_run_state == "RUN_STATE_CANCELLING":
            status = "cancelled"
            progress = int(round((done_count / len(stages)) * 100))
            active_stage = None
        elif ag_run_state == "RUN_STATE_IDLE" and done_count < len(stages) and idle_seconds > 300:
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
            scene_data = rewrite_scene_urls(parsed, f"/scenes/{job_id}", job_id, asset_root=task_dir / "output" / "site")

    previews: dict[str, str] = {}
    if latest_draft:
        previews["artwork"] = latest_draft["url"]
    elif clean_img.is_file():
        previews["artwork"] = f"/tasks/{job_id}/original_clean.png"
    if has_verify:
        previews["layersQa"] = f"/tasks/{job_id}/qa/qa_layers_composite.png"
    if qa_video.is_file():
        previews["videoQa"] = f"/tasks/{job_id}/qa/qa_video_keyframes.png"

    return {
        "id": job_id,
        "phase": phase,
        "title": meta.get("title") or "AI 视差壁纸",
        "subject": meta.get("subject") or "",
        "prompt": meta.get("prompt") or "",
        "aspectRatio": meta.get("aspect_ratio") or "9:16",
        "fx": meta.get("fx") or "auto",
        "model": meta.get("model") or "pro",
        "hasUploadedImage": bool(meta.get("uploaded_image")),
        "createdAt": meta.get("created_at"),
        "conversationId": active_conv_id,
        "agRunState": ag_run_state,
        "waitingSubagents": waiting_subagents,
        "agError": ag_error,
        "status": status,
        "progress": progress,
        "activeStage": active_stage,
        "stages": stages,
        "layerNames": layer_names,
        "drafts": drafts,
        "expectedDraftVersion": expected_draft_ver,
        "approvedVersion": meta.get("approved_version"),
        "previews": previews,
        "scene": scene_data,
        "deletable": True,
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


def build_draft_prompt(
    job_id: str,
    user_prompt: str,
    aspect_ratio: str,
    version: int,
    base_draft_path: Path | None = None,
    feedback: str = "",
) -> str:
    task_dir = (TASKS_DIR / job_id).resolve()
    target_path = task_dir / "drafts" / f"v{version}.png"
    py = str(PYTHON_EXE)

    if base_draft_path and feedback:
        mode_block = f"""### Task: Revise Existing Base Artwork (Draft v{version})
- **Reference Image to Edit**: `{base_draft_path}`
- **Original Creative Prompt**: {user_prompt}
- **User's Requested Changes**: {feedback}

Call `invoke_subagent` (`TypeName: "image-generator"`) ONCE using `{base_draft_path}` as the reference image, keeping the overall composition, aspect ratio `{aspect_ratio}`, and strong multi-plane 2.5D depth structure while accurately applying every modification requested by the user above.
Ensure the output remains borderless, full-bleed, with NO white/black frames, NO text/watermarks, and NO static baked-in rain streaks."""
    else:
        mode_block = f"""### Task: Generate Initial Base Artwork Only (Draft v{version})
- **User Wallpaper Description**: {user_prompt}
- **Aspect Ratio**: `{aspect_ratio}`

Call `invoke_subagent` (`TypeName: "image-generator"`) ONCE to create a breathtaking, borderless, full-bleed `{aspect_ratio}` key-visual artwork tailored for future 2.5D parallax decomposition:
- Include 3–5 clear physical depth planes (far sky/horizon, midground environment, hero subject, and near foreground framing elements).
- Full-bleed edge-to-edge: NO borders, NO frames, NO text, NO signatures, NO watermarks, NO static painted rain streaks."""

    return f"""You are executing **Phase 1 (Base Artwork Draft Only)** for Parallax Lab job `{job_id}`.

**IMPORTANT**: Do NOT split layers, do NOT run `verify_layers.py`, do NOT render video yet! The user wants to visually inspect and approve this base artwork first.

{mode_block}

### Mandatory Save Step (Atomic PNG Save)
Once `image-generator` replies with the saved image path, convert/save it atomically as `{target_path}` using Python so the web UI can display it immediately:

```powershell
& "{py}" -c "from pathlib import Path; from PIL import Image; dst = Path(r'{target_path}'); dst.parent.mkdir(parents=True, exist_ok=True); tmp = dst.with_suffix('.tmp.png'); Image.open(r'<GENERATED_IMAGE_PATH>').convert('RGB').save(tmp); tmp.replace(dst)"
```

Verify `{target_path}` exists and finish immediately.
"""


def build_parallax_prompt(
    job_id: str,
    user_prompt: str,
    title: str,
    subject: str,
    aspect_ratio: str,
    fx: str,
    approved_image: Path,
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

    return f"""You are executing **Phase 2 (Approved Artwork → Full 2.5D Parallax Wallpaper Production)** for Parallax Lab job `{job_id}`.

### Approved Source Artwork & Settings
- **Approved Base Image (DO NOT regenerate base artwork!)**: `{approved_image}`
- **Target Task Directory**: `{task_dir}`
- **Original Description**: {user_prompt}
- **Preferred Title**: {title or "(auto-create a poetic Chinese title + English subtitle)"}
- **Subject Tag**: {subject or "(auto-create a concise 2–6 char Chinese subject tag)"}
- **Aspect Ratio**: `{aspect_ratio}` (render target `{width}x{height}`)
- **Atmospheric FX**: `{fx}` ({fx_instruction})

### Mandatory End-to-End Execution Steps
First read `{repo}\\SKILL.md` and `{repo}\\references\\prompting-and-depth-guide.md`, then execute every step using `{approved_image}` directly without pausing:

1. **Initialize Task from Approved Image**:
   `& "{py}" "{repo}\\scripts\\init_task.py" --image "{approved_image}" --base-dir "{TASKS_DIR}" --timestamp "{job_id}"`

2. **Dynamic Depth Analysis & Prompt Saving (True 2.5D Depth Rules!)**:
   Visually inspect `{task_dir}\\original_clean.png`, choose the cleanest real depth planes (**typically 5 layers** for scenic/aerial/city scenes, or 4–5 layers for portraits), and save BOTH `{task_dir}\\prompts.md` and `{task_dir}\\prompts.json`.
   - **CRITICAL DEPTH SEPARATION RULES (never make flat "pancake" scenes!)**:
     - For aerial / landscape / cityscape scenes, **NEVER merge far sky/horizon and mid-far terrain/valley/city into one flat L1**! Always separate `L1` (Far Sky, Sun/Moon, Clouds & Far Horizon Ridge) from `L2` (Mid-Far Terrain, Valley, River, or Cityscape).
     - Ensure at least one midground overlap plane (`L3`: drifting clouds, holographic rings, foliage, architecture, or mist) passes behind/around the hero subject to provide strong visual parallax anchors.
     - Keep the **Hero Subject** cleanly forward at **`z = 720–840`** (never buried at `z >= 960` behind faint corner particles that steal the parallax range!).
     - Place near foreground framing elements (petals, leaves, wind ribbons, bokeh, railings) at **`z = 520–600`**.

3. **Parallel Native RGBA Layer Extraction**:
   Launch one `invoke_subagent` (`TypeName: "image-generator"`) per layer IN PARALLEL using `{task_dir}\\original_clean.png` as the pixel-locked reference and exact aspect ratio `{aspect_ratio}`.
   NEVER mention green screen or solid-color fallback; strictly request 100% true transparent alpha PNGs for `L2..LN`.
   Save layers as `{task_dir}\\layers\\L1.png` .. `LN.png` (convert `.jpg` to `.png` if L1 is JPEG).

4. **Alpha & Alignment Verification**:
   `& "{py}" "{repo}\\scripts\\verify_layers.py" --task-dir "{task_dir}"`
   Visually inspect `{task_dir}\\qa\\qa_layers_composite.png` to confirm crisp RGBA transparency and painter's order.

5. **60fps 2.5D Parallax Video Render + Automatic Multi-Z Fine-Grained Element Splitting**:
   Write `{task_dir}\\scene_config.json` with `width: {width}`, `height: {height}`, `fps: 60`, `duration: 8.0`, `output_name: "parallax_25d_60fps.mp4"`, and dramatic depth contrast:
   - `L1` (Far Sky/Horizon): `z = 2800–3200`, `blur_sigma: 0.75` (subtle atmospheric depth-of-field so the hero pops sharply!)
   - `L2` (Mid-Far Terrain/City): `z = 1950–2150`, `blur_sigma: 0.25`
   - `L3` (Midground Clouds/Props/Hologram): `z = 1350–1500` with gentle drift or glow pulse
   - `L4` (Hero Subject): `z = 740–840` with natural living micro-motion (e.g. `bob_y: 8–11`, subtle `rot_deg: 0.6–0.9`)
   - `L5` (Near Foreground Framing): `z = 520–580` with opposing gentle drift
   Also write `{task_dir}\\profile.json` FIRST with UTF-8 JSON:
   ```json
   {{
     "title": "<concise poetic Chinese title>",
     "subtitle": "<short English subtitle>",
     "subject": "<short Chinese subject tag>",
     "description": "<1-2 sentence vivid Chinese description of the parallax scene>",
     "layers": ["<L1 Chinese name>", "<L2 Chinese name>", "..."]
   }}
   ```
   Then run the **automatic multi-Z element splitter** so disconnected atmospheric elements (such as far clouds vs mid clouds vs near foreground clouds, or far vs near floating petals/lanterns/notes) are automatically separated into independent Z-depth sub-layers at zero extra API cost:
   `& "{py}" "{repo}\\scripts\\split_layer_islands.py" --task-dir "{task_dir}" --auto`
   Now render the 60fps MP4 with the final fine-grained multi-Z layers:
   `& "{py}" "{repo}\\scripts\\render_25d_parallax.py" --config "{task_dir}\\scene_config.json"`

6. **Export Web Studio Scene & Offline Wallpapers (CRITICAL — the web page polls for this!)**:
   `& "{py}" "{repo}\\scripts\\build_wallpaper_site.py" --task "{task_dir}" --profile "{task_dir}\\profile.json" --out "{task_dir}\\output\\site"`

7. **Finish**:
   Confirm `{task_dir}\\output\\site\\scene.js`, `lively-wallpaper.zip`, `wallpaper.html`, `wallpaper.jpg`, and `scene.mp4` all exist.
"""


def save_uploaded_image(dest_dir: Path, data_url: str, stem: str = "uploaded_input") -> Path:
    match = re.match(r"^data:image/(png|jpeg|jpg|webp);base64,(.+)$", data_url.strip(), re.I | re.S)
    if not match:
        raise ValueError("不支持的图片格式，请上传 PNG、JPG 或 WebP 图片。")
    ext = match.group(1).lower()
    if ext == "jpeg":
        ext = "jpg"
    raw = base64.b64decode(match.group(2))
    if len(raw) > 15 * 1024 * 1024:
        raise ValueError("上传图片不能超过 15 MB。")
    dest_dir.mkdir(parents=True, exist_ok=True)
    out_path = dest_dir / f"{stem}.{ext}"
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
    server_version = "ParallaxLabStudio/1.1"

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

    def read_json_body(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0 or length > 25 * 1024 * 1024:
            raise ValueError("请求体大小无效")
        return json.loads(self.rfile.read(length).decode("utf-8"))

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

        if path.startswith("/tasks/"):
            parts = [p for p in path[len("/tasks/"):].split("/") if p]
            if len(parts) >= 2 and JOB_ID_RE.match(parts[0]):
                allowed_top = {"original_clean.png", "qa", "layers", "drafts"}
                if parts[1] in allowed_top:
                    target = safe_resolve_under(TASKS_DIR / parts[0], parts[1:])
                    if target:
                        self.serve_file(target, cache_control="no-store")
                        return
            self.send_error(HTTPStatus.NOT_FOUND, "Task preview not found")
            return

        rel = "index.html" if path in ("", "/") else path.lstrip("/")
        target = safe_resolve_under(WEB_DIR, rel.split("/"))
        if target and target.is_file():
            self.serve_file(target)
            return
        self.send_error(HTTPStatus.NOT_FOUND, "Not found")

    def dispatch_conversation(self, title: str, model: str, prompt_text: str, tag: str) -> str:
        cfg = get_ag_config()
        create_req: dict[str, Any] = {
            "title": title,
            "model": model,
            "tags": ["parallax-lab", tag],
            "prompt": [{"text": prompt_text}],
        }
        if cfg["project_id"]:
            create_req["projectId"] = cfg["project_id"]
        created = call_conversation_service("CreateConversation", create_req, timeout=20.0)
        conv_obj = created.get("conversation") or created
        conv_id = conv_obj.get("id", "")
        if not conv_id:
            raise RuntimeError(f"Antigravity 未返回 conversation id: {created}")
        return conv_id

    def handle_create_draft(self) -> None:
        try:
            payload = self.read_json_body()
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
                {"ok": False, "error": "当前服务未连接到 Antigravity 环境，请通过 Antigravity 启动 studio_server.py。"},
            )
            return

        key = payload.get("submissionId", "")
        if not isinstance(key, str) or (key and not re.fullmatch(r"[a-f0-9-]{36}", key)):
            self.send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "无效的提交编号"})
            return
        task_dir = reserve_submission(key)
        with JOB_LOCKS[hash(task_dir.name) % len(JOB_LOCKS)]:
            self.create_or_resume(task_dir, user_prompt, title, subject, aspect_ratio, fx, model, image_data_url)

    def create_or_resume(self, task_dir: Path, user_prompt: str, title: str, subject: str,
                         aspect_ratio: str, fx: str, model: str, image_data_url: str | None) -> None:
        job_id = task_dir.name
        meta_path = task_dir / "job_meta.json"
        if meta_path.is_file():
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            if meta.get("uploaded_image") and meta.get("phase") == "draft" and not meta.get("conversation_id"):
                self.start_production(job_id, {"version": 1})
            else:
                self.send_json(HTTPStatus.OK, {"ok": True, "job": inspect_job(job_id, poll_ag=False)})
            return
        (task_dir / "drafts").mkdir(parents=True, exist_ok=True)

        now = datetime.now()
        uploaded_path: Path | None = None
        conv_id = ""

        if isinstance(image_data_url, str) and image_data_url.strip():
            try:
                uploaded_path = save_uploaded_image(task_dir / "drafts", image_data_url, stem="v1")
            except Exception as exc:
                self.send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": str(exc)})
                return
            if not user_prompt:
                user_prompt = "基于用户上传的原画进行原生 RGBA 分层并生成完整 2.5D 视差壁纸。"
            # Keep the supplied original on the same job throughout production and retries.
            meta = {
                "job_id": job_id,
                "phase": "draft",
                "expected_draft_version": 1,
                "draft_notes": [{"version": 1, "feedback": "用户上传原图", "created_at": now.strftime("%H:%M:%S")}],
                "title": title or user_prompt[:16],
                "subject": subject or "自定义原画",
                "prompt": user_prompt,
                "aspect_ratio": aspect_ratio,
                "fx": fx,
                "model": model,
                "uploaded_image": str(uploaded_path),
                "conversation_id": "",
                "created_at": now.strftime("%Y-%m-%d %H:%M:%S"),
                "created_epoch": now.timestamp(),
                "phase_started_epoch": now.timestamp(),
                "last_run_state": "RUN_STATE_IDLE",
            }
            self.start_production(job_id, {"version": 1}, initial_meta=meta)
            return

        # Text-to-image Phase 1: generate Draft v1 only
        draft_prompt = build_draft_prompt(
            job_id=job_id,
            user_prompt=user_prompt,
            aspect_ratio=aspect_ratio,
            version=1,
        )
        try:
            conv_id = self.dispatch_conversation(
                title=f"Parallax Lab 原画 v1 · {title or user_prompt[:16]}",
                model=model,
                prompt_text=draft_prompt,
                tag="wallpaper-draft",
            )
        except Exception as exc:
            self.send_json(HTTPStatus.BAD_GATEWAY, {"ok": False, "error": str(exc)})
            return

        meta = {
            "job_id": job_id,
            "phase": "draft",
            "expected_draft_version": 1,
            "draft_notes": [{"version": 1, "feedback": "初版原画", "created_at": now.strftime("%H:%M:%S")}],
            "title": title or user_prompt[:16],
            "subject": subject or "AI 创作",
            "prompt": user_prompt,
            "aspect_ratio": aspect_ratio,
            "fx": fx,
            "model": model,
            "uploaded_image": None,
            "conversation_id": conv_id,
            "created_at": now.strftime("%Y-%m-%d %H:%M:%S"),
            "created_epoch": now.timestamp(),
            "phase_started_epoch": now.timestamp(),
            "last_run_state": "RUN_STATE_RUNNING",
        }
        write_job_meta(meta_path, meta)
        self.send_json(HTTPStatus.ACCEPTED, {"ok": True, "job": inspect_job(job_id, poll_ag=False)})

    def handle_revise_draft(self, job_id: str) -> None:
        task_dir = TASKS_DIR / job_id
        meta_path = task_dir / "job_meta.json"
        if not meta_path.is_file():
            self.send_json(HTTPStatus.NOT_FOUND, {"ok": False, "error": "任务不存在"})
            return
        try:
            payload = self.read_json_body()
        except Exception as exc:
            self.send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": f"JSON 解析失败: {exc}"})
            return

        feedback = str(payload.get("feedback", "")).strip()
        if not feedback:
            self.send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "请输入希望修改的内容。"})
            return

        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        drafts = scan_drafts(task_dir, job_id, meta)
        if meta.get("phase") != "draft":
            self.send_json(HTTPStatus.CONFLICT, {"ok": False, "error": "此任务已进入制作，无法修改原画。"})
            return
        if not drafts:
            self.send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "尚未找到可修改的原画底图。"})
            return

        req_ver = payload.get("baseVersion")
        base_draft = next((d for d in drafts if d["version"] == req_ver), drafts[-1])
        base_path = (task_dir / "drafts" / base_draft["file"]).resolve()
        next_ver = max(d["version"] for d in drafts) + 1

        revise_prompt = build_draft_prompt(
            job_id=job_id,
            user_prompt=meta.get("prompt") or "",
            aspect_ratio=meta.get("aspect_ratio") or "9:16",
            version=next_ver,
            base_draft_path=base_path,
            feedback=feedback,
        )
        try:
            conv_id = self.dispatch_conversation(
                title=f"Parallax Lab 原画修改 v{next_ver} · {meta.get('title', '')[:14]}",
                model=meta.get("model") or "pro",
                prompt_text=revise_prompt,
                tag="wallpaper-draft-revise",
            )
        except Exception as exc:
            self.send_json(HTTPStatus.BAD_GATEWAY, {"ok": False, "error": str(exc)})
            return

        now = datetime.now()
        notes = list(meta.get("draft_notes") or [])
        notes.append({"version": next_ver, "feedback": feedback, "created_at": now.strftime("%H:%M:%S")})
        meta["phase"] = "draft"
        meta["expected_draft_version"] = next_ver
        meta["draft_notes"] = notes
        meta["conversation_id"] = conv_id
        meta["phase_started_epoch"] = now.timestamp()
        meta["last_run_state"] = "RUN_STATE_RUNNING"
        meta["last_update_time"] = ""
        write_job_meta(meta_path, meta)

        self.send_json(HTTPStatus.ACCEPTED, {"ok": True, "job": inspect_job(job_id, poll_ag=False)})

    def handle_approve_draft(self, job_id: str) -> None:
        try:
            payload = self.read_json_body() if int(self.headers.get("Content-Length", "0")) > 0 else {}
        except Exception as exc:
            self.send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": f"JSON 解析失败: {exc}"})
            return

        with JOB_LOCKS[hash(job_id) % len(JOB_LOCKS)]:
            self.start_production(job_id, payload)

    def start_production(self, job_id: str, payload: dict[str, Any], initial_meta: dict[str, Any] | None = None) -> None:
        task_dir = TASKS_DIR / job_id
        meta_path = task_dir / "job_meta.json"
        if initial_meta is None and not meta_path.is_file():
            self.send_json(HTTPStatus.NOT_FOUND, {"ok": False, "error": "任务不存在"})
            return
        meta = initial_meta if initial_meta is not None else json.loads(meta_path.read_text(encoding="utf-8"))
        if meta.get("phase", "parallax") == "parallax":
            self.send_json(HTTPStatus.OK, {"ok": True, "job": inspect_job(job_id, poll_ag=False)})
            return
        drafts = scan_drafts(task_dir, job_id, meta)
        if not drafts:
            self.send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "尚未生成可确认的原画底图。"})
            return

        req_ver = payload.get("version")
        chosen = next((d for d in drafts if d["version"] == req_ver), drafts[-1])
        approved_path = (task_dir / "drafts" / chosen["file"]).resolve()

        # Optional metadata updates at approval time
        if isinstance(payload.get("title"), str) and payload["title"].strip():
            meta["title"] = payload["title"].strip()[:40]
        if isinstance(payload.get("subject"), str) and payload["subject"].strip():
            meta["subject"] = payload["subject"].strip()[:20]
        if isinstance(payload.get("fx"), str) and payload["fx"].strip() in ALLOWED_FX:
            meta["fx"] = payload["fx"].strip()

        parallax_prompt = build_parallax_prompt(
            job_id=job_id,
            user_prompt=meta.get("prompt") or "",
            title=meta.get("title") or "",
            subject=meta.get("subject") or "",
            aspect_ratio=meta.get("aspect_ratio") or "9:16",
            fx=meta.get("fx") or "auto",
            approved_image=approved_path,
        )
        try:
            conv_id = self.dispatch_conversation(
                title=f"Parallax Lab 2.5D 制作 · {meta.get('title', '')[:16]}",
                model=meta.get("model") or "pro",
                prompt_text=parallax_prompt,
                tag="wallpaper-parallax",
            )
        except Exception as exc:
            if initial_meta is not None:
                write_job_meta(meta_path, meta)
            self.send_json(HTTPStatus.BAD_GATEWAY, {"ok": False, "error": str(exc)})
            return

        now = datetime.now()
        meta["phase"] = "parallax"
        meta["approved_version"] = chosen["version"]
        meta["approved_image"] = str(approved_path)
        meta["conversation_id"] = conv_id
        meta["phase_started_epoch"] = now.timestamp()
        meta["last_run_state"] = "RUN_STATE_RUNNING"
        meta["last_update_time"] = ""
        write_job_meta(meta_path, meta)

        self.send_json(HTTPStatus.ACCEPTED, {"ok": True, "job": inspect_job(job_id, poll_ag=False)})

    def handle_update_scene_layers(self, scene_id: str) -> None:
        if not JOB_ID_RE.match(scene_id):
            self.send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "无效的场景 ID"})
            return
        task_dir = (TASKS_DIR / scene_id).resolve()
        try:
            task_dir.relative_to(TASKS_DIR.resolve())
        except ValueError:
            self.send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "非法路径"})
            return
        cfg_path = task_dir / "scene_config.json"
        if not cfg_path.is_file():
            self.send_json(HTTPStatus.NOT_FOUND, {"ok": False, "error": "该作品缺少 scene_config.json，无法编辑图层"})
            return

        try:
            payload = self.read_json_body()
        except Exception as exc:
            self.send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": f"JSON 解析失败: {exc}"})
            return

        incoming = payload.get("layers")
        rerender_video = bool(payload.get("rerenderVideo", False))
        if not isinstance(incoming, list) or not incoming:
            self.send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "图层列表不能为空"})
            return

        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        existing_layers = cfg.get("layers", [])
        by_file = {str(item.get("file")): dict(item) for item in existing_layers}

        new_cfg_layers = []
        new_labels = []
        for idx, req in enumerate(incoming):
            fname = str(req.get("file") or "").strip()
            if fname not in by_file:
                if idx < len(existing_layers):
                    fname = str(existing_layers[idx].get("file"))
                else:
                    self.send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": f"未知图层文件: {fname}"})
                    return
            base = dict(by_file[fname])
            try:
                z_val = float(req.get("z", base.get("z", 1000)))
            except (TypeError, ValueError):
                z_val = float(base.get("z", 1000))
            base["z"] = max(200.0, min(6000.0, round(z_val, 1)))

            blur_raw = req.get("blur_sigma", base.get("blur_sigma", 0))
            try:
                blur_val = max(0.0, min(6.0, round(float(blur_raw or 0), 2)))
            except (TypeError, ValueError):
                blur_val = 0.0
            if blur_val > 0:
                base["blur_sigma"] = blur_val
            else:
                base.pop("blur_sigma", None)

            req_motion = req.get("motion")
            if isinstance(req_motion, dict):
                merged_motion = dict(base.get("motion") or {})
                for k in ("bob_x", "bob_y", "bob_x_freq", "bob_y_freq", "rot_deg", "rot_freq", "alpha_pulse", "pulse_freq", "phase"):
                    if k in req_motion and req_motion[k] is not None:
                        try:
                            merged_motion[k] = round(float(req_motion[k]), 3)
                        except (TypeError, ValueError):
                            pass
                if isinstance(req_motion.get("rot_pivot"), list) and len(req_motion["rot_pivot"]) == 2:
                    merged_motion["rot_pivot"] = [float(req_motion["rot_pivot"][0]), float(req_motion["rot_pivot"][1])]
                # Drop empty motion dict if all amplitudes are zero
                has_amp = any(abs(float(merged_motion.get(k, 0))) > 1e-4 for k in ("bob_x", "bob_y", "rot_deg", "alpha_pulse"))
                if has_amp:
                    base["motion"] = merged_motion
                else:
                    base.pop("motion", None)
            elif req_motion is None and "motion" in req:
                base.pop("motion", None)

            new_cfg_layers.append(base)
            new_labels.append(str(req.get("label") or Path(fname).stem))

        cfg["layers"] = new_cfg_layers
        cfg_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")

        # Keep profile.json labels synchronized with the new layer order
        profile_path = task_dir / "profile.json"
        if profile_path.is_file():
            profile = json.loads(profile_path.read_text(encoding="utf-8-sig"))
        else:
            existing_scene = parse_scene_js(task_dir / "output" / "site" / "scene.js") or {}
            profile = {
                "title": existing_scene.get("title", scene_id),
                "subtitle": existing_scene.get("subtitle", ""),
                "subject": existing_scene.get("subject", "分层场景"),
                "description": existing_scene.get("description", ""),
            }
        old_order = [str(x.get("file")) for x in existing_layers]
        new_order = [str(x.get("file")) for x in new_cfg_layers]
        profile["layers"] = new_labels
        if old_order != new_order and "thumbnail_crops" in profile:
            old_crops = profile.get("thumbnail_crops") or []
            crop_map = {old_order[i]: old_crops[i] for i in range(min(len(old_order), len(old_crops)))}
            if all(f in crop_map for f in new_order):
                profile["thumbnail_crops"] = [crop_map[f] for f in new_order]
            else:
                profile.pop("thumbnail_crops", None)
        profile_path.write_text(json.dumps(profile, ensure_ascii=False, indent=2), encoding="utf-8")

        # Rebuild site immediately so Lively ZIP, offline HTML, JPG, and scene.js reflect the edits
        site_out = task_dir / "output" / "site"
        build_cmd = [
            str(PYTHON_EXE),
            str(REPO_ROOT / "scripts" / "build_wallpaper_site.py"),
            "--task",
            str(task_dir),
            "--profile",
            str(profile_path),
            "--out",
            str(site_out),
        ]
        res = subprocess.run(build_cmd, capture_output=True, text=True, timeout=120)
        if res.returncode != 0:
            self.send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"ok": False, "error": f"重建壁纸包失败: {res.stderr[-300:]}"})
            return

        if rerender_video:
            def _bg_render() -> None:
                try:
                    r = subprocess.run(
                        [str(PYTHON_EXE), str(REPO_ROOT / "scripts" / "render_25d_parallax.py"), "--config", str(cfg_path)],
                        capture_output=True,
                        text=True,
                        timeout=600,
                    )
                    if r.returncode == 0:
                        mp4 = task_dir / "output" / cfg.get("output_name", "parallax_25d_60fps.mp4")
                        if mp4.is_file():
                            shutil.copyfile(mp4, site_out / "media" / "scene.mp4")
                except Exception as exc:
                    sys.stderr.write(f"[studio] background rerender failed for {scene_id}: {exc}\n")

            threading.Thread(target=_bg_render, daemon=True).start()

        updated_raw = parse_scene_js(site_out / "scene.js")
        updated_scene = rewrite_scene_urls(updated_raw, f"/scenes/{scene_id}", scene_id, asset_root=site_out) if updated_raw else None
        if updated_scene:
            updated_scene["deletable"] = True

        self.send_json(
            HTTPStatus.OK,
            {
                "ok": True,
                "scene": updated_scene,
                "scenes": list_available_scenes(),
                "rerenderingVideo": rerender_video,
            },
        )

    def handle_split_scene_layer(self, scene_id: str) -> None:
        if not JOB_ID_RE.match(scene_id):
            self.send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "无效的场景 ID"})
            return
        task_dir = (TASKS_DIR / scene_id).resolve()
        try:
            task_dir.relative_to(TASKS_DIR.resolve())
        except ValueError:
            self.send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "非法路径"})
            return
        if not (task_dir / "scene_config.json").is_file():
            self.send_json(HTTPStatus.NOT_FOUND, {"ok": False, "error": "该作品缺少 scene_config.json"})
            return

        try:
            payload = self.read_json_body()
        except Exception as exc:
            self.send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": f"JSON 解析失败: {exc}"})
            return

        layer_file = str(payload.get("file") or "").strip()
        groups = str(payload.get("groups") or "auto").strip()
        if not layer_file or "/" in layer_file or "\\" in layer_file or ".." in layer_file:
            self.send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "无效的图层文件名"})
            return

        cmd = [
            str(PYTHON_EXE),
            str(REPO_ROOT / "scripts" / "split_layer_islands.py"),
            "--task-dir",
            str(task_dir),
            "--layer",
            layer_file,
            "--groups",
            groups,
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if res.returncode != 0:
            err_msg = (res.stderr or res.stdout or "细分图层失败").strip().splitlines()[-1]
            self.send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": err_msg})
            return
        try:
            split_info = json.loads(res.stdout)
        except json.JSONDecodeError:
            split_info = {"ok": True}

        site_out = task_dir / "output" / "site"
        profile_path = task_dir / "profile.json"
        build_cmd = [
            str(PYTHON_EXE),
            str(REPO_ROOT / "scripts" / "build_wallpaper_site.py"),
            "--task",
            str(task_dir),
            "--out",
            str(site_out),
        ]
        if profile_path.is_file():
            build_cmd.extend(["--profile", str(profile_path)])
        bres = subprocess.run(build_cmd, capture_output=True, text=True, timeout=120)
        if bres.returncode != 0:
            self.send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"ok": False, "error": f"重建壁纸包失败: {bres.stderr[-300:]}"})
            return

        updated_raw = parse_scene_js(site_out / "scene.js")
        updated_scene = rewrite_scene_urls(updated_raw, f"/scenes/{scene_id}", scene_id, asset_root=site_out) if updated_raw else None
        if updated_scene:
            updated_scene["deletable"] = True

        self.send_json(
            HTTPStatus.OK,
            {
                "ok": True,
                "split": split_info,
                "scene": updated_scene,
                "scenes": list_available_scenes(),
            },
        )

    def handle_delete_job(self, job_id: str) -> None:
        if not JOB_ID_RE.match(job_id):
            self.send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "无效的任务 ID"})
            return
        task_dir = (TASKS_DIR / job_id).resolve()
        try:
            task_dir.relative_to(TASKS_DIR.resolve())
        except ValueError:
            self.send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "非法路径"})
            return
        if not task_dir.is_dir():
            self.send_json(HTTPStatus.NOT_FOUND, {"ok": False, "error": "该作品或任务目录不存在"})
            return

        try:
            shutil.rmtree(task_dir)
        except Exception as exc:
            self.send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"ok": False, "error": f"删除失败：{exc}"})
            return

        self.send_json(
            HTTPStatus.OK,
            {
                "ok": True,
                "deleted": job_id,
                "scenes": list_available_scenes(),
                "jobs": list_jobs(),
            },
        )

    def do_DELETE(self) -> None:
        parsed = urllib.parse.urlsplit(self.path)
        path = urllib.parse.unquote(parsed.path).rstrip("/")
        m = re.match(r"^/api/jobs/([^/]+)$", path)
        if m and JOB_ID_RE.match(m.group(1)):
            self.handle_delete_job(m.group(1))
            return
        self.send_json(HTTPStatus.NOT_FOUND, {"ok": False, "error": "Unknown API endpoint"})

    def do_POST(self) -> None:
        parsed = urllib.parse.urlsplit(self.path)
        path = urllib.parse.unquote(parsed.path).rstrip("/")

        if path == "/api/generate":
            self.handle_create_draft()
            return

        m_revise = re.match(r"^/api/jobs/([^/]+)/revise$", path)
        if m_revise and JOB_ID_RE.match(m_revise.group(1)):
            job_id = m_revise.group(1)
            with JOB_LOCKS[hash(job_id) % len(JOB_LOCKS)]:
                self.handle_revise_draft(job_id)
            return

        m_approve = re.match(r"^/api/jobs/([^/]+)/approve$", path)
        if m_approve and JOB_ID_RE.match(m_approve.group(1)):
            self.handle_approve_draft(m_approve.group(1))
            return

        m_delete = re.match(r"^/api/jobs/([^/]+)/delete$", path)
        if m_delete and JOB_ID_RE.match(m_delete.group(1)):
            self.handle_delete_job(m_delete.group(1))
            return

        m_layers = re.match(r"^/api/scenes/([^/]+)/layers$", path)
        if m_layers and JOB_ID_RE.match(m_layers.group(1)):
            self.handle_update_scene_layers(m_layers.group(1))
            return

        m_split = re.match(r"^/api/scenes/([^/]+)/layers/split$", path)
        if m_split and JOB_ID_RE.match(m_split.group(1)):
            self.handle_split_scene_layer(m_split.group(1))
            return

        self.send_json(HTTPStatus.NOT_FOUND, {"ok": False, "error": "Unknown API endpoint"})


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
