import asyncio
import hashlib
import io
import json
import os
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from core import Agent, ExternalModel, Files, History, LocalModel
from mobile_engine import MobileEngine


class CoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.files = Files(Path(self.temp.name) / "workspace")

    def test_escape_and_special_paths(self):
        for path in [
            "../out",
            "/out",
            "C:/out",
            "a\\b",
            ".hidden",
            "a/../b",
            "a//b",
            "NUL.txt",
            "a\x00b",
            "a.",
        ]:
            with self.subTest(path=path), self.assertRaises(ValueError):
                self.files.write(path, "bad", None)
        self.assertEqual(self.files.list(), [])

    def test_write_read_conflict_and_limits(self):
        self.files.write("pasta/nota.txt", "olá", None)
        self.assertEqual(self.files.read("pasta/nota.txt"), "olá")
        with self.assertRaises(ValueError):
            self.files.write("pasta/nota.txt", "overwrite", None)
        self.files.write(
            "pasta/nota.txt", "novo", self.files.digest("pasta/nota.txt")
        )
        self.assertEqual(self.files.list(), ["pasta/nota.txt"])
        with self.assertRaises(ValueError):
            self.files.write("big.txt", "ç" * 32001, None)

    def test_symlink_escape(self):
        outside = Path(self.temp.name) / "outside"
        outside.mkdir()
        try:
            (self.files.root / "link").symlink_to(
                outside, target_is_directory=True
            )
        except OSError:
            self.skipTest("Sistema não permite criar symlink sem privilégio")
        with self.assertRaises(ValueError):
            self.files.write("link/x.txt", "bad", None)

    def test_history_persistence(self):
        path = Path(self.temp.name) / "history.db"
        h = History(path)
        h.add("user", "oi")
        h.db.close()
        h = History(path)
        self.addCleanup(h.db.close)
        self.assertEqual(h.recent(), [{"role": "user", "content": "oi"}])
        h.clear()
        self.assertEqual(h.recent(), [])

    def test_agent_read_then_propose_never_writes(self):
        self.files.write("nota.txt", "original", None)
        responses = iter([
            '{"tool":"read_file","args":{"path":"nota.txt"}}',
            '{"tool":"write_file","args":{"path":"nota.txt","content":"novo"}}',
        ])

        class Model:
            def chat(self, messages):
                return next(responses)

        _, pending = Agent(self.files, Model()).run([
            {"role": "user", "content": "edite"}
        ])
        self.assertEqual(self.files.read("nota.txt"), "original")
        self.files.write(**{
            "name": pending["path"],
            "content": pending["content"],
            "expected": pending["expected"],
        })
        self.assertEqual(self.files.read("nota.txt"), "novo")

    def test_unknown_tool_and_round_limit(self):
        class Model:
            def chat(self, messages):
                return '{"tool":"shell","args":{"command":"anything"}}'

        reply, pending = Agent(self.files, Model()).run([])
        self.assertIn("Limite", reply)
        self.assertIsNone(pending)
        self.assertEqual(self.files.list(), [])

    def test_local_http_contract_and_redirect_block(self):
        requests = []

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b'{"status":"ok"}')

            def do_POST(self):
                body = json.loads(
                    self.rfile.read(int(self.headers["Content-Length"]))
                )
                requests.append((self.path, body))
                if body["messages"] == []:
                    self.send_response(302)
                    self.send_header("Location", "http://example.com/")
                    self.end_headers()
                else:
                    self.send_response(200)
                    self.end_headers()
                    self.wfile.write(
                        b'{"choices":[{"message":{"content":"ola"}}]}'
                    )

        server = HTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            model = LocalModel(server.server_port)
            self.assertEqual(model.health(), {"status": "ok"})
            self.assertEqual(
                model.chat([{"role": "user", "content": "oi"}]), "ola"
            )
            self.assertEqual(requests[0][0], "/v1/chat/completions")
            self.assertFalse(requests[0][1]["stream"])
            with self.assertRaises(ValueError):
                model.chat([])
        finally:
            server.shutdown()
            server.server_close()
            thread.join()


