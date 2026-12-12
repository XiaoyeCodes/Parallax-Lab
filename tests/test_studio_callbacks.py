"""Tests for two-way Antigravity <-> Parallax Lab callback, SSE, transcript fallback, and recovery flows."""

import json
import os
import random
import threading
import time
import unittest
import urllib.error
import urllib.request
import uuid
from contextlib import ExitStack
from datetime import datetime, timedelta, timezone
from http.server import ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from PIL import Image

from scripts import report_job_event as reporter
from scripts import studio_server as studio

PNG = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+j2l8AAAAASUVORK5CYII="


class StudioCallbackTests(unittest.TestCase):
    def setUp(self):
        resources = self.enterContext(ExitStack())
        self.tasks = Path(resources.enter_context(TemporaryDirectory()))
        self.brain = Path(resources.enter_context(TemporaryDirectory()))
        self.broker = studio.SSEBroker()
        resources.enter_context(patch.object(studio, "TASKS_DIR", self.tasks))
        resources.enter_context(patch.object(studio, "BRAIN_DIR", self.brain))
        resources.enter_context(patch.object(studio, "EVENT_BROKER", self.broker))
        resources.enter_context(patch.object(studio, "STUDIO_BASE_URL", ""))
        resources.enter_context(
            patch.object(
                studio,
                "get_ag_config",
                return_value={"ls_address": "test", "csrf_token": "test", "project_id": ""},
            )
        )
        self.conv_states = {}

        def fake_conv_service(method, payload, timeout=20.0):
            if method == "GetConversation":
                cid = payload.get("conversationId", "")
                return {"state": self.conv_states.get(cid, {"runState": "RUN_STATE_RUNNING"})}
            return {}

        resources.enter_context(patch.object(studio, "call_conversation_service", side_effect=fake_conv_service))
        self.dispatched = []

        class Handler(studio.StudioHandler):
            def dispatch_conversation(handler, title, model, prompt_text, tag):
                cid = f"conv-{len(self.dispatched) + 1:04d}-aaaa-bbbb-cccc"
                self.dispatched.append({"id": cid, "title": title, "tag": tag, "prompt": prompt_text})
                self.conv_states[cid] = {"runState": "RUN_STATE_RUNNING"}
                return cid

            def log_message(handler, *args):
                pass

        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        resources.callback(server.server_close)
        resources.callback(server.shutdown)
        resources.callback(self.broker.close_all)
        self.url = f"http://127.0.0.1:{server.server_port}"

    def post(self, path, payload, headers=None):
        req_headers = {"Content-Type": "application/json", **(headers or {})}
        req = urllib.request.Request(self.url + path, json.dumps(payload).encode("utf-8"), req_headers)
        with urllib.request.urlopen(req, timeout=8) as resp:
            return json.load(resp)

    def get(self, path):
        with urllib.request.urlopen(self.url + path, timeout=8) as resp:
            return json.load(resp)

    def test_report_script_pushes_failure_over_http_and_sse_and_allows_retry(self):
        created = self.post("/api/generate", {"prompt": "夕阳海滩少女", "submissionId": str(uuid.uuid4())})["job"]
        job_id = created["id"]
        task_dir = self.tasks / job_id

        # Callback config should be written before worker runs
        cb_cfg = json.loads((task_dir / "callback.json").read_text(encoding="utf-8"))
        self.assertTrue(cb_cfg["url"].endswith(f"/api/jobs/{job_id}/events"))
        self.assertTrue(bool(cb_cfg["token"]))

        # Invalid callback token must be rejected
        with self.assertRaises(urllib.error.HTTPError) as err:
            self.post(
                f"/api/jobs/{job_id}/events",
                {"event": "failed", "message": "bad"},
                headers={"X-Parallax-Callback-Token": "wrong-token"},
            )
        self.assertEqual(err.exception.code, 403)

        # Subscribe to SSE stream to confirm instant push
        sse_events = []
        sse_ready = threading.Event()

        def consume_sse():
            with urllib.request.urlopen(self.url + "/api/events", timeout=8) as resp:
                cur_event = ""
                for raw_line in resp:
                    line = raw_line.decode("utf-8").strip()
                    if line.startswith("event:"):
                        cur_event = line.split(":", 1)[1].strip()
                    elif line.startswith("data:"):
                        data = json.loads(line.split(":", 1)[1].strip())
                        sse_events.append((cur_event, data))
                        if cur_event == "ready":
                            sse_ready.set()
                        elif cur_event == "job_update" and data.get("job", {}).get("status") == "failed":
                            break

        t = threading.Thread(target=consume_sse, daemon=True)
        t.start()
        self.assertTrue(sse_ready.wait(timeout=3.0))

        # Worker reports quota failure via report_job_event.py
        res = reporter.report_event(
            task_dir,
            "failed",
            phase="draft",
            stage="artwork",
            code="QUOTA_EXHAUSTED",
            message="内置生图模型配额已耗尽（HTTP 429），预计 4h30m 后重置。",
            detail="HTTP 429 RESOURCE_EXHAUSTED: reset after 4h30m",
            retry_after="4h30m",
        )
        self.assertEqual(res["delivered"], "http+file")
        t.join(timeout=3.0)

        # Verify SSE received the immediate failed job_update
        failed_updates = [d for ev, d in sse_events if ev == "job_update" and d.get("job", {}).get("status") == "failed"]
        self.assertEqual(len(failed_updates), 1)
        job_sse = failed_updates[0]["job"]
        self.assertEqual(job_sse["error"]["code"], "QUOTA_EXHAUSTED")
        self.assertEqual(job_sse["error"]["retryAfter"], "4h30m")
        self.assertTrue(job_sse["canRetry"])
        self.assertTrue(job_sse["canUploadDraft"])

        # Event must be deduplicated in events.jsonl (written by script + received via HTTP)
        ev_ids = [e["eventId"] for e in job_sse["events"]]
        self.assertEqual(ev_ids.count(res["eventId"]), 1)

        # Retry re-dispatches cleanly and clears previous failure
        retried = self.post(f"/api/jobs/{job_id}/retry", {})["job"]
        self.assertEqual(retried["status"], "draft_generating")
        self.assertEqual(retried["attempt"], 2)
        self.assertIsNone(retried["error"])
        self.assertEqual(len(self.dispatched), 2)
        self.assertEqual(self.dispatched[-1]["tag"], "wallpaper-draft-retry")

    def test_file_only_fallback_when_http_callback_unreachable(self):
        created = self.post("/api/generate", {"prompt": "浮空岛屿", "submissionId": str(uuid.uuid4())})["job"]
        job_id = created["id"]
        task_dir = self.tasks / job_id

        # Point callback URL to an unreachable port to simulate sandbox HTTP block
        res = reporter.report_event(
            task_dir,
            "progress",
            phase="draft",
            stage="artwork",
            message="正在绘制 9:16 原画构图…",
            studio_url="http://127.0.0.1:1/unreachable",
            timeout=0.3,
        )
        self.assertEqual(res["delivered"], "file")
        live = self.get(f"/api/jobs/{job_id}")["job"]
        self.assertEqual(live["status"], "draft_generating")
        self.assertEqual(live["feedback"]["message"], "正在绘制 9:16 原画构图…")

        # Now write draft image + report draft_ready offline
        pixels = random.Random(7).randbytes(64 * 64 * 3)
        Image.frombytes("RGB", (64, 64), pixels).save(task_dir / "drafts/v1.png")
        res_ok = reporter.report_event(
            task_dir,
            "draft_ready",
            phase="draft",
            stage="artwork",
            code="OK",
            message="原画底图 v1 已生成，等待审阅确认。",
            studio_url="http://127.0.0.1:1/unreachable",
            timeout=0.3,
        )
        self.assertEqual(res_ok["delivered"], "file")
        ready = self.get(f"/api/jobs/{job_id}")["job"]
        self.assertEqual(ready["status"], "awaiting_approval")
        self.assertEqual(ready["feedback"]["event"], "draft_ready")

    def test_transcript_fallback_detects_silent_quota_failure_without_240s_wait(self):
        created = self.post("/api/generate", {"prompt": "海滩椰子壁纸", "submissionId": str(uuid.uuid4())})["job"]
        job_id = created["id"]
        conv_id = created["conversationId"]
        sub_id = "5945050b-5c27-4517-a058-17983a8c45dc"

        log_path = self.brain / conv_id / ".system_generated" / "logs" / "transcript.jsonl"
        log_path.parent.mkdir(parents=True, exist_ok=True)
        # Simulate causal timeline: job started 20s ago, transcript updated 6s ago
        meta_path = self.tasks / job_id / "job_meta.json"
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        meta["phase_started_epoch"] = time.time() - 20
        meta_path.write_text(json.dumps(meta), encoding="utf-8")
        past = (datetime.now(timezone.utc) - timedelta(seconds=6)).isoformat().replace("+00:00", "Z")
        old_mtime = time.time() - 6

        # Step A: Subagent is still pending -> must NOT falsely mark failed even if parent is IDLE
        pending_lines = [
            {"step_index": 0, "type": "USER_INPUT", "status": "DONE", "created_at": past, "content": "start"},
            {
                "step_index": 2,
                "type": "GENERIC",
                "status": "DONE",
                "created_at": past,
                "content": f'Created the following subagent:\n{{"conversationId": "{sub_id}"}}',
            },
            {
                "step_index": 3,
                "type": "PLANNER_RESPONSE",
                "status": "DONE",
                "created_at": past,
                "content": "Waiting for image-generator.",
            },
        ]
        log_path.write_text("\n".join(json.dumps(x) for x in pending_lines) + "\n", encoding="utf-8")
        os.utime(log_path, (old_mtime, old_mtime))
        self.conv_states[conv_id] = {"runState": "RUN_STATE_IDLE"}

        still_running = self.get(f"/api/jobs/{job_id}")["job"]
        self.assertEqual(still_running["status"], "draft_generating")
        self.assertTrue(still_running["waitingSubagents"])

        # Step B: Subagent replies with HTTP 429 and planner finishes turn without calling report script
        failed_lines = pending_lines + [
            {
                "step_index": 4,
                "type": "SYSTEM_MESSAGE",
                "status": "DONE",
                "created_at": past,
                "content": (
                    f"[Message] sender={sub_id} content=HTTP 429 / RESOURCE_EXHAUSTED: "
                    'You have exhausted your capacity on this model. Your quota will reset after 4h35m28s.'
                ),
            },
            {
                "step_index": 5,
                "type": "PLANNER_RESPONSE",
                "status": "DONE",
                "created_at": past,
                "content": "Phase 1 failed because image-generator hit HTTP 429 quota limit.",
            },
        ]
        log_path.write_text("\n".join(json.dumps(x) for x in failed_lines) + "\n", encoding="utf-8")
        os.utime(log_path, (old_mtime, old_mtime))

        detected = self.get(f"/api/jobs/{job_id}")["job"]
        self.assertEqual(detected["status"], "failed")
        self.assertEqual(detected["error"]["code"], "QUOTA_EXHAUSTED")
        self.assertEqual(detected["error"]["retryAfter"], "4h35m28s")
        self.assertEqual(detected["error"]["source"], "transcript_monitor")
        self.assertTrue(detected["canRetry"])

    def test_upload_local_draft_recovers_failed_draft_job(self):
        created = self.post("/api/generate", {"prompt": "西湖日落", "submissionId": str(uuid.uuid4())})["job"]
        job_id = created["id"]
        task_dir = self.tasks / job_id

        reporter.report_event(task_dir, "failed", phase="draft", stage="artwork", code="QUOTA_EXHAUSTED", message="额度不足")
        self.assertEqual(self.get(f"/api/jobs/{job_id}")["job"]["status"], "failed")

        recovered = self.post(
            f"/api/jobs/{job_id}/upload-draft",
            {"imageDataUrl": "data:image/png;base64," + PNG},
        )["job"]
        self.assertEqual(recovered["status"], "awaiting_approval")
        self.assertEqual(recovered["expectedDraftVersion"], 1)
        self.assertIsNone(recovered["error"])
        self.assertEqual(len(recovered["drafts"]), 1)


if __name__ == "__main__":
    unittest.main()
