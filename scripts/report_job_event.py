#!/usr/bin/env python3
"""Dual-transport status & outcome reporter from Antigravity workers to Parallax Lab Studio.

Guarantees reliable, immediate delivery of progress, completion, and failure events:
  1. Atomically writes `<task_dir>/agent_status.json` and appends `<task_dir>/events.jsonl`
     (always succeeds offline, even inside restricted terminal sandboxes).
  2. Immediately pushes the same event via HTTP POST to the running Parallax Lab Studio
     callback URL recorded in `<task_dir>/callback.json` (so browsers update instantaneously
     over SSE). HTTP failures are tolerated because local persistence already succeeded.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

VALID_EVENTS = {"started", "progress", "draft_ready", "completed", "failed", "cancelled"}


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def local_now_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def atomic_write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def append_jsonl(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(data, ensure_ascii=False) + "\n")


def load_json_if_exists(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def push_http_event(url: str, token: str, payload: dict[str, Any], timeout: float = 3.0) -> tuple[bool, str]:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if token:
        headers["X-Parallax-Callback-Token"] = token
    req = urllib.request.Request(url, data=body, method="POST", headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return 200 <= resp.status < 300, f"HTTP {resp.status}"
    except urllib.error.HTTPError as exc:
        return False, f"HTTP {exc.code}"
    except Exception as exc:
        return False, str(exc)


def report_event(
    task_dir: Path,
    event: str,
    *,
    phase: str = "",
    stage: str = "",
    code: str = "",
    message: str = "",
    detail: str = "",
    retry_after: str = "",
    recoverable: bool = True,
    suggestions: list[str] | None = None,
    artifacts: dict[str, Any] | None = None,
    conversation_id: str = "",
    studio_url: str = "",
    token: str = "",
    timeout: float = 3.0,
) -> dict[str, Any]:
    if event not in VALID_EVENTS:
        raise ValueError(f"Unsupported event {event!r}; expected one of {sorted(VALID_EVENTS)}")

    task_dir = task_dir.resolve()
    meta = load_json_if_exists(task_dir / "job_meta.json")
    cb = load_json_if_exists(task_dir / "callback.json")

    resolved_phase = phase or str(meta.get("phase") or cb.get("phase") or "")
    resolved_conv = (
        conversation_id
        or str(meta.get("conversation_id") or "").strip()
        or os.environ.get("ANTIGRAVITY_CONVERSATION_ID", "").strip()
    )
    resolved_code = code.strip() or ("OK" if event in {"draft_ready", "completed"} else ("FAILED" if event == "failed" else ""))
    now_epoch = datetime.now().timestamp()

    record: dict[str, Any] = {
        "eventId": uuid.uuid4().hex[:16],
        "jobId": task_dir.name,
        "event": event,
        "phase": resolved_phase,
        "stage": stage.strip(),
        "code": resolved_code,
        "message": message.strip(),
        "detail": detail.strip(),
        "retryAfter": retry_after.strip(),
        "recoverable": bool(recoverable),
        "suggestions": [s.strip() for s in (suggestions or []) if s and s.strip()],
        "artifacts": artifacts or {},
        "conversationId": resolved_conv,
        "attempt": int(meta.get("attempt", cb.get("attempt", 1)) or 1),
        "source": "agent_callback",
        "timestamp": utc_now_iso(),
        "localTime": local_now_str(),
        "epoch": now_epoch,
    }

    # 1. Local durable persistence first (works even without network access)
    append_jsonl(task_dir / "events.jsonl", record)
    atomic_write_json(task_dir / "agent_status.json", record)

    # 2. Best-effort immediate HTTP push to live Studio server for instant SSE delivery
    target_url = studio_url.strip() or str(cb.get("url") or "").strip()
    target_token = token.strip() or str(cb.get("token") or "").strip()
    delivered_http = False
    http_note = "no_url"
    if target_url:
        delivered_http, http_note = push_http_event(target_url, target_token, record, timeout=timeout)

    return {
        "ok": True,
        "eventId": record["eventId"],
        "delivered": "http+file" if delivered_http else "file",
        "httpNote": http_note,
        "record": record,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Report structured Antigravity task progress, completion, or errors back to Parallax Lab Studio."
    )
    parser.add_argument("--task-dir", required=True, help="Path to 25d-tasks/<job_id>")
    parser.add_argument("--event", required=True, choices=sorted(VALID_EVENTS), help="Lifecycle event type")
    parser.add_argument("--phase", default="", help="Optional phase override (draft | parallax)")
    parser.add_argument("--stage", default="", help="Pipeline stage key (artwork | prompts | layers | verify | render | package)")
    parser.add_argument("--code", default="", help="Machine-readable code (e.g. OK, QUOTA_EXHAUSTED, SAFETY_BLOCKED, TOOL_ERROR)")
    parser.add_argument("--message", default="", help="Concise human-readable status or error message")
    parser.add_argument("--detail", default="", help="Optional raw error/diagnostic detail")
    parser.add_argument("--retry-after", default="", help="Optional reset/retry duration (e.g. 4h30m)")
    parser.add_argument("--recoverable", dest="recoverable", action="store_true", default=True)
    parser.add_argument("--no-recoverable", dest="recoverable", action="store_false")
    parser.add_argument("--suggestion", action="append", default=[], help="Actionable next-step suggestion (repeatable)")
    parser.add_argument("--artifact", action="append", default=[], help="Artifact key=value pair (repeatable)")
    parser.add_argument("--conversation-id", default="", help="Optional Antigravity conversation ID")
    parser.add_argument("--studio-url", default="", help="Optional callback URL override")
    parser.add_argument("--token", default="", help="Optional callback token override")
    args = parser.parse_args()

    artifacts: dict[str, str] = {}
    for item in args.artifact:
        if "=" in item:
            k, v = item.split("=", 1)
            if k.strip():
                artifacts[k.strip()] = v.strip()

    result = report_event(
        Path(args.task_dir),
        args.event,
        phase=args.phase,
        stage=args.stage,
        code=args.code,
        message=args.message,
        detail=args.detail,
        retry_after=args.retry_after,
        recoverable=args.recoverable,
        suggestions=args.suggestion,
        artifacts=artifacts,
        conversation_id=args.conversation_id,
        studio_url=args.studio_url,
        token=args.token,
    )
    print(json.dumps({"ok": True, "eventId": result["eventId"], "delivered": result["delivered"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
