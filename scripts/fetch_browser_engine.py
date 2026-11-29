from __future__ import annotations

import argparse
import base64
import hashlib
import io
from pathlib import Path
import tarfile
import urllib.request

URL = "https://registry.npmjs.org/stockfish/-/stockfish-17.1.0.tgz"
INTEGRITY = "LvxdOzngaMjwdDKkZML4riABX9EWUkIE2ZJUsNvR2yFnM4WLiM6ggEXcBY8v53dK7uAfbxdJFcBiKTIQyGg6Zg=="


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="arena/static/vendor")
    parser.add_argument("--archive")
    parser.add_argument("--download-timeout", type=float, default=180)
    args = parser.parse_args()
    if args.archive:
        archive = Path(args.archive).read_bytes()
    else:
        with urllib.request.urlopen(URL, timeout=args.download_timeout) as response:
            archive = response.read()
    if base64.b64encode(hashlib.sha512(archive).digest()).decode() != INTEGRITY:
        raise SystemExit("Browser engine integrity check failed")
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    wanted = {"stockfish-17.1-lite-single-03e3232.js", "stockfish-17.1-lite-single-03e3232.wasm"}
    found = set()
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:gz") as bundle:
        for item in bundle.getmembers():
            name = Path(item.name).name
            if item.isfile() and (name in wanted or name.lower() in ("copying", "copying.txt", "license")):
                content = bundle.extractfile(item).read()
                target = output / (name if name in wanted else "LICENSE.Stockfish")
                target.write_bytes(content)
                if name in wanted:
                    found.add(name)
    if found != wanted:
        raise SystemExit("Pinned browser engine package layout changed")
    print("Local browser engine assets verified:", ", ".join(sorted(found)))


if __name__ == "__main__":
    main()
