from __future__ import annotations

import copy
import hashlib
import ipaddress
import json
import math
import os
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


def environment(name: str, default: str = "") -> str:
    direct, filename = os.getenv(name, ""), os.getenv(name + "_FILE", "")
    if direct and filename:
        raise ValueError(f"Set only one of {name} and its file input")
    if filename:
        path = Path(filename).resolve()
        repository = Path(__file__).resolve().parent.parent
        if path.is_relative_to(repository):
            relative = path.relative_to(repository)
            if relative.parts[0] not in (".secrets", ".runtime", ".local") and path.suffix not in (".secret", ".key", ".pem") and not path.name.startswith(".env"):
                raise ValueError("File-based configuration inside the repository must use an ignored runtime location")
        return path.read_text(encoding="utf-8").strip()
    return direct or default


def validate_secret(value: str, minimum: int = 43, entropy: float = 180) -> None:
    if not isinstance(value, str) or len(value) < minimum:
        raise ValueError("A required secret does not meet the configured length threshold")
    counts = Counter(value)
    estimate = -sum((v / len(value)) * math.log2(v / len(value)) for v in counts.values()) * len(value)
    if estimate < entropy or len(counts) < 12 or any(c.isspace() for c in value):
        raise ValueError("A required secret does not meet the configured entropy threshold")


@dataclass
class BootSettings:
    database_url: str = field(default_factory=lambda: environment("DATABASE_URL", "sqlite:///.runtime/arena.sqlite3"))
    auth_database_url: str = field(default_factory=lambda: environment("AUTH_DATABASE_URL", "sqlite:///.runtime/access.sqlite3"))
    stockfish_path: str = field(default_factory=lambda: environment("STOCKFISH_PATH", "stockfish"))
    admin_token: str = field(default_factory=lambda: environment("ADMIN_TOKEN"), repr=False)
    session_secret: str = field(default_factory=lambda: environment("SESSION_SECRET"), repr=False)
    totp_secret: str = field(default_factory=lambda: environment("TOTP_SECRET"), repr=False)
    room_secret: str = field(default_factory=lambda: environment("ROOM_SECRET"), repr=False)
    previous_session_secrets: list[str] = field(default_factory=lambda: [x for x in environment("PREVIOUS_SESSION_SECRETS").split(",") if x], repr=False)
    public_base_url: str = field(default_factory=lambda: environment("PUBLIC_BASE_URL"))
    control_path: str = field(default_factory=lambda: environment("CONTROL_PATH"), repr=False)
    bind_host: str = field(default_factory=lambda: environment("BIND_HOST", "0.0.0.0"))
    port: int = field(default_factory=lambda: int(environment("PORT", "8000")))
    worker_poll_seconds: float = field(default_factory=lambda: float(environment("WORKER_POLL_SECONDS", ".4")))


settings = BootSettings()


def default_parameters() -> dict[str, Any]:
    levels = []
    for i, (elo, time_ms, depth) in enumerate([(400, 100, 6), (1320, 200, 10), (1900, 350, 14), (2300, 600, 18), (None, 1000, 22)]):
        levels.append({"name": f"L{i+1}", "opponent": "random" if i == 0 else "stockfish", "elo": elo,
                       "limit_strength": i in (1, 2, 3), "think_ms": time_ms, "depth": depth,
                       "threads": 1, "random_bot": i == 0, "skill": 20, "nodes_per_ms": 100, "hash_mb": 16})
    return {"search_mode": "native", "levels": levels, "bo3": {"wins_to_advance": 2, "losses_to_end": 2, "draws_to_end": 3},
            "max_plies": 240, "weights": {"accuracy": .55, "legal": .25, "result": .20},
            "effective_min": 5, "effective_max": 95, "legal_threshold": 80, "legal_penalty": .5,
            "l5_anchor": 3650, "anchors": [400, 1320, 1900, 2300], "min_effective_l5": 8,
            "performance": {"loss_scale": 100, "accuracy_weight": 1, "loss_weight": 1},
            "accuracy": {"cp_coefficient": .00368208, "scale": 103.1668, "decay": .04354,
                         "offset": 3.1669, "window": 4, "min_weight": .01, "harmonic_floor": 1, "precision": 6},
            "judge": {"depth": 16, "think_ms": 500, "threads": 1, "nodes_per_ms": 100, "hash_mb": 16, "mate_cp": 100000},
            "default_mode": "manual", "engine_identity": {"name": "Stockfish", "version": "17.1", "sha256": ""}, "seed": 0}


