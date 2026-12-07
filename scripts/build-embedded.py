"""Include the official llama.cpp runtime in the generated Android app."""

import hashlib
import shutil
import sys
import tarfile
from pathlib import Path

from flet.cli import main
from flet_cli.commands.build import Command

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / ".toolchain" / "llama-b12244-android.tar.gz"
ARCHIVE_SHA256 = (
    "acdf81ade9c99b82623e01f8fc61eb19ffb20ff0fe040fda25436883303242bf"
)
LIBRARIES = {
    "libllama-server-impl.so",
    "libllama-common.so",
    "libmtmd.so",
    "libllama.so",
    "libggml.so",
    "libggml-base.so",
}


def embed_runtime(build):
    android = build.flutter_dir / "android/app/src/main"
    native = android / "jniLibs/arm64-v8a"
    native.mkdir(parents=True, exist_ok=True)
    activities = list((android / "kotlin").rglob("MainActivity.kt"))
    if len(activities) != 1:
        raise RuntimeError("A estrutura Android do Flet não é a esperada.")
    shutil.copyfile(ROOT / "android/MainActivity.kt", activities[0])
    included = set()
    with tarfile.open(ARCHIVE) as archive:
        for member in archive:
            if not member.isfile():
                continue
            name = Path(member.name).name
            if name == "LICENSE":
                destination = android / "assets/licenses/llama.cpp.txt"
                destination.parent.mkdir(parents=True, exist_ok=True)
            elif name == "llama-server":
                destination = native / "libmyollama_server.so"
            elif name in LIBRARIES or (
                name.startswith("libggml-cpu-android_")
                and name.endswith(".so")
            ):
                destination = native / name
            else:
                continue
            with archive.extractfile(member) as source:
                with destination.open("wb") as output:
                    shutil.copyfileobj(source, output)
            included.add(name)
    if not (LIBRARIES | {"llama-server", "LICENSE"}) <= included:
        raise RuntimeError("O pacote do motor Android está incompleto.")


def run():
    with ARCHIVE.open("rb") as archive:
        digest = hashlib.file_digest(archive, "sha256").hexdigest()
    if digest != ARCHIVE_SHA256:
        raise RuntimeError("O hash do pacote oficial llama.cpp não confere.")
    original = Command.run_flutter

    def run_flutter(build):
        if build.target_platform == "apk":
            embed_runtime(build)
        return original(build)

    Command.run_flutter = run_flutter
    sys.argv[1:1] = [
        "build",
        "apk",
        "--android-legacy-packaging",
        "--build-number",
        "2",
    ]
    main()


if __name__ == "__main__":
    run()
