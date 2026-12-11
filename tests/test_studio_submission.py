"""Exercise the real studio HTTP routes without contacting Antigravity."""
import base64
import json
import random
import threading
import unittest
import urllib.error
import urllib.request
import uuid
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from http.server import ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from PIL import Image
from scripts import studio_server as studio


PNG = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+j2l8AAAAASUVORK5CYII="


class SubmissionTests(unittest.TestCase):
    def setUp(self):
        resources = self.enterContext(ExitStack())
        self.tasks = Path(resources.enter_context(TemporaryDirectory()))
        resources.enter_context(patch.object(studio, "TASKS_DIR", self.tasks))
        resources.enter_context(patch.object(studio, "get_ag_config", return_value={
            "ls_address": "test", "csrf_token": "test", "project_id": "",
        }))
        resources.enter_context(patch.object(studio, "call_conversation_service", return_value={}))
        self.tags = []
        self.fail_next = False

        class Handler(studio.StudioHandler):
            def dispatch_conversation(handler, title, model, prompt_text, tag):
                if self.fail_next:
                    self.fail_next = False
                    raise RuntimeError("simulated bridge failure")
                self.tags.append(tag)
                return f"test-{len(self.tags)}"

            def log_message(handler, *args):
                pass

        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        resources.callback(server.server_close)
        resources.callback(server.shutdown)
        self.url = f"http://127.0.0.1:{server.server_port}"
        self.upload = {
            "submissionId": str(uuid.uuid4()), "title": "test",
            "imageDataUrl": "data:image/png;base64," + PNG,
        }

    def post(self, path, payload):
        request = urllib.request.Request(self.url + path, json.dumps(payload).encode(),
                                         {"Content-Type": "application/json"})
        with urllib.request.urlopen(request, timeout=8) as response:
            return json.load(response)["job"]

    def test_upload_and_concurrent_replays_share_one_production(self):
        with ThreadPoolExecutor(max_workers=4) as pool:
            jobs = list(pool.map(lambda _: self.post("/api/generate", self.upload), range(4)))
        job = jobs[0]
        self.assertEqual({j["id"] for j in jobs}, {job["id"]})
        self.assertTrue(all(j["phase"] == "parallax" and j["status"] == "running" for j in jobs))
        self.assertEqual(job["approvedVersion"], 1)
        self.assertEqual((self.tasks / job["id"] / "drafts/v1.png").read_bytes(), base64.b64decode(PNG))
        self.post(f"/api/jobs/{job['id']}/approve", {"version": 1})
        self.assertEqual(len(list(self.tasks.iterdir())), 1)
        self.assertEqual(self.tags, ["wallpaper-parallax"])
        # A deliberate new submission may use the same image.
        again = self.post("/api/generate", {**self.upload, "submissionId": str(uuid.uuid4())})
        self.assertNotEqual(again["id"], job["id"])

    def test_failure_retries_the_original_job(self):
        self.fail_next = True
        with self.assertRaises(urllib.error.HTTPError) as error:
            self.post("/api/generate", self.upload)
        self.assertEqual(error.exception.code, 502)
        original, = self.tasks.iterdir()
        job = self.post("/api/generate", self.upload)
        self.assertEqual((job["id"], job["status"]), (original.name, "running"))
        self.assertEqual(self.tags, ["wallpaper-parallax"])

    def test_text_still_waits_for_approval(self):
        job = self.post("/api/generate", {"prompt": "A mountain valley", "submissionId": str(uuid.uuid4())})
        self.assertEqual(job["status"], "draft_generating")
        # A fully written AI draft must exceed the partial-file guard in scan_drafts.
        pixels = random.Random(42).randbytes(64 * 64 * 3)
        Image.frombytes("RGB", (64, 64), pixels).save(self.tasks / job["id"] / "drafts/v1.png")
        with urllib.request.urlopen(self.url + "/api/jobs/" + job["id"]) as response:
            self.assertEqual(json.load(response)["job"]["status"], "awaiting_approval")
        self.assertEqual(self.tags, ["wallpaper-draft"])
        with ThreadPoolExecutor(max_workers=2) as pool:
            jobs = list(pool.map(lambda _: self.post(f"/api/jobs/{job['id']}/approve", {"version": 1}), range(2)))
        self.assertTrue(all(j["id"] == job["id"] and j["status"] == "running" for j in jobs))
        self.assertEqual(self.tags, ["wallpaper-draft", "wallpaper-parallax"])


if __name__ == "__main__":
    unittest.main()