class UIFlowTests(unittest.TestCase):
    def test_ui_review_approve_and_reject(self):
        import flet as ft

        import main

        class Page:
            def add(self, *controls):
                self.controls = controls

            def update(self):
                pass

        def walk(control):
            yield control
            for attr in ("controls",):
                for child in getattr(control, attr, None) or []:
                    yield from walk(child)
            content = getattr(control, "content", None)
            if isinstance(content, ft.Control):
                yield from walk(content)

        with (
            tempfile.TemporaryDirectory() as temp,
            patch.dict(os.environ, {"FLET_APP_STORAGE_DATA": temp}),
        ):
            page = Page()
            asyncio.run(main.main(page))
            controls = list(walk(page.controls[0]))
            selectors = {
                c.label: c for c in controls if isinstance(c, ft.Dropdown)
            }
            self.assertEqual(selectors["Tema"].value, "matrix")
            self.assertEqual(selectors["Modelo local"].value, "auto")
            file_panel = next(
                c for c in controls if isinstance(c, ft.ExpansionTile)
            )
            self.assertFalse(file_panel.visible)
            selectors["Tema"].value = "light"
            selectors["Tema"].on_select(None)
            self.assertEqual(page.theme_mode, ft.ThemeMode.LIGHT)
            selectors["Modo"].value = "work"
            selectors["Modo"].on_select(None)
            self.assertTrue(file_panel.visible)
            fields = {
                c.label: c for c in controls if isinstance(c, ft.TextField)
            }
            buttons = {
                c.content: c
                for c in controls
                if isinstance(c, ft.Button) and isinstance(c.content, str)
            }
            fields["Conteúdo UTF-8 (até 64 KB)"].value = "primeiro"
            buttons["Revisar gravação"].on_click(None)
            target = Path(temp) / "workspace" / "notas.txt"
            self.assertFalse(target.exists())
            self.assertTrue(buttons["Aprovar gravação"].visible)
            buttons["Aprovar gravação"].on_click(None)
            self.assertEqual(target.read_text(), "primeiro")
            fields["Conteúdo UTF-8 (até 64 KB)"].value = "recusado"
            buttons["Revisar gravação"].on_click(None)
            buttons["Recusar"].on_click(None)
            self.assertEqual(target.read_text(), "primeiro")
            asyncio.run(page.on_disconnect(None))
            reopened = Page()
            asyncio.run(main.main(reopened))
            self.assertEqual(reopened.theme_mode, ft.ThemeMode.LIGHT)
            self.assertTrue(
                next(
                    c
                    for c in walk(reopened.controls[0])
                    if isinstance(c, ft.ExpansionTile)
                ).visible
            )
            asyncio.run(reopened.on_disconnect(None))


class ExternalModelTests(unittest.TestCase):
    def test_provider_formats_and_authentication(self):
        messages = [
            {"role": "system", "content": "Instruções"},
            {"role": "user", "content": "Oi"},
        ]
        cases = [
            (
                "custom",
                "/chat/completions",
                "Authorization",
                "Bearer test-key",
                {"choices": [{"message": {"content": "OK"}}]},
            ),
            (
                "anthropic",
                "/messages",
                "X-api-key",
                "test-key",
                {"content": [{"type": "text", "text": "OK"}]},
            ),
        ]
        for protocol, path, header, credential, response in cases:
            with self.subTest(protocol=protocol):
                model = ExternalModel(
                    "https://example.com/v1",
                    "test-model",
                    "test-key",
                    protocol,
                )
                with patch.object(
                    model.http,
                    "open",
                    return_value=io.BytesIO(json.dumps(response).encode()),
                ) as open_request:
                    self.assertEqual(model.chat(messages), "OK")
                request = open_request.call_args.args[0]
                self.assertEqual(
                    request.full_url, "https://example.com/v1" + path
                )
                self.assertEqual(request.get_header(header), credential)
                body = json.loads(request.data)
                self.assertEqual(
                    body["messages"],
                    messages[1:] if protocol == "anthropic" else messages,
                )
                if protocol == "anthropic":
                    self.assertEqual(body["system"], "Instruções")

    def test_external_chat_cannot_run_file_tools(self):
        class Model:
            def chat(self, messages):
                return '{"tool":"read_file","args":{"path":"nota.txt"}}'

        with patch.object(
            Files, "read", side_effect=AssertionError("unexpected file read")
        ):
            reply, proposal = Agent(Files, Model(), allow_files=False).run([])
        self.assertIn("read_file", reply)
        self.assertIsNone(proposal)


class MobileEngineTests(unittest.TestCase):
    def test_verified_download_and_rejected_partial_model(self):
        data = b"GGUF" + bytes(range(32))
        digest = hashlib.sha256(data).hexdigest()
        with tempfile.TemporaryDirectory() as directory:
            engine = MobileEngine(Path(directory))
            engine.models.mkdir()
            progress = []
            engine.save(
                io.BytesIO(data), "ok.gguf", len(data), progress.append, digest
            )
            self.assertEqual(engine.list_models(), ["ok.gguf"])
            self.assertEqual(progress[-1], 1)
            with self.assertRaises(ValueError):
                engine.save(
                    io.BytesIO(data[:-1]),
                    "short.gguf",
                    len(data),
                    progress.append,
                    digest,
                )
            self.assertEqual(list(engine.models.glob("*.part")), [])
            self.assertEqual(engine.list_models(), ["ok.gguf"])

    def test_launch_uses_private_request_and_reuses_loaded_model(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "personalizado.gguf"
            source.write_bytes(b"GGUFdummy model for test")
            engine = MobileEngine(root)
            name = engine.import_model(source, lambda progress: None)
            seen = []

            def reply(request_id):
                request = json.loads(
                    (engine.exchange / "request.json").read_text()
                )
                self.assertEqual(request["id"], request_id)
                self.assertEqual(request["file"], name)
                seen.append(request)
                return {"id": request_id, "port": 35891}

            with (
                patch.object(engine, "read_response", side_effect=reply),
                patch.object(
                    LocalModel, "request", return_value={"status": "ok"}
                ),
                patch("mobile_engine.time.sleep"),
            ):
                client = engine.connect(name)
                self.assertIs(engine.connect(name), client)
            self.assertEqual(len(seen), 1)
            self.assertEqual(client.api_key, seen[0]["key"])
            self.assertEqual(len(client.api_key), 64)


if __name__ == "__main__":
    unittest.main()
