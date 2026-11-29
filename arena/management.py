"""Runtime-private administration routes. No private location is embedded in assets."""
from __future__ import annotations

import asyncio
import json
import math
import time
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import Boolean, JSON, String, case, cast, func, or_, select

from . import db, links, security
from .config import create_parameter_version, get_parameters, get_site, save_site, settings, validate_parameters, validate_site

_ACTIONS = frozenset({"record_edit", "record_delete", "parameters_save", "parameters_rollback", "site_save", "room_terminate", "record_recompute", "session_revoke", "logout", "recovery_generate", "operations_lock", "operations_unlock", "maintenance_set"})
_TEMPLATES = Jinja2Templates(directory=str(Path(__file__).with_name("templates")))


def _serialize(row: Any) -> dict:
    result = {}
    for column in row.__table__.columns:
        value = getattr(row, column.key)
        if isinstance(value, float) and not math.isfinite(value):
            value = None
        result[column.key] = value
    return result


def _page(request: Request) -> int:
    try:
        page = int(request.query_params.get("page", "1"))
    except ValueError:
        raise HTTPException(422)
    if not 1 <= page <= 1_000_000:
        raise HTTPException(422)
    return page


def _data(request: Request, admin: dict) -> dict:
    section = request.query_params.get("section", "records")
    page = _page(request)
    page_size = 10
    offset = (page - 1) * page_size
    common = {"csrf": admin["csrf"], "page": page, "page_size": page_size, "section": section}
    if section == "records":
        query = select(db.Record)
        q = request.query_params.get("q", "").strip()[:200]
        if q:
            escaped_json = json.dumps(q, ensure_ascii=True)[1:-1]
            patterns = ["%" + value.replace("!", "!!").replace("%", "!%").replace("_", "!_") + "%" for value in dict.fromkeys([q, escaped_json])]
            conditions = []
            for column in db.Record.__table__.columns:
                field = getattr(db.Record, column.key)
                expression = case((field.is_(True), "true"), else_="false") if isinstance(column.type, Boolean) else cast(field, String)
                for pattern in patterns if isinstance(column.type, JSON) else patterns[:1]:
                    conditions.append(expression.ilike(pattern, escape="!"))
            query = query.where(or_(*conditions))
        with db.session() as session:
            total = session.execute(select(func.count()).select_from(query.subquery())).scalar_one()
            rows = session.execute(query.order_by(db.Record.latest_at.desc(), db.Record.id).offset(offset).limit(page_size)).scalars().all()
            return {**common, "items": [_serialize(row) for row in rows], "total": total, "editable_fields": [column.key for column in db.Record.__table__.columns if column.key != "id"], "searchable_fields": [column.key for column in db.Record.__table__.columns]}
    if section == "parameters":
        current = get_parameters()
        with db.session() as session:
            total = session.execute(select(func.count()).select_from(db.ParameterVersion)).scalar_one()
            rows = session.execute(select(db.ParameterVersion).order_by(db.ParameterVersion.id.desc()).offset(offset).limit(page_size)).scalars().all()
            versions = [_serialize(row) for row in rows]
        return {**common, "parameters": current.snapshot, "current": _serialize(current), "versions": versions, "items": versions, "total": total}
    if section == "site":
        site = get_site()
        base, source = links.effective_base(request)
        return {**common, "site": site, "effective_base": base, "base_source": source, "invite_preview": links.room_urls("ROOM", "AI_TOKEN", base), "items": [], "total": 0}
    if section == "audit":
        with db.auth_session() as session:
            total = session.execute(select(func.count()).select_from(db.Audit)).scalar_one()
            rows = session.execute(select(db.Audit).order_by(db.Audit.id.desc()).offset(offset).limit(page_size)).scalars().all()
            items = [_serialize(row) for row in rows]
        return {**common, "items": items, "total": total, "integrity": security.audit_verify()}
    if section == "operations":
        now = time.time()
        with db.auth_session() as session:
            rows = session.execute(select(db.AdminSession).order_by(db.AdminSession.created_at.desc())).scalars().all()
            sessions = [{"session_id": row.id_hash, "id_hash": row.id_hash, "created_at": row.created_at, "last_seen": row.last_seen, "absolute_until": row.absolute_until, "ip": row.ip, "current": row.id_hash == admin["id_hash"]} for row in rows]
            lock_rows = session.execute(select(db.RateLimit).where(db.RateLimit.locked_until > now).order_by(db.RateLimit.updated_at.desc()).limit(100)).scalars().all()
            locks = [{"key": row.key, "count": row.count, "failures": row.failures, "locked_until": row.locked_until} for row in lock_rows]
            operations = security._security_value(session, "operations", {"locked": False})
        with db.session() as session:
            query = select(db.Room).where(db.Room.terminated.is_(False)).order_by(db.Room.updated_at.desc())
            total = session.execute(select(func.count()).select_from(query.subquery())).scalar_one()
            rows = session.execute(query.offset(offset).limit(page_size)).scalars().all()
            rooms = [{key: getattr(row, key) for key in ("id", "nickname", "model_name", "mode", "round_no", "status", "updated_at", "terminated")} for row in rows]
        return {**common, "items": rooms, "rooms": rooms, "total": total, "sessions": sessions, "security": {"epoch": security._epoch, "login_locks": locks, "operations": operations, "audit": security.audit_verify()}, "operations": operations}
    raise HTTPException(422)