SITE_DEFAULTS = {
    "public_base_url": "", "path_prefix_aliases": [], "engine_concurrency": 1, "task_queue_limit": 128, "engine_timeout_seconds": 120,
    "task_lease_seconds": 150, "task_retry_limit": 3, "worker_poll_seconds": .4,
    "db_pool_size": 5, "db_pool_timeout": 30, "db_connect_timeout": 30, "sqlite_busy_timeout_ms": 30000,
    "sse_poll_seconds": .5, "sse_heartbeat_seconds": 15, "watcher_ttl_seconds": 45,
    "move_timeout_seconds": 180, "move_max_chars": 5, "body_max_bytes": 65536,
    "agent_http_timeout_seconds": 30, "agent_poll_seconds": 1, "review_worst_moves": 5,
    "public_rate_window": 60, "public_rate_limit": 120, "create_rate_limit": 10,
    "join_rate_limit": 30, "move_rate_limit": 90, "login_rate_limit": 10, "login_rate_window": 60,
    "login_fail_threshold": 5, "login_backoff_base": 2, "login_lock_seconds": 900,
    "login_max_backoff": 60, "login_min_delay_seconds": .35, "login_jitter_seconds": .05,
    "session_idle_seconds": 1800, "session_absolute_seconds": 28800, "max_admin_sessions": 3,
    "confirmation_ttl_seconds": 120, "csrf_ttl_seconds": 1800, "totp_enabled": True, "csp_enabled": True,
    "trusted_proxy_cidrs": [], "admin_ip_allowlist": [], "min_secret_length": 43, "min_secret_entropy": 180,
    "https_required": True, "hsts_seconds": 31536000, "coop_coep": False, "control_path": "",
    "login_identifier_enabled": False, "login_alerts": True, "rate_retention_seconds": 86400,
    "events_retention_seconds": 604800, "engine_hash_mb": 16,
    "argon_time_cost": 3, "argon_memory_cost": 65536, "argon_parallelism": 1,
    "recovery_code_count": 10, "totp_valid_window": 1, "auth_hash_concurrency": 1, "watch_cookie_seconds": 86400,
}


def _environment_site() -> dict:
    result = copy.deepcopy(SITE_DEFAULTS)
    for key, default in SITE_DEFAULTS.items():
        if key in ("public_base_url", "control_path"):
            continue
        value = environment(key.upper())
        if not value:
            continue
        try:
            if isinstance(default, bool):
                if value.lower() not in ("true", "false", "1", "0"):
                    raise ValueError()
                result[key] = value.lower() in ("true", "1")
            elif isinstance(default, (list, dict)):
                result[key] = json.loads(value)
            elif isinstance(default, int):
                result[key] = int(value)
            elif isinstance(default, float):
                result[key] = float(value)
            else:
                result[key] = value
        except (ValueError, TypeError):
            raise ValueError(f"Invalid configuration for {key}") from None
    return result


def get_site() -> dict:
    result = _environment_site()
    try:
        from .db import SiteConfig, session
        with session() as db:
            row = db.get(SiteConfig, 1)
            if row:
                result.update(row.data)
    except ImportError:
        pass
    return result


