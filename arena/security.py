"""Authentication, authorization and request security boundaries."""
from __future__ import annotations

import asyncio
import base64
import hashlib
import hmac
import ipaddress
import json
import logging
import math
import re
import secrets
import threading
import time
from typing import Any

import pyotp
from argon2 import PasswordHasher, Type
from argon2.exceptions import VerificationError
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from fastapi import HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import delete, select, text
from starlette.exceptions import HTTPException as StarletteHTTPException

from . import db
from .config import get_site, settings

_COOKIE = "__Host-arena_sid"
_DENIAL = {"detail": "请求未获准"}
_lock = threading.RLock()


class _LiveHashSlots:
    def __init__(self) -> None:
        self._condition = threading.Condition()
        self._active = 0

    def __enter__(self) -> "_LiveHashSlots":
        with self._condition:
            while self._active >= max(1, int(get_site().get("auth_hash_concurrency", 1))):
                self._condition.wait(timeout=0.1)
            self._active += 1
        return self

    def __exit__(self, exc_type: Any, exc_value: Any, traceback: Any) -> None:
        with self._condition:
            self._active -= 1
            self._condition.notify_all()

    def configuration_changed(self) -> None:
        with self._condition:
            self._condition.notify_all()


_hash_slots = _LiveHashSlots()
_verifier = ""
_credential_fingerprint = ""
_totp_fingerprint = ""
_credential_strength = {"length": 0, "entropy": 0.0}
_epoch = ""
_key = b""
_previous_keys: list[bytes] = []
_room_keys: list[bytes] = []
_audit_keys: list[bytes] = []
_hasher = PasswordHasher(time_cost=3, memory_cost=65536, parallelism=1, hash_len=32, salt_len=16, type=Type.ID)


def _configured_hasher() -> PasswordHasher:
    site = get_site()
    return PasswordHasher(time_cost=max(2, int(site.get("argon_time_cost", 3))), memory_cost=max(19456, int(site.get("argon_memory_cost", 65536))), parallelism=max(1, int(site.get("argon_parallelism", 1))), hash_len=32, salt_len=16, type=Type.ID)