def _string(value: Any, maximum: int = 200, *, required: bool = True) -> str:
    if not isinstance(value, str) or len(value) > maximum or (required and not value.strip()) or any(ord(character) < 32 for character in value):
        raise ValueError("文本参数无效")
    return value.strip()


def _number(value: Any, minimum: float, maximum: float, *, integer: bool = False, nullable: bool = False) -> int | float | None:
    if value is None and nullable:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not minimum <= value <= maximum or (integer and int(value) != value):
        raise ValueError("数值参数无效")
    return int(value) if integer else float(value)


def _record_changes(data: Any) -> dict:
    if not isinstance(data, dict) or not data:
        raise ValueError("修改字段为空")
    result = {}
    text_fields = {"nickname": 120, "model_name": 160, "room_id": 64, "round_id": 64}
    numeric_fields = {"challenge_no": (1, 1_000_000, True, False), "reached_level": (1, 5, True, False), "highest_clear_at": (1, 1_000_000, True, True), "first_clear_at": (1, 1_000_000, True, True), "average_score": (0, 100, False, False), "games_count": (0, 1_000_000, True, False), "latest_at": (0, 32_503_680_000, False, False), "performance": (-10000, 10000, False, True), "parameter_id": (1, 2**31 - 1, True, False)}
    for name, value in data.items():
        if name in text_fields:
            result[name] = _string(value, text_fields[name], required=name != "nickname")
        elif name in numeric_fields:
            minimum, maximum, integer, nullable = numeric_fields[name]
            result[name] = _number(value, minimum, maximum, integer=integer, nullable=nullable)
        elif name in {"highlight", "insufficient"}:
            if not isinstance(value, bool):
                raise ValueError("布尔字段无效")
            result[name] = value
        elif name == "recomputed_from":
            result[name] = None if value is None else _string(value, 64)
        elif name in {"snapshot", "details"}:
            if not isinstance(value, dict):
                raise ValueError("记录JSON字段必须为对象")
            try:
                encoded = json.dumps(value, ensure_ascii=False, allow_nan=False)
                if len(encoded.encode("utf-8")) > int(get_site().get("body_max_bytes", 65536)):
                    raise ValueError("记录JSON字段超出请求大小限制")
                _validate_json_keys(value)
            except (OverflowError, RecursionError):
                raise ValueError("记录JSON字段层级或数值无效")
            result[name] = validate_parameters(value) if name == "snapshot" else json.loads(encoded)
        else:
            raise ValueError("记录包含不可编辑字段")
    return result


def _validate_json_keys(value: Any, depth: int = 0) -> None:
    if depth > 32:
        raise ValueError("记录JSON字段层级过深")
    if isinstance(value, dict):
        if any(not isinstance(key, str) for key in value):
            raise ValueError("记录JSON字段键必须为字符串")
        for item in value.values():
            _validate_json_keys(item, depth + 1)
    elif isinstance(value, list):
        for item in value:
            _validate_json_keys(item, depth + 1)


