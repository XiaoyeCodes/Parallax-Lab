#!/usr/bin/env python3
"""Sync completed 25d-tasks artworks into web/gallery/ and generate web/gallery.js
so all published works work offline and on GitHub Pages without a backend server.
"""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
TASKS_DIR = REPO_ROOT / "25d-tasks"
WEB_DIR = REPO_ROOT / "web"
GALLERY_DIR = WEB_DIR / "gallery"


def parse_scene_js(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    text = path.read_text(encoding="utf-8-sig").strip()
    m = re.search(r"window\.parallaxScene\s*=\s*(\{.*\})\s*;?\s*$", text, re.S)
    if not m:
        return None
    return json.loads(m.group(1))


def sync_gallery() -> list[dict[str, Any]]:
    GALLERY_DIR.mkdir(parents=True, exist_ok=True)

    # Refresh featured default scene in web/ if 20261210_140820 exists
    featured_raw = parse_scene_js(WEB_DIR / "scene.js")
    featured_key = (
        (featured_raw.get("title", ""), featured_raw.get("subject", ""))
        if featured_raw
        else None
    )

    entries: list[dict[str, Any]] = []
    seen_ids: set[str] = set()

    if TASKS_DIR.is_dir():
        task_dirs = sorted(
            [p for p in TASKS_DIR.iterdir() if p.is_dir() and not p.name.startswith(".")],
            key=lambda p: p.name,
            reverse=True,
        )
        for task_dir in task_dirs:
            site_dir = task_dir / "output" / "site"
            scene_js = site_dir / "scene.js"
            media_dir = site_dir / "media"
            parsed = parse_scene_js(scene_js)
            if not parsed or not media_dir.is_dir():
                continue

            key = (parsed.get("title", ""), parsed.get("subject", ""))
            # Avoid duplicating the featured artwork that already lives in web/media/
            if featured_key and key == featured_key:
                shutil.copytree(media_dir, WEB_DIR / "media", dirs_exist_ok=True)
                shutil.copyfile(scene_js, WEB_DIR / "scene.js")
                entry = dict(parsed)
                entry["id"] = task_dir.name
                entry["baseUrl"] = ""
                entries.append(entry)
                seen_ids.add(task_dir.name)
                continue

            dest_media = GALLERY_DIR / task_dir.name / "media"
            if dest_media.exists():
                shutil.rmtree(dest_media)
            shutil.copytree(media_dir, dest_media)

            entry = dict(parsed)
            entry["id"] = task_dir.name
            entry["baseUrl"] = f"gallery/{task_dir.name}/"
            entries.append(entry)
            seen_ids.add(task_dir.name)

    # Remove stale gallery subdirectories that are no longer in entries
    for child in GALLERY_DIR.iterdir():
        if child.is_dir() and child.name not in seen_ids:
            shutil.rmtree(child)

    # Fallback: ensure featured scene is always included if tasks_dir was empty
    if not entries and featured_raw:
        entry = dict(featured_raw)
        entry["id"] = "featured"
        entry["baseUrl"] = ""
        entries.append(entry)

    out_js = WEB_DIR / "gallery.js"
    out_js.write_text(
        "window.parallaxGallery = " + json.dumps(entries, ensure_ascii=False, indent=2) + ";\n",
        encoding="utf-8",
    )
    print(f"Synced {len(entries)} artworks into {out_js}:")
    for e in entries:
        print(f"  - {e['id']} | {e.get('title')} ({len(e.get('layers', []))} layers) | baseUrl='{e['baseUrl']}'")
    return entries


if __name__ == "__main__":
    sync_gallery()
