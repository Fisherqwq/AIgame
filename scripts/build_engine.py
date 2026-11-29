from __future__ import annotations

import argparse
import hashlib
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import tempfile
import urllib.request
import zipfile

SOURCE_URL = "https://codeload.github.com/official-stockfish/Stockfish/zip/refs/tags/sf_17.1"
SOURCE_SHA256 = "8176a590c66780132e3e62bafdde2f46612478af5f6143959792d2230917f828"
SOURCES = "benchmark.cpp bitboard.cpp evaluate.cpp main.cpp misc.cpp movegen.cpp movepick.cpp position.cpp search.cpp thread.cpp timeman.cpp tt.cpp uci.cpp ucioption.cpp tune.cpp syzygy/tbprobe.cpp nnue/nnue_accumulator.cpp nnue/nnue_misc.cpp nnue/features/half_ka_v2_hm.cpp nnue/network.cpp engine.cpp score.cpp memory.cpp".split()


def fetch(url):
    with urllib.request.urlopen(url, timeout=180) as response:
        return response.read()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default=".engine")
    parser.add_argument("--compiler", default=os.environ.get("CXX", "c++"))
    parser.add_argument("--source-archive")
    args = parser.parse_args()
    target = Path(args.output).resolve()
    target.mkdir(parents=True, exist_ok=True)
    archive = Path(args.source_archive).read_bytes() if args.source_archive else fetch(SOURCE_URL)
    if hashlib.sha256(archive).hexdigest() != SOURCE_SHA256:
        raise SystemExit("Engine source integrity check failed")
    (target / "source.zip").write_bytes(archive)
    with tempfile.TemporaryDirectory(prefix="arena-engine-") as work:
        bundle = Path(work) / "source.zip"
        bundle.write_bytes(archive)
        with zipfile.ZipFile(bundle) as z:
            z.extractall(work)
        root = next(Path(work).glob("Stockfish-*"))
        source = root / "src"
        search = source / "search.cpp"
        code = search.read_text(encoding="utf-8")
        original = "static PRNG rng(now());"
        if code.count(original) != 1:
            raise SystemExit("Engine seed patch target changed")
        code = "#include <cstdlib>\n" + code.replace(original, 'PRNG rng(std::strtoull(std::getenv("ARENA_ENGINE_SEED") ? std::getenv("ARENA_ENGINE_SEED") : "1", nullptr, 10) | 1ULL);')
        search.write_text(code, encoding="utf-8")
        misc = source / "misc.cpp"
        code = misc.read_text(encoding="utf-8")
        if '"Stockfish "' not in code:
            raise SystemExit("Engine identity patch target changed")
        code = code.replace('"Stockfish "', '"Stockfish ArenaSeed-1 "', 1)
        misc.write_text(code, encoding="utf-8")
        headers = (source / "evaluate.h").read_text(encoding="utf-8")
        for name in sorted(set(re.findall(r'nn-[a-f0-9]+\.nnue', headers))):
            dest = target / name
            data = dest.read_bytes() if dest.exists() else fetch("https://raw.githubusercontent.com/official-stockfish/networks/master/" + name)
            if not hashlib.sha256(data).hexdigest().startswith(name[3:-5]):
                raise SystemExit("Network integrity check failed")
            dest.write_bytes(data)
        binary = target / ("stockfish.exe" if os.name == "nt" else "stockfish")
        compiler = shlex.split(args.compiler, posix=os.name != "nt")
        flags = ["-std=c++17", "-O2", "-DNDEBUG", "-DNNUE_EMBEDDING_OFF", "-DGIT_DATE=0", "-pthread"]
        objects = []
        for filename in SOURCES:
            obj = Path(work) / (filename.replace("/", "_") + ".o")
            subprocess.run(compiler + flags + ["-c", filename, "-o", str(obj)], cwd=source, check=True)
            objects.append(str(obj))
        libraries = ["-lws2_32", "-ladvapi32"] if os.name == "nt" else []
        subprocess.run(compiler + ["-pthread"] + objects + libraries + ["-o", str(binary)], cwd=source, check=True)
        shutil.copy2(root / "Copying.txt", target / "LICENSE.Stockfish")
        with zipfile.ZipFile(target / "arena-source.zip", "w", zipfile.ZIP_DEFLATED) as patched:
            for path in root.rglob("*"):
                if path.is_file():
                    patched.write(path, path.relative_to(root))
        print("Seeded engine built:", binary)
        print("Binary SHA256:", hashlib.sha256(binary.read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