def _validate_record_references(session: Any, row: Any, changes: dict) -> None:
    room_id = changes.get("room_id", row.room_id)
    round_id = changes.get("round_id", row.round_id)
    room = session.get(db.Room, room_id)
    round_row = session.get(db.Round, round_id)
    if room is None or round_row is None or round_row.room_id != room_id:
        raise ValueError("记录房间与挑战引用无效或不匹配")
    if session.get(db.ParameterVersion, changes.get("parameter_id", row.parameter_id)) is None:
        raise ValueError("记录参数版本引用无效")
    previous_id = changes.get("recomputed_from", row.recomputed_from)
    if previous_id is not None and (previous_id == row.id or session.get(db.Record, previous_id) is None):
        raise ValueError("记录重算来源引用无效")


def _object_id(data: dict) -> str:
    return str(data.get("id", data.get("record_id", data.get("room_id", data.get("session_id", data.get("version_id", ""))))))[:200]


def _site_safety(site: dict) -> None:
    """Retain minimum secret acceptance baselines while allowing live operational tuning."""
    if int(site.get("min_secret_length", 43)) < 43 or float(site.get("min_secret_entropy", 180)) < 180:
        raise ValueError("凭据强度下限至少为43字符和180位估计熵")
    for field in ("admin_token", "session_secret", "totp_secret", "room_secret", "previous_session_secrets", "database_url", "auth_database_url"):
        if field in site:
            raise ValueError("启动凭据与数据库连接只能由环境注入")
    if site.get("totp_enabled", True) and not settings.totp_secret:
        raise ValueError("启用TOTP前须注入共享密钥")
    if float(site.get("login_min_delay_seconds", .35)) < .35:
        raise ValueError("登录最小时延至少为0.35秒")
    if security._credential_strength["length"] < int(site.get("min_secret_length", 43)) or security._credential_strength["entropy"] < float(site.get("min_secret_entropy", 180)):
        raise ValueError("当前管理员凭据强度不足新阈值，请先通过环境轮换凭据")
    if int(site.get("argon_memory_cost", 65536)) < 19456 or int(site.get("argon_time_cost", 3)) < 2:
        raise ValueError("Argon2id至少要求19456KiB内存和2轮迭代")
    if int(site.get("argon_memory_cost", 65536)) > 1048576 or int(site.get("argon_time_cost", 3)) > 20 or int(site.get("argon_parallelism", 1)) > 16:
        raise ValueError("Argon2id成本超出服务器保护上限")
    if not 1 <= int(site.get("recovery_code_count", 10)) <= 100 or not 0 <= int(site.get("totp_valid_window", 1)) <= 10:
        raise ValueError("恢复码数量或TOTP容差超出上限")
    # Validate the effective published URL before it can affect any invitation or proxy decision.
    from .links import normalize_base
    if site.get("public_base_url"):
        normalize_base(str(site["public_base_url"]))