def validate_site(data: dict) -> dict:
    if not isinstance(data, dict) or set(data) - set(SITE_DEFAULTS):
        raise ValueError("Unknown site setting")
    result = get_site()
    result.update(copy.deepcopy(data))
    for key, default in SITE_DEFAULTS.items():
        value = result[key]
        if isinstance(default, bool):
            if type(value) is not bool:
                raise ValueError(f"{key}: boolean required")
        elif isinstance(default, (int, float)):
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0 or (value == 0 and key not in ("totp_valid_window", "login_jitter_seconds")):
                raise ValueError(f"{key}: positive finite value required")
            if isinstance(default, int) and type(value) is not int:
                raise ValueError(f"{key}: integer required")
        elif isinstance(default, list):
            if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
                raise ValueError(f"{key}: CIDR array required")
            if key == "path_prefix_aliases":
                from .links import normalize_base
                from urllib.parse import urlsplit
                if any(not prefix.startswith("/") or prefix.startswith("//") for prefix in value if prefix):
                    raise ValueError("Path aliases must be rooted path prefixes")
                result[key] = sorted({urlsplit(normalize_base("https://localhost" + prefix)).path for prefix in value if prefix})
            else:
                for cidr in value:
                    ipaddress.ip_network(cidr, strict=False)
        elif not isinstance(value, str):
            raise ValueError(f"{key}: text required")
    if result["public_base_url"]:
        from .links import normalize_base
        result["public_base_url"] = normalize_base(result["public_base_url"])
    path = result["control_path"]
    if path and (not re.fullmatch(r"/[A-Za-z0-9_-]{24,128}", path) or path in ("/api", "/join", "/watch")):
        raise ValueError("Private control route must be one opaque path segment")
    bounds = {"argon_memory_cost": (19456, 1048576), "argon_time_cost": (2, 20),
              "argon_parallelism": (1, 16), "recovery_code_count": (1, 100), "totp_valid_window": (0, 10)}
    for key, (minimum, maximum) in bounds.items():
        if not minimum <= result[key] <= maximum:
            raise ValueError(f"{key}: value is outside the supported interval")
    if result["session_idle_seconds"] > result["session_absolute_seconds"]:
        raise ValueError("Idle timeout exceeds absolute timeout")
    if result["task_lease_seconds"] <= result["engine_timeout_seconds"]:
        raise ValueError("Task lease must exceed the engine deadline")
    if settings.admin_token:
        validate_secret(settings.admin_token, result["min_secret_length"], result["min_secret_entropy"])
    validate_secret(settings.session_secret, result["min_secret_length"], result["min_secret_entropy"])
    if result["totp_enabled"]:
        import pyotp
        try:
            if len(settings.totp_secret) < 32:
                raise ValueError()
            pyotp.TOTP(settings.totp_secret).now()
        except Exception:
            raise ValueError("TOTP requires a valid injected secret") from None
    return result


def save_site(data: dict) -> dict:
    from .db import SiteConfig, session, refresh_pool_configuration
    from urllib.parse import urlsplit
    previous = get_site()
    result = validate_site(data)
    prefixes = set(result["path_prefix_aliases"])
    for base in (previous["public_base_url"], result["public_base_url"], settings.public_base_url):
        if base:
            path = urlsplit(base).path.rstrip("/")
            if path:
                prefixes.add(path)
    result["path_prefix_aliases"] = sorted(prefixes)
    with session() as db:
        row = db.get(SiteConfig, 1, with_for_update=True)
        if row:
            row.data = result
            row.revision += 1
        else:
            db.add(SiteConfig(id=1, data=result, revision=1))
    refresh_pool_configuration(result)
    return result


