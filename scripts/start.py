from __future__ import annotations

import logging
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))


def main():
    from arena.config import environment, settings
    from alembic import command
    from alembic.config import Config
    try:
        workers = int(environment("WEB_WORKERS", "1"))
        keepalive = float(environment("HTTP_KEEPALIVE_SECONDS", "5"))
        graceful = float(environment("HTTP_GRACEFUL_SECONDS", "30"))
        if min(workers, keepalive, graceful) <= 0:
            raise ValueError()
        command.upgrade(Config(str(ROOT / "alembic.ini")), "head")
    except Exception:
        print("Startup validation or database migration failed; verify injected configuration", file=sys.stderr)
        raise SystemExit(1) from None
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    logging.getLogger("arena").info("HTTP settings: workers=%s keepalive_seconds=%s graceful_seconds=%s", workers, keepalive, graceful)
    import uvicorn
    uvicorn.run("arena.app:app", host=settings.bind_host, port=settings.port, workers=workers,
                access_log=False, proxy_headers=False, server_header=False,
                timeout_keep_alive=int(keepalive), timeout_graceful_shutdown=int(graceful))


if __name__ == "__main__":
    main()