def _apply_action(request: Request, admin: dict, data: dict) -> dict:
    action = data["action"]
    actor = admin["id_hash"]
    object_id = _object_id(data)
    # The intent persists before changes in the independent business DB; completion is a second append.
    security.audit_append(actor, action + ":intent", object_id, None, {"requested": True})
    before: Any = None
    after: Any = None
    result: dict = {"ok": True, "action": action}
    if action in {"record_edit", "record_delete"}:
        record_id = _string(data.get("id", data.get("record_id")), 128)
        with db.session() as session:
            row = session.get(db.Record, record_id)
            if row is None:
                raise HTTPException(404)
            before = _serialize(row)
            if action == "record_delete":
                session.delete(row)
                result["deleted"] = record_id
            else:
                changes = _record_changes(data.get("changes", data.get("record")))
                _validate_record_references(session, row, changes)
                for key, value in changes.items():
                    setattr(row, key, value)
                details = dict(row.details or {})
                if row.insufficient:
                    # Keep the explicit ranking mean that excludes ineligible L5 games.
                    _number(details.get("rank_average_score"), 0, 100)
                else:
                    details["rank_average_score"] = row.average_score
                row.details = details
                session.flush()
                after = _serialize(row)
                result["record"] = after
    elif action in {"parameters_save", "parameters_rollback"}:
        before = _serialize(get_parameters())
        if action == "parameters_rollback":
            version_id = _number(data.get("version_id"), 1, 2**63 - 1, integer=True)
            with db.session() as session:
                previous = session.get(db.ParameterVersion, version_id)
                if previous is None:
                    raise HTTPException(404)
                snapshot = json.loads(json.dumps(previous.snapshot))
        else:
            snapshot = data.get("parameters", data.get("snapshot"))
        snapshot = validate_parameters(snapshot)
        version = create_parameter_version(snapshot)
        after = _serialize(version)
        result.update(parameters=version.snapshot, version_id=version.id, current=after)
    elif action == "site_save":
        changes = data.get("site", data.get("settings"))
        if not isinstance(changes, dict):
            raise ValueError("站点参数无效")
        before = get_site()
        previous_base, _ = links.effective_base(request)
        candidate = {**before, **changes}
        _site_safety(candidate)
        validated = validate_site(candidate)
        saved = save_site(validated)
        security._hash_slots.configuration_changed()
        after = get_site()
        # Auth lifetime, allowlists, CSRF and capacity apply at the next request, including this session.
        now = time.time()
        with db.auth_session() as session:
            rows = session.execute(select(db.AdminSession).order_by(db.AdminSession.created_at.desc())).scalars().all()
            maximum = max(1, int(after.get("max_admin_sessions", 3)))
            for index, row in enumerate(rows):
                blocked = bool(after.get("admin_ip_allowlist")) and not security._network_contains(row.ip, after["admin_ip_allowlist"])
                if index >= maximum or row.created_at + float(after.get("session_absolute_seconds", 28800)) <= now or now - row.last_seen >= float(after.get("session_idle_seconds", 1800)) or blocked:
                    session.delete(row)
        base, source = links.effective_base(request)
        notice = "站点设置已即时生效"
        if previous_base != base:
            notice = "新生成的链接将使用新基址；进行中房间不会被重建"
            if urlsplit(previous_base).hostname != urlsplit(base).hostname:
                notice += "；新域名下需重新登录管理端"
        result.update(site=after, notice=notice, epoch=security._epoch, effective_base=base, base_source=source, invite_preview=links.room_urls("ROOM", "AI_TOKEN", base))
        if before.get("control_path") != after.get("control_path"):
            result["control_url"] = request.scope.get("root_path", "").rstrip("/") + security.resolve_control_path()
    elif action == "room_terminate":
        from .competition import terminate_room
        room_id = _string(data.get("room_id"), 128)
        with db.session() as session:
            row = session.get(db.Room, room_id)
            before = {"status": row.status, "terminated": row.terminated} if row else None
        after = terminate_room(room_id)
        result["room"] = after
    elif action == "record_recompute":
        from .competition import recompute_record
        record_id = _string(data.get("id", data.get("record_id")), 128)
        with db.session() as session:
            row = session.get(db.Record, record_id)
            before = _serialize(row) if row else None
        row = recompute_record(record_id)
        after = _serialize(row)
        result["record"] = after
    elif action in {"session_revoke", "logout"}:
        key = admin["id_hash"] if action == "logout" else _string(data.get("session_id", data.get("id_hash", data.get("id"))), 128)
        with db.auth_session() as session:
            row = session.get(db.AdminSession, key)
            if row:
                before = {"session_id": key, "created_at": row.created_at, "ip": row.ip}
                session.delete(row)
            confirmations = session.execute(select(db.Confirmation).where(db.Confirmation.session_hash == key)).scalars().all()
            for confirmation in confirmations:
                session.delete(confirmation)
        result.update(revoked=key, logged_out=key == admin["id_hash"])
    elif action == "recovery_generate":
        codes = security.generate_recovery_codes()
        after = {"generated": len(codes)}
        result["recovery_codes"] = codes
    elif action in {"operations_lock", "operations_unlock", "maintenance_set"}:
        locked = action == "operations_lock" if action != "maintenance_set" else data.get("locked")
        if not isinstance(locked, bool):
            raise ValueError("运维锁定值无效")
        with db.auth_session() as session:
            before = security._security_value(session, "operations", {"locked": False})
            after = {"locked": locked, "updated_at": time.time(), "reason": "administrator"}
            security._set_security_value(session, "operations", after)
        result["operations"] = after
    try:
        security.audit_append(actor, action, object_id, before, after)
    except Exception:
        with db.auth_session() as session:
            security._set_security_value(session, "operations", {"locked": True, "reason": "audit_append_failure"})
        raise
    return result