def validate_parameters(data: dict) -> dict:
    expected_keys = set(default_parameters())
    if not isinstance(data, dict) or set(data) not in (expected_keys, expected_keys - {"search_mode"}):
        raise ValueError("A complete scoring snapshot is required")
    data = copy.deepcopy(data)
    search_mode = data.get("search_mode", "fixed_work")
    if search_mode not in ("native", "fixed_work"):
        raise ValueError("Search mode must be native or fixed_work")
    if not isinstance(data["levels"], list) or len(data["levels"]) != 5:
        raise ValueError("Exactly five levels are required")
    def positive(v, name, integer=False):
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v <= 0 or (integer and type(v) is not int):
            raise ValueError(f"{name}: positive finite {'integer' if integer else 'number'} required")
    expected_level_keys = set(default_parameters()["levels"][0])
    for index, level in enumerate(data["levels"]):
        if not isinstance(level, dict) or set(level) != expected_level_keys:
            raise ValueError("Incomplete level configuration")
        if level["opponent"] not in ("random", "stockfish") or not isinstance(level["name"], str):
            raise ValueError("Invalid opponent or name")
        for b in ("limit_strength", "random_bot"):
            if type(level[b]) is not bool:
                raise ValueError(f"{b}: boolean required")
        if level["elo"] is not None:
            positive(level["elo"], "elo", True)
        if level["limit_strength"] and (level["elo"] is None or not 1320 <= level["elo"] <= 3190):
            raise ValueError("The pinned engine's calibrated UCI strength range is 1320–3190")
        for k in ("think_ms", "depth", "threads", "nodes_per_ms", "hash_mb"):
            positive(level[k], k, True)
        if type(level["skill"]) is not int or not 0 <= level["skill"] <= 20:
            raise ValueError("Skill must be 0–20")
        if search_mode == "fixed_work" and level["threads"] != 1:
            raise ValueError("Fixed-work snapshots require Threads=1")
    for value in data["bo3"].values():
        positive(value, "bo3", True)
    if set(data["bo3"]) != {"wins_to_advance", "losses_to_end", "draws_to_end"}:
        raise ValueError("Incomplete series rules")
    positive(data["max_plies"], "max_plies", True)
    if set(data["weights"]) != {"accuracy", "legal", "result"} or any(not isinstance(x, (int, float)) or isinstance(x, bool) or x < 0 for x in data["weights"].values()) or abs(sum(data["weights"].values()) - 1) > 1e-9:
        raise ValueError("Score weights must be nonnegative and sum to one")
    if not 0 <= data["effective_min"] < data["effective_max"] <= 100:
        raise ValueError("Effective-move interval is invalid")
    if not 0 <= data["legal_threshold"] <= 100 or not 0 <= data["legal_penalty"] <= 1:
        raise ValueError("Legal gate is invalid")
    if len(data["anchors"]) != 4 or sorted(data["anchors"]) != data["anchors"] or data["l5_anchor"] <= data["anchors"][-1]:
        raise ValueError("Four increasing anchors below the final anchor are required")
    for v in data["anchors"] + [data["l5_anchor"]]:
        positive(v, "anchor")
    positive(data["min_effective_l5"], "min_effective_l5", True)
    if set(data["performance"]) != set(default_parameters()["performance"]):
        raise ValueError("Incomplete performance coefficients")
    for k, v in data["performance"].items():
        positive(v, "performance." + k)
    if set(data["accuracy"]) != set(default_parameters()["accuracy"]):
        raise ValueError("Incomplete accuracy coefficients")
    for k, v in data["accuracy"].items():
        positive(v, "accuracy." + k, k in ("window", "precision"))
    if data["accuracy"]["precision"] > 12:
        raise ValueError("Numeric precision must be at most twelve decimal places")
    if set(data["judge"]) != set(default_parameters()["judge"]):
        raise ValueError("Incomplete judge configuration")
    for k, v in data["judge"].items():
        positive(v, "judge." + k, True)
    if search_mode == "fixed_work" and data["judge"]["threads"] != 1:
        raise ValueError("Fixed-work judge snapshots require Threads=1")
    if data["default_mode"] not in ("manual", "auto") or type(data["seed"]) is not int:
        raise ValueError("Invalid mode or seed")
    if set(data["engine_identity"]) != {"name", "version", "sha256"} or not all(isinstance(v, str) for v in data["engine_identity"].values()):
        raise ValueError("Engine identity is required")
    digest = data["engine_identity"]["sha256"]
    if digest and not re.fullmatch(r"[a-fA-F0-9]{64}", digest):
        raise ValueError("Engine digest must be SHA256")
    return data


def snapshot_digest(snapshot: dict) -> str:
    return hashlib.sha256(json.dumps(snapshot, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def get_parameters():
    from sqlalchemy import select
    from .db import ParameterVersion, session
    with session() as db:
        value = db.scalars(select(ParameterVersion).order_by(ParameterVersion.id.desc())).first()
        if value is None:
            raise RuntimeError("Parameter migration has not run")
        db.expunge(value)
        return value


def create_parameter_version(snapshot: dict):
    import time
    from .db import ParameterVersion, session
    checked = validate_parameters(snapshot)
    with session() as db:
        row = ParameterVersion(snapshot=checked, digest=snapshot_digest(checked), created_at=time.time())
        db.add(row)
        db.flush()
        db.expunge(row)
        return row


def validate_boot() -> dict:
    if settings.auth_database_url == settings.database_url:
        raise ValueError("Separate game and authentication stores are required")
    site = validate_site({})
    validate_secret(settings.admin_token, site["min_secret_length"], site["min_secret_entropy"])
    if settings.admin_token == settings.session_secret:
        raise ValueError("Independent administrative and session secrets are required")
    if settings.room_secret:
        validate_secret(settings.room_secret, site["min_secret_length"], site["min_secret_entropy"])
    for key in settings.previous_session_secrets:
        validate_secret(key, site["min_secret_length"], site["min_secret_entropy"])
    if settings.public_base_url:
        from .links import normalize_base
        settings.public_base_url = normalize_base(settings.public_base_url)
    return site