def token_hash(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _bytes(value: Any) -> bytes:
    return value if isinstance(value, bytes) else str(value or "").encode("utf-8")


def _derive(value: Any, purpose: bytes) -> bytes:
    return hmac.new(_bytes(value), b"arena:" + purpose, hashlib.sha256).digest()


def _security_value(session: Any, name: str, default: dict | None = None) -> dict:
    row = session.get(db.SecurityState, name)
    return dict(row.value) if row and isinstance(row.value, dict) else dict(default or {})


def _set_security_value(session: Any, name: str, value: dict) -> None:
    row = session.get(db.SecurityState, name)
    if row is None:
        session.add(db.SecurityState(key=name, value=dict(value)))
    else:
        row.value = dict(value)


def _secret_ok(value: str) -> bool:
    site = get_site()
    minimum = max(43, int(site.get("min_secret_length", 43)))
    entropy = max(180.0, float(site.get("min_secret_entropy", 180)))
    if len(value) < minimum:
        return False
    frequencies = {character: value.count(character) for character in set(value)}
    estimate = -sum((count / len(value)) * math.log2(count / len(value)) for count in frequencies.values()) * len(value)
    return estimate >= entropy


def _refresh_keys() -> None:
    global _key, _previous_keys, _room_keys, _audit_keys, _epoch, _verifier, _credential_fingerprint, _totp_fingerprint
    raw = str(settings.session_secret or "")
    candidate = _derive(raw, b"session")
    new_password = str(settings.admin_token or "")
    with _lock:
        changed = not _key or not hmac.compare_digest(candidate, _key) or bool(new_password) or _totp_fingerprint != token_hash(str(settings.totp_secret or ""))
        if not changed:
            return
        if not _secret_ok(raw):
            raise RuntimeError("SESSION_SECRET does not meet configured entropy requirements")
        if new_password:
            if hmac.compare_digest(new_password, raw):
                raise RuntimeError("Administrator and session credentials must be independent")
            if not _secret_ok(new_password):
                raise RuntimeError("ADMIN_TOKEN does not meet configured entropy requirements")
            with _hash_slots:
                _verifier = _configured_hasher().hash(new_password)
            _credential_fingerprint = hmac.new(candidate, _bytes(new_password), hashlib.sha256).hexdigest()
            counts = {character: new_password.count(character) for character in set(new_password)}
            _credential_strength.update(length=len(new_password), entropy=-sum((count / len(new_password)) * math.log2(count / len(new_password)) for count in counts.values()) * len(new_password))
            # Keep no recoverable administrator credential on the settings object or process environment.
            settings.admin_token = ""
            import os
            os.environ.pop("ADMIN_TOKEN", None)
        if not _verifier:
            raise RuntimeError("Administrator credential is required")
        old_keys = list(_previous_keys)
        if _key:
            old_keys.insert(0, _key)
        supplied = getattr(settings, "previous_session_secrets", []) or []
        if isinstance(supplied, str):
            supplied = [part.strip() for part in supplied.split(",") if part.strip()]
        old_keys.extend(_derive(value, b"session") for value in supplied)
        _key = candidate
        _previous_keys = list(dict.fromkeys(old_keys))[:8]
        room_secret = getattr(settings, "room_secret", "") or raw
        _room_keys = [_derive(room_secret, b"room")]
        _room_keys.extend(_derive(value, b"room") for value in supplied)
        # Preserve room envelopes during in-process rotation as well as configured restart rotation.
        _room_keys.extend(getattr(_refresh_keys, "room_history", []))
        _room_keys = list(dict.fromkeys(_room_keys))[:10]
        _refresh_keys.room_history = list(_room_keys)
        audit_secret = getattr(settings, "audit_secret", "") or raw
        _audit_keys = list(dict.fromkeys([_derive(audit_secret, b"audit")] + _audit_keys + [_derive(value, b"audit") for value in supplied]))[:10]
        _totp_fingerprint = token_hash(str(settings.totp_secret or ""))
        _epoch = hmac.new(_key, _bytes(_credential_fingerprint + "|" + _totp_fingerprint), hashlib.sha256).hexdigest()
    with db.auth_session() as session:
        previous = _security_value(session, "epoch").get("value")
        if previous != _epoch:
            session.execute(delete(db.AdminSession))
            session.execute(delete(db.Confirmation))
            session.execute(delete(db.RecoveryCode))
            _set_security_value(session, "totp_replay", {})
            _set_security_value(session, "epoch", {"value": _epoch})


def _seal(value: str, key: bytes, purpose: bytes) -> str:
    nonce = secrets.token_bytes(12)
    return base64.urlsafe_b64encode(nonce + AESGCM(key).encrypt(nonce, value.encode("utf-8"), purpose)).decode("ascii")


def _open(value: str, keys: list[bytes], purpose: bytes) -> str:
    raw = base64.urlsafe_b64decode(value.encode("ascii"))
    if len(raw) < 29:
        raise ValueError("Invalid envelope")
    for key in keys:
        try:
            return AESGCM(key).decrypt(raw[:12], raw[12:], purpose).decode("utf-8")
        except Exception:
            continue
    raise ValueError("Invalid envelope")


def encrypt_secret(value: str) -> str:
    _refresh_keys()
    return _seal(value, _room_keys[0], b"arena-room-v1")


def decrypt_secret(value: str) -> str:
    _refresh_keys()
    return _open(value, _room_keys, b"arena-room-v1")


def resolve_control_path() -> str:
    _refresh_keys()
    configured = str(get_site().get("control_path") or settings.control_path or "").strip()
    if not configured:
        return "/" + hmac.new(_bytes(settings.session_secret), b"control-route", hashlib.sha256).hexdigest()[:32]
    if not configured.startswith("/") or configured.endswith("/") or "//" in configured or any(part in {".", ".."} for part in configured.split("/")):
        raise RuntimeError("Invalid private control path")
    if not re.fullmatch(r"/[A-Za-z0-9_/-]{24,200}", configured) or configured.startswith(("/api/", "/static/")):
        raise RuntimeError("Private control path must be high entropy and isolated")
    return configured


def _canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _audit_payload(created_at: float, actor: str, action: str, object_id: str, before: Any, after: Any, previous: str) -> bytes:
    return _canonical([created_at, actor, action, object_id, before, after, previous]).encode("utf-8")


def _audit_key() -> bytes:
    return _audit_keys[0]


def audit_append(actor: str, action: str, object_id: str = "", before: Any = None, after: Any = None) -> None:
    """Serialize a chain append using a lock row; database triggers forbid rewriting entries."""
    with _lock, db.auth_session() as session:
        if session.bind.dialect.name == "postgresql":
            session.execute(select(db.SecurityState).where(db.SecurityState.key == "audit_lock").with_for_update()).scalar_one()
        tail = session.execute(select(db.Audit).order_by(db.Audit.id.desc()).limit(1)).scalar_one_or_none()
        previous = tail.entry_hmac if tail else ""
        created_at = time.time()
        digest = hmac.new(_audit_key(), _audit_payload(created_at, actor, action, object_id, before, after, previous), hashlib.sha256).hexdigest()
        session.add(db.Audit(created_at=created_at, actor=actor, action=action, object_id=object_id, before=before, after=after, previous_hmac=previous, entry_hmac=digest))
        session.flush()
        # Detect deletion/truncation even if an attacker has disabled the table trigger.
        _set_security_value(session, "audit_tail", {"hmac": digest, "id": session.execute(select(db.Audit.id).order_by(db.Audit.id.desc()).limit(1)).scalar_one()})


def audit_verify() -> dict:
    keys = list(_audit_keys)
    previous = ""
    count = 0
    last_id = 0
    with db.auth_session() as session:
        if session.bind.dialect.name == "postgresql":
            session.execute(select(db.SecurityState).where(db.SecurityState.key == "audit_lock").with_for_update()).scalar_one()
        rows = session.execute(select(db.Audit).order_by(db.Audit.id)).scalars().yield_per(200)
        for entry in rows:
            payload = _audit_payload(entry.created_at, entry.actor, entry.action, entry.object_id, entry.before, entry.after, previous)
            if entry.previous_hmac != previous or not any(hmac.compare_digest(hmac.new(key, payload, hashlib.sha256).hexdigest(), entry.entry_hmac) for key in keys):
                return {"valid": False, "entries": count, "failed_id": entry.id}
            previous = entry.entry_hmac
            count += 1
            last_id = entry.id
        tail = _security_value(session, "audit_tail")
        valid = not tail or (tail.get("hmac") == previous and tail.get("id") == last_id)
    return {"valid": valid, "entries": count, "last_id": last_id}


def _install_audit_guards() -> None:
    table = db.Audit.__table__.name
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", table):
        raise RuntimeError("Invalid audit table identifier")
    with db.auth_engine.begin() as connection:
        if connection.dialect.name == "sqlite":
            for operation in ("UPDATE", "DELETE"):
                connection.execute(text(f'CREATE TRIGGER IF NOT EXISTS "{table}_deny_{operation.lower()}" BEFORE {operation} ON "{table}" BEGIN SELECT RAISE(ABORT, \'append-only audit\'); END'))
        elif connection.dialect.name == "postgresql":
            connection.execute(text("CREATE OR REPLACE FUNCTION arena_audit_append_only() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'append-only audit'; END; $$"))
            connection.execute(text(f'DROP TRIGGER IF EXISTS arena_audit_immutable ON "{table}"'))
            connection.execute(text(f'CREATE TRIGGER arena_audit_immutable BEFORE UPDATE OR DELETE OR TRUNCATE ON "{table}" FOR EACH STATEMENT EXECUTE FUNCTION arena_audit_append_only()'))
        else:
            raise RuntimeError("Unsupported authentication database")


class _RedactSecrets(logging.Filter):
    _fields = re.compile(r"(?i)(authorization[\s\"':=]+(?:bearer\s+)?|(?:password|admin_token|session_secret|totp_secret|recovery_code|confirmation|csrf|token|cookie)[\s\"':=]+)([^\s&\"',;}]+)")
    _opaque_paths = re.compile(r"/[A-Za-z0-9_-]{24,128}(?=[/?\s\"']|$)")

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            message = record.getMessage()
            message = self._fields.sub(lambda match: match.group(1) + "[redacted]", message)
            record.msg = self._opaque_paths.sub("/[redacted]", message)
            record.args = ()
        except Exception:
            record.msg, record.args = "[redacted log entry]", ()
        return True


def initialize_security() -> None:
    _refresh_keys()
    site = get_site()
    if site.get("totp_enabled", True):
        try:
            if len(base64.b32decode(str(settings.totp_secret).upper(), casefold=True)) < 20:
                raise ValueError("weak TOTP key")
        except Exception as exc:
            raise RuntimeError("TOTP secret with at least 160 random bits is required") from exc
    with db.auth_session() as session:
        if session.bind.dialect.name == "postgresql":
            session.execute(text("SELECT pg_advisory_xact_lock(713504925)"))
        for name in ("audit_lock", "rate_lock", "factor_lock"):
            if session.get(db.SecurityState, name) is None:
                _set_security_value(session, name, {"enabled": True})
    _install_audit_guards()
    if not audit_verify()["valid"]:
        with db.auth_session() as session:
            _set_security_value(session, "operations", {"locked": True, "reason": "audit_integrity"})
        raise RuntimeError("Authentication audit integrity check failed")
    redactor = _RedactSecrets()
    loggers = [logging.getLogger()] + [value for value in logging.Logger.manager.loggerDict.values() if isinstance(value, logging.Logger)]
    for logger in loggers:
        logger.addFilter(redactor)
        for handler in logger.handlers:
            handler.addFilter(redactor)
    for logger_name in ("uvicorn.access", "gunicorn.access"):
        logging.getLogger(logger_name).disabled = True


def _network_contains(value: str, networks: list) -> bool:
    try:
        address = ipaddress.ip_address(value)
        return any(address in ipaddress.ip_network(str(network), strict=False) for network in networks)
    except ValueError:
        return False


def _request_origin(scope: dict, site: dict) -> tuple[str, str, str]:
    headers = {key.decode("latin1").lower(): value.decode("latin1") for key, value in scope.get("headers", [])}
    peer = (scope.get("client") or ("", 0))[0]
    client_ip = peer
    scheme = scope.get("scheme", "http")
    host = headers.get("host", "")
    if _network_contains(peer, site.get("trusted_proxy_cidrs", [])):
        forwarded = [part.strip() for part in headers.get("x-forwarded-for", "").split(",") if part.strip()]
        chain = forwarded + [peer]
        for candidate in reversed(chain):
            try:
                ipaddress.ip_address(candidate)
            except ValueError:
                raise HTTPException(403)
            client_ip = candidate
            if not _network_contains(candidate, site.get("trusted_proxy_cidrs", [])):
                break
        forwarded_scheme = headers.get("x-forwarded-proto", "").split(",")[-1].strip().lower()
        if forwarded_scheme:
            if forwarded_scheme not in {"http", "https"}:
                raise HTTPException(403)
            scheme = forwarded_scheme
        forwarded_host = headers.get("x-forwarded-host", "").split(",")[-1].strip()
        if forwarded_host:
            host = forwarded_host
    if not host or len(host) > 253 or not re.fullmatch(r"(?:[A-Za-z0-9.-]+|\[[0-9A-Fa-f:]+\])(?::[0-9]{1,5})?", host):
        raise HTTPException(403)
    if not _network_contains(peer, site.get("trusted_proxy_cidrs", [])):
        # Direct callers cannot steer generated links by forging Host; the listening transport is authoritative.
        server_host, server_port = scope.get("server") or ("localhost", 443 if scheme == "https" else 80)
        host = f"[{server_host}]" if ":" in str(server_host) else str(server_host)
        if server_port and server_port != (443 if scheme == "https" else 80):
            host += ":" + str(server_port)
    return client_ip, scheme, host


async def uniform_denial(request: Request, status_code: int = 403) -> JSONResponse:
    site = get_site()
    start = getattr(request.state, "security_started", time.monotonic())
    jitter = max(0, float(site.get("login_jitter_seconds", .05)))
    delay = max(.35, float(site.get("login_min_delay_seconds", .35))) + secrets.randbelow(10001) / 10000 * jitter
    await asyncio.sleep(max(0, delay - (time.monotonic() - start)))
    response = JSONResponse(_DENIAL, status_code=status_code)
    if status_code == 429:
        response.headers["Retry-After"] = "60"
    return response


def _rate_key(bucket: str, identity: str) -> str:
    _refresh_keys()
    return bucket + ":" + hmac.new(_key, _bytes(identity), hashlib.sha256).hexdigest()


def _rate_rows(session: Any, keys: list[str], now: float) -> list[Any]:
    # SQLite uses a database write lock; Postgres uses one stable lock row for creation and updates.
    if session.bind.dialect.name == "postgresql":
        session.execute(select(db.SecurityState).where(db.SecurityState.key == "rate_lock").with_for_update()).scalar_one()
    cleanup = _security_value(session, "rate_cleanup")
    if now - float(cleanup.get("at", 0)) >= 30:
        site = get_site()
        retention = max(float(site.get("rate_retention_seconds", 86400)), float(site.get("login_rate_window", 60)), float(site.get("public_rate_window", 60)))
        session.execute(delete(db.RateLimit).where(db.RateLimit.updated_at < now - retention, db.RateLimit.locked_until <= now))
        _set_security_value(session, "rate_cleanup", {"at": now})
    result = []
    for key in keys:
        row = session.get(db.RateLimit, key)
        if row is None:
            row = db.RateLimit(key=key, count=0, window_start=now, failures=0, locked_until=0, updated_at=now)
            session.add(row)
        result.append(row)
    return result


def enforce_rate(request: Request, bucket: str = "public", limit_key: str | None = None) -> None:
    site = get_site()
    now = time.time()
    ip = getattr(request.state, "client_ip", "")
    setting_name = limit_key if limit_key and limit_key.endswith("_rate_limit") and limit_key in site else f"{bucket}_rate_limit"
    limit = max(1, int(site.get(setting_name, site.get("public_rate_limit", 120))))
    window = max(1, float(site.get(f"{bucket}_rate_window", site.get("public_rate_window", 60))))
    keys = [_rate_key("public:" + bucket, ip)]
    if limit_key and setting_name != limit_key:
        keys.append(_rate_key("identity:" + bucket, str(limit_key)))
    blocked = False
    with db.auth_session() as session:
        for row in _rate_rows(session, keys, now):
            if now - row.window_start >= window:
                row.count, row.window_start = 0, now
            row.count += 1
            row.updated_at = now
            blocked |= row.count > limit
    if blocked:
        raise HTTPException(429, "请求过于频繁")


def _login_buckets(request: Request, identifier: str) -> list[str]:
    ip = getattr(request.state, "client_ip", "")
    return [_rate_key("login:ip", ip), _rate_key("login:global", "all"), _rate_key("login:identifier", identifier.strip().casefold()[:256] if identifier else "administrator")]


def _login_attempt(request: Request, identifier: str) -> tuple[list[str], float, bool]:
    site = get_site()
    keys = _login_buckets(request, identifier)
    now = time.time()
    wait = 0.0
    hard = False
    window = max(1, float(site.get("login_rate_window", 60)))
    limit = max(1, int(site.get("login_rate_limit", 10)))
    with db.auth_session() as session:
        for index, row in enumerate(_rate_rows(session, keys, now)):
            if now - row.window_start >= window:
                row.count, row.window_start = 0, now
            row.count += 1
            row.updated_at = now
            hard |= row.count > limit * (10 if index == 1 else 1)
            wait = max(wait, row.locked_until - now)
    return keys, wait, hard


def _login_failure(keys: list[str]) -> None:
    site = get_site()
    now = time.time()
    threshold = max(1, int(site.get("login_fail_threshold", 5)))
    with db.auth_session() as session:
        for row in _rate_rows(session, keys, now):
            row.failures += 1
            backoff = min(float(site.get("login_max_backoff", 60)), max(1, float(site.get("login_backoff_base", 2))) ** min(row.failures, 30))
            if row.failures >= threshold:
                backoff = max(backoff, float(site.get("login_lock_seconds", 900)))
            row.locked_until = max(row.locked_until, now + backoff)
            row.updated_at = now


def _login_success(keys: list[str]) -> None:
    # Global and IP failures persist, so rotating identities or a lucky valid attempt cannot erase pressure.
    with db.auth_session() as session:
        row = session.get(db.RateLimit, keys[-1])
        if row is not None:
            row.failures = 0
            row.locked_until = 0


def verify_credentials(password: str, otp: str = "", recovery_code: str = "", *, consume_recovery: bool = True) -> bool:
    global _verifier
    _refresh_keys()
    try:
        with _hash_slots:
            password_valid = _hasher.verify(_verifier, str(password)[:4096])
    except (VerificationError, ValueError):
        password_valid = False
    # Always execute the memory-hard password operation, even when second-factor input is absent.
    factor_valid = not get_site().get("totp_enabled", True)
    if not password_valid:
        return False
    current_hasher = _configured_hasher()
    if current_hasher.check_needs_rehash(_verifier):
        with _hash_slots:
            _verifier = current_hasher.hash(str(password)[:4096])
    if not factor_valid and recovery_code:
        key = token_hash(str(recovery_code).strip().replace("-", ""))
        with _lock, db.auth_session() as session:
            if session.bind.dialect.name == "postgresql":
                session.execute(select(db.SecurityState).where(db.SecurityState.key == "factor_lock").with_for_update()).scalar_one()
            row = session.get(db.RecoveryCode, key)
            if row and not row.used:
                factor_valid = True
                if consume_recovery:
                    row.used = True
    if not factor_valid and re.fullmatch(r"[0-9]{6}", str(otp)):
        try:
            totp = pyotp.TOTP(str(settings.totp_secret))
            current = int(time.time() // totp.interval)
            window = min(10, max(0, int(get_site().get("totp_valid_window", 1))))
            matched = next((step for step in range(current - window, current + window + 1) if hmac.compare_digest(totp.at(step * totp.interval), str(otp))), None)
            if matched is not None:
                with _lock, db.auth_session() as session:
                    if session.bind.dialect.name == "postgresql":
                        session.execute(select(db.SecurityState).where(db.SecurityState.key == "factor_lock").with_for_update()).scalar_one()
                    replay = _security_value(session, "totp_replay")
                    if matched > int(replay.get("step", -1)):
                        _set_security_value(session, "totp_replay", {"step": matched})
                        factor_valid = True
        except Exception:
            factor_valid = False
    return bool(password_valid and factor_valid)


def _sid_parts(cookie: str) -> tuple[str, str] | None:
    if len(cookie) > 256 or cookie.count(".") != 1:
        return None
    opaque, signature = cookie.split(".", 1)
    if not re.fullmatch(r"[A-Za-z0-9_-]{64}", opaque):
        return None
    expected = hmac.new(_key, _bytes(opaque), hashlib.sha256).hexdigest()
    return (opaque, signature) if hmac.compare_digest(expected, signature) else None


def _csrf_value(session_row: Any, *, refresh: bool = False) -> tuple[str, bool]:
    now = time.time()
    try:
        value = json.loads(_open(session_row.csrf_cipher, [_key], b"arena-csrf-v1"))
        expired = now - float(value["issued"]) >= float(get_site().get("csrf_ttl_seconds", 1800))
    except Exception:
        value, expired = {}, True
    if expired and refresh:
        value = {"token": secrets.token_urlsafe(32), "issued": now}
        session_row.csrf_hash = token_hash(value["token"])
        session_row.csrf_cipher = _seal(_canonical(value), _key, b"arena-csrf-v1")
        expired = False
    return str(value.get("token", "")), expired


def get_admin_session(request: Request, *, require_csrf: bool = False, refresh_csrf: bool = False) -> dict:
    _refresh_keys()
    site = get_site()
    client_ip = getattr(request.state, "client_ip", "")
    allowlist = site.get("admin_ip_allowlist", [])
    if allowlist and not _network_contains(client_ip, allowlist):
        raise HTTPException(403)
    parts = _sid_parts(request.cookies.get(_COOKIE, ""))
    if parts is None:
        raise HTTPException(403)
    key = token_hash(parts[0])
    now = time.time()
    with db.auth_session() as session:
        row = session.get(db.AdminSession, key)
        if row is None:
            raise HTTPException(403)
        active = session.execute(select(db.AdminSession.id_hash).order_by(db.AdminSession.created_at.desc(), db.AdminSession.id_hash).limit(max(1, int(site.get("max_admin_sessions", 3))))).scalars().all()
        valid = row.epoch == _epoch and key in active and now < min(row.absolute_until, row.created_at + float(site.get("session_absolute_seconds", 28800))) and now - row.last_seen < float(site.get("session_idle_seconds", 1800))
        if not valid:
            session.delete(row)
            # The context manager rolls back raised exceptions: commit invalidation before leaving it.
            session.flush()
        else:
            csrf, expired = _csrf_value(row, refresh=refresh_csrf)
            if require_csrf:
                supplied = request.headers.get("x-csrf-token", "")
                if expired or not supplied or not hmac.compare_digest(row.csrf_hash, token_hash(supplied)):
                    raise HTTPException(403)
                origin = request.headers.get("origin", "")
                public_scheme = getattr(request.state, "public_scheme", "")
                expected_origins = {f"{public_scheme}://{getattr(request.state, 'verified_host', '')}", f"{public_scheme}://{request.headers.get('host', '')}"}
                if origin and origin.rstrip("/") not in expected_origins:
                    raise HTTPException(403)
                if request.headers.get("sec-fetch-site") in {"cross-site", "none"}:
                    raise HTTPException(403)
            row.last_seen = now
            result = {"id_hash": key, "created_at": row.created_at, "last_seen": now, "absolute_until": row.absolute_until, "ip": row.ip, "epoch": row.epoch, "csrf": csrf}
    if not valid:
        raise HTTPException(403)
    request.state.admin_session = result
    return result


def create_admin_session(request: Request) -> tuple[str, str]:
    _refresh_keys()
    now = time.time()
    site = get_site()
    opaque = secrets.token_urlsafe(48)
    csrf = secrets.token_urlsafe(32)
    with _lock, db.auth_session() as session:
        if session.bind.dialect.name == "postgresql":
            session.execute(select(db.SecurityState).where(db.SecurityState.key == "factor_lock").with_for_update()).scalar_one()
        session.add(db.AdminSession(id_hash=token_hash(opaque), csrf_hash=token_hash(csrf), csrf_cipher=_seal(_canonical({"token": csrf, "issued": now}), _key, b"arena-csrf-v1"), created_at=now, last_seen=now, absolute_until=now + float(site.get("session_absolute_seconds", 28800)), epoch=_epoch, ip=request.state.client_ip))
        session.flush()
        rows = session.execute(select(db.AdminSession).order_by(db.AdminSession.created_at.desc(), db.AdminSession.id_hash)).scalars().all()
        for row in rows[max(1, int(site.get("max_admin_sessions", 3))):]:
            session.delete(row)
        session.execute(delete(db.Confirmation).where(db.Confirmation.expires_at < now))
    signature = hmac.new(_key, _bytes(opaque), hashlib.sha256).hexdigest()
    return opaque + "." + signature, csrf


def set_admin_cookie(response: Any, value: str, request: Request) -> None:
    response.set_cookie(_COOKIE, value, max_age=int(get_site().get("session_absolute_seconds", 28800)), path="/", secure=True, httponly=True, samesite="strict")


def clear_admin_cookie(response: Any) -> None:
    response.delete_cookie(_COOKIE, path="/", secure=True, httponly=True, samesite="strict")


async def login(request: Request, data: dict) -> JSONResponse:
    _refresh_keys()
    identifier = str(data.get("identifier", ""))[:256]
    keys, wait, hard = _login_attempt(request, identifier)
    site = get_site()
    ip_allowed = not site.get("admin_ip_allowlist") or _network_contains(request.state.client_ip, site["admin_ip_allowlist"])
    password = data.get("password", "")
    # Hard limits precede memory-hard work; uniform denial supplies the same minimum response delay.
    valid = await asyncio.to_thread(verify_credentials, str(password), str(data.get("otp", "")), str(data.get("recovery_code", ""))) if not (hard or wait > 0) else False
    identifier_ok = not site.get("login_identifier_enabled", False) or bool(identifier.strip())
    if hard or wait > 0 or not valid or not ip_allowed or not identifier_ok:
        _login_failure(keys)
        if site.get("login_alerts", True):
            audit_append("anonymous", "login_denied", "", None, {"ip_hash": token_hash(request.state.client_ip), "hard_rate_limit": hard})
        return await uniform_denial(request, 429 if hard else 403)
    _login_success(keys)
    sid, csrf = create_admin_session(request)
    audit_append(token_hash(sid.split(".", 1)[0]), "login_success", "", None, {"ip_hash": token_hash(request.state.client_ip)})
    response = JSONResponse({"csrf": csrf})
    set_admin_cookie(response, sid, request)
    return response


def issue_confirmation(admin: dict, action: str) -> str:
    value = secrets.token_urlsafe(48)
    issued = time.time()
    lifetime = float(get_site().get("confirmation_ttl_seconds", 120))
    with db.auth_session() as session:
        key = token_hash(value)
        session.add(db.Confirmation(id_hash=key, session_hash=admin["id_hash"], action=action, expires_at=issued + lifetime, used=False))
        _set_security_value(session, "confirmation:" + key, {"issued_at": issued})
    return value


def consume_confirmation(admin: dict, action: str, value: str) -> None:
    valid = False
    lifetime = float(get_site().get("confirmation_ttl_seconds", 120))
    with _lock, db.auth_session() as session:
        if session.bind.dialect.name == "postgresql":
            session.execute(select(db.SecurityState).where(db.SecurityState.key == "factor_lock").with_for_update()).scalar_one()
        key = token_hash(value)
        row = session.get(db.Confirmation, key)
        issued = _security_value(session, "confirmation:" + key).get("issued_at", 0)
        if row and not row.used and row.session_hash == admin["id_hash"] and hmac.compare_digest(row.action, action) and min(row.expires_at, float(issued) + lifetime) > time.time():
            row.used = True
            state = session.get(db.SecurityState, "confirmation:" + key)
            if state:
                session.delete(state)
            valid = True
    if not valid:
        raise HTTPException(403)


def generate_recovery_codes() -> list[str]:
    codes = [secrets.token_hex(16) for _ in range(min(100, max(1, int(get_site().get("recovery_code_count", 10)))))]
    with _lock, db.auth_session() as session:
        session.execute(delete(db.RecoveryCode))
        for code in codes:
            session.add(db.RecoveryCode(id_hash=token_hash(code), used=False))
    return codes


def require_room(request: Request, room_id: str, role: str) -> Any:
    with db.session() as session:
        room = session.get(db.Room, room_id)
        if room is None:
            raise HTTPException(403)
        auth = request.headers.get("authorization", "")
        ai = auth[7:] if auth.startswith("Bearer ") else ""
        host = request.headers.get("x-host-token", "")
        watch = request.headers.get("x-watch-token", "") or _read_watch_cookie(request, room_id)
        check = lambda value, expected: bool(value and expected and len(value) <= 256 and hmac.compare_digest(token_hash(value), expected))
        valid = {"ai": check(ai, room.ai_hash), "host": check(host, room.host_hash), "watch": check(watch, room.watch_hash) or check(host, room.host_hash), "either": check(ai, room.ai_hash) or check(host, room.host_hash)}.get(role, False)
        if not valid:
            raise HTTPException(403)
        session.expunge(room)
        return room


def _watch_cookie_name(room_id: str) -> str:
    return "__Host-aw_" + token_hash(room_id)[:16]


def _read_watch_cookie(request: Request, room_id: str) -> str:
    value = request.cookies.get(_watch_cookie_name(room_id), "")
    if not value or len(value) > 2048:
        return ""
    try:
        _refresh_keys()
        payload = json.loads(_open(value, _room_keys, b"arena-watch-v1:" + _bytes(room_id)))
        age = time.time() - float(payload["issued_at"])
        if not 0 <= age < max(1, int(get_site().get("watch_cookie_seconds", 86400))):
            return ""
        return str(payload["token"])
    except (ValueError, TypeError, KeyError):
        return ""


def set_watch_cookie(response: Any, room_id: str, watch_token: str, request: Request) -> None:
    _refresh_keys()
    payload = json.dumps({"token": watch_token, "issued_at": time.time()}, separators=(",", ":"))
    value = _seal(payload, _room_keys[0], b"arena-watch-v1:" + _bytes(room_id))
    response.set_cookie(_watch_cookie_name(room_id), value, path="/", secure=True, httponly=True, samesite="strict", max_age=max(1, int(get_site().get("watch_cookie_seconds", 86400))))


class SecurityMiddleware:
    def __init__(self, app: Any):
        self.app = app

    async def __call__(self, scope: dict, receive: Any, send: Any) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        state = scope.setdefault("state", {})
        state["security_started"] = time.monotonic()
        site = get_site()
        state["csp_nonce"] = secrets.token_urlsafe(24)
        request = Request(scope, receive=receive)

        async def secure_send(message: dict) -> None:
            if message["type"] == "http.response.start":
                headers = list(message.get("headers", []))
                headers.extend([(b"x-content-type-options", b"nosniff"), (b"referrer-policy", b"no-referrer"), (b"x-frame-options", b"DENY"), (b"permissions-policy", b"camera=(), microphone=(), geolocation=()"), (b"cache-control", b"no-store")])
                if state.get("public_scheme") == "https":
                    headers.append((b"strict-transport-security", f"max-age={max(0, int(site.get('hsts_seconds', 31536000)))}; includeSubDomains".encode("ascii")))
                if site.get("csp_enabled", True):
                    nonce = state["csp_nonce"]
                    policy = f"default-src 'none'; script-src 'self' 'nonce-{nonce}' 'wasm-unsafe-eval'; style-src 'self'; img-src 'self' data:; font-src 'self'; connect-src 'self'; worker-src 'self' blob:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'; object-src 'none'"
                    headers.append((b"content-security-policy", policy.encode("ascii")))
                if site.get("coop_coep", False):
                    headers.extend([(b"cross-origin-opener-policy", b"same-origin"), (b"cross-origin-embedder-policy", b"require-corp")])
                message["headers"] = headers
            await send(message)
        try:
            ip, scheme, host = _request_origin(scope, site)
            state.update(client_ip=ip, public_scheme=scheme, verified_host=host)
            if site.get("https_required", True) and scheme != "https":
                await (await uniform_denial(request))(scope, receive, secure_send)
                return
            root_path = scope.get("root_path", "")
            path = scope.get("path", "")
            if root_path and path.startswith(root_path + "/"):
                path = path[len(root_path):]
            with db.auth_session() as session:
                operations = _security_value(session, "operations")
            if operations.get("locked") and path.startswith("/api/"):
                await JSONResponse({"detail": "系统维护中"}, status_code=503)(scope, receive, secure_send)
                return
            if scope.get("method") in {"POST", "PUT", "PATCH", "DELETE"}:
                maximum = max(1, int(site.get("body_max_bytes", 65536)))
                chunks, size = [], 0
                while True:
                    message = await receive()
                    if message["type"] == "http.disconnect":
                        return
                    chunk = message.get("body", b"")
                    size += len(chunk)
                    if size > maximum:
                        await JSONResponse({"detail": "请求过大"}, status_code=413)(scope, receive, secure_send)
                        return
                    chunks.append(chunk)
                    if not message.get("more_body", False):
                        break
                body = b"".join(chunks)
                delivered = False
                async def buffered_receive() -> dict:
                    nonlocal delivered
                    if not delivered:
                        delivered = True
                        return {"type": "http.request", "body": body, "more_body": False}
                    return await receive()
                await self.app(scope, buffered_receive, secure_send)
            else:
                await self.app(scope, receive, secure_send)
        except HTTPException as exc:
            response = await uniform_denial(request, 429 if exc.status_code == 429 else 403)
            await response(scope, receive, secure_send)


def install_security(app: Any) -> None:
    app.add_middleware(SecurityMiddleware)

    @app.exception_handler(StarletteHTTPException)
    async def handle_http(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        if exc.status_code in {401, 403, 404, 405, 429}:
            return await uniform_denial(request, 429 if exc.status_code == 429 else 403)
        return JSONResponse({"detail": "请求处理失败"}, status_code=exc.status_code)

    @app.exception_handler(RequestValidationError)
    async def handle_validation(request: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse({"detail": "请求参数无效"}, status_code=422)

    @app.exception_handler(Exception)
    async def handle_unexpected(request: Request, exc: Exception) -> JSONResponse:
        return JSONResponse({"detail": "请求处理失败"}, status_code=500)