async def _json(request: Request) -> dict:
    content_type = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
    if content_type != "application/json":
        raise HTTPException(403)
    try:
        value = await request.json()
    except Exception:
        raise HTTPException(403)
    if not isinstance(value, dict):
        raise HTTPException(403)
    return value


def install_management(app: Any) -> None:
    """Register a final catch-all; compare the private location at request time for live B changes."""
    @app.api_route("/{private_path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD"], include_in_schema=False)
    async def private_dispatch(request: Request, private_path: str):
        root = security.resolve_control_path()
        path = "/" + private_path
        if path not in {root, root + "/data", root + "/confirm", root + "/action"}:
            return await security.uniform_denial(request)
        if path == root and request.method == "POST":
            return await security.login(request, await _json(request))
        # Every remaining route authenticates before checking methods or parsing request bodies.
        admin = await asyncio.to_thread(security.get_admin_session, request, require_csrf=request.method != "GET", refresh_csrf=request.method == "GET")
        if path == root and request.method == "GET":
            control_url = request.scope.get("root_path", "").rstrip("/") + root
            return _TEMPLATES.TemplateResponse(request=request, name="control.html", context={"request": request, "control_url": control_url, "base_path": request.scope.get("root_path", ""), "csp_nonce": request.state.csp_nonce})
        if path == root + "/data" and request.method == "GET":
            return JSONResponse(await asyncio.to_thread(_data, request, admin))
        if request.method != "POST":
            return await security.uniform_denial(request)
        data = await _json(request)
        action = data.get("action")
        if not isinstance(action, str) or action not in _ACTIONS:
            return await security.uniform_denial(request)
        if path == root + "/confirm":
            keys, wait, hard = await asyncio.to_thread(security._login_attempt, request, "reauth:" + admin["id_hash"])
            if hard or wait > 0:
                await asyncio.to_thread(security._login_failure, keys)
                return await security.uniform_denial(request, 429 if hard else 403)
            verified = await asyncio.to_thread(security.verify_credentials, str(data.get("password", "")), str(data.get("otp", "")), str(data.get("recovery_code", "")))
            if not verified:
                await asyncio.to_thread(security._login_failure, keys)
                await asyncio.to_thread(security.audit_append, admin["id_hash"], "reauth_denied", "", None, {"action": action})
                return await security.uniform_denial(request)
            confirmation = await asyncio.to_thread(security.issue_confirmation, admin, action)
            return JSONResponse({"confirmation": confirmation})
        if path != root + "/action":
            return await security.uniform_denial(request)
        value = data.get("confirmation")
        if not isinstance(value, str) or len(value) > 256:
            return await security.uniform_denial(request)
        await asyncio.to_thread(security.consume_confirmation, admin, action, value)
        try:
            result = await asyncio.to_thread(_apply_action, request, admin, data)
        except (ValueError, TypeError, KeyError) as exc:
            # Only our bounded validation strings are returned; SQL/engine exception details never leave the server.
            detail = str(exc)
            if len(detail) > 200 or any(character in detail for character in ("\\", "\n", "\r")):
                detail = "参数无效"
            return JSONResponse({"detail": detail or "参数无效"}, status_code=422)
        response = JSONResponse(result)
        if result.get("logged_out"):
            security.clear_admin_cookie(response)
        return response
