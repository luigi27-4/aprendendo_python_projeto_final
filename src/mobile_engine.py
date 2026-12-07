"""Install models and connect to the Android app's private runtime."""

import hashlib
import json
import re
import secrets
import shutil
import ssl
import tempfile
import time
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

import certifi

from core import LocalModel

DEFAULT_MODEL = "qwen2.5-0.5b-instruct-q4_k_m.gguf"
MODEL_URL = (
    "https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/main/"
    + DEFAULT_MODEL
)
MODEL_SIZE = 491_400_032
MODEL_HASH = "74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db"


class MobileEngine:
    def __init__(self, root):
        self.models = root / "models"
        self.exchange = root / "engine"
        self.active = None

    def list_models(self):
        return sorted(
            path.name
            for path in self.models.glob("*.gguf")
            if self.ready(path.name)
        )

    def ready(self, name=DEFAULT_MODEL):
        if not re.fullmatch(r"[a-zA-Z0-9_.-]{1,160}\.gguf", name):
            return False
        path = self.models / name
        try:
            with path.open("rb") as file:
                return file.read(4) == b"GGUF" and (
                    name != DEFAULT_MODEL or path.stat().st_size == MODEL_SIZE
                )
        except OSError:
            return False

    def download(self, on_progress):
        if self.ready():
            return DEFAULT_MODEL
        self.models.mkdir(parents=True, exist_ok=True)
        self.check_space(MODEL_SIZE)
        ssl_context = ssl.create_default_context(cafile=certifi.where())
        with urlopen(MODEL_URL, timeout=45, context=ssl_context) as source:
            self.save(
                source, DEFAULT_MODEL, MODEL_SIZE, on_progress, MODEL_HASH
            )
        return DEFAULT_MODEL

    def import_model(self, source, on_progress):
        source = Path(source)
        name = re.sub(r"[^a-zA-Z0-9_.-]", "_", source.stem)[:120]
        name = f"{name.strip('._-') or 'modelo'}-{secrets.token_hex(4)}.gguf"
        self.models.mkdir(parents=True, exist_ok=True)
        size = source.stat().st_size
        self.check_space(size)
        with source.open("rb") as file:
            self.save(file, name, size, on_progress)
        return name

    def check_space(self, size):
        if shutil.disk_usage(self.models).free < size + 64 * 1024 * 1024:
            raise ValueError(
                "Libere espaço no dispositivo para guardar o modelo."
            )

    def save(self, source, name, size, progress, expected_hash=None):
        digest = hashlib.sha256()
        amount = 0
        if source.read(4) != b"GGUF":
            raise ValueError("O arquivo não é um modelo GGUF válido.")
        with tempfile.NamedTemporaryFile(
            dir=self.models, suffix=".part", delete=False
        ) as target:
            temporary = Path(target.name)
            try:
                chunk = b"GGUF"
                while chunk:
                    amount += len(chunk)
                    if amount > size:
                        raise ValueError("O tamanho do modelo não confere.")
                    target.write(chunk)
                    digest.update(chunk)
                    progress(amount / size)
                    chunk = source.read(1024 * 1024)
                if amount != size or (
                    expected_hash and digest.hexdigest() != expected_hash
                ):
                    raise ValueError("O modelo não passou na verificação.")
                target.close()
                temporary.replace(self.models / name)
            finally:
                target.close()
                temporary.unlink(missing_ok=True)

    def connect(self, selected=None):
        name = selected or DEFAULT_MODEL
        if not self.ready(name):
            raise ValueError(
                "Baixe o modelo rápido ou importe um arquivo GGUF."
            )
        if self.active and self.active[0] == name:
            try:
                self.active[1].request("/health", timeout=2)
                return self.active[1]
            except (OSError, URLError):
                self.active = None
        self.exchange.mkdir(parents=True, exist_ok=True)
        request_id = secrets.token_hex(16)
        key = secrets.token_hex(32)
        request = {"id": request_id, "file": name, "key": key}
        temporary = self.exchange / "request.tmp"
        temporary.write_text(json.dumps(request), encoding="utf-8")
        temporary.replace(self.exchange / "request.json")
        deadline = time.monotonic() + 90
        client = None
        while time.monotonic() < deadline:
            if client:
                try:
                    client.request("/health", timeout=2)
                    self.active = (name, client)
                    return client
                except (OSError, URLError):
                    pass
            else:
                result = self.read_response(request_id)
                if result:
                    if result.get("error"):
                        raise ValueError(result["error"])
                    client = LocalModel(result["port"], api_key=key)
            time.sleep(0.25)
        raise ValueError(
            "O modelo não carregou. Tente o modelo rápido ou um GGUF menor."
        )

    def read_response(self, request_id):
        try:
            response = json.loads(
                (self.exchange / "response.json").read_text(encoding="utf-8")
            )
        except (OSError, ValueError):
            return None
        return response if response.get("id") == request_id else None
