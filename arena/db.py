from __future__ import annotations

import json
import threading
import time
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path

from sqlalchemy import Boolean, Float, Index, Integer, JSON, String, Text, create_engine, event, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

from .config import SITE_DEFAULTS, _environment_site, default_parameters, settings, snapshot_digest


class Base(DeclarativeBase):
    pass


class AuthBase(DeclarativeBase):
    pass


class SiteConfig(Base):
    __tablename__ = "site_config"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    data: Mapped[dict] = mapped_column(JSON, default=dict)
    revision: Mapped[int] = mapped_column(Integer, default=1)


class ParameterVersion(Base):
    __tablename__ = "parameter_versions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    snapshot: Mapped[dict] = mapped_column(JSON)
    digest: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[float] = mapped_column(Float, default=time.time)


class Room(Base):
    __tablename__ = "rooms"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    nickname: Mapped[str] = mapped_column(String(120), default="")
    mode: Mapped[str] = mapped_column(String(12), default="manual")
    model_name: Mapped[str] = mapped_column(String(160), default="AI")
    ai_hash: Mapped[str] = mapped_column(String(64))
    host_hash: Mapped[str] = mapped_column(String(64))
    watch_hash: Mapped[str] = mapped_column(String(64))
    ai_cipher: Mapped[str] = mapped_column(Text)
    watch_cipher: Mapped[str | None] = mapped_column(Text, nullable=True)
    round_no: Mapped[int] = mapped_column(Integer, default=1)
    status: Mapped[str] = mapped_column(String(40), default="waiting")
    active_round_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[float] = mapped_column(Float, default=time.time)
    updated_at: Mapped[float] = mapped_column(Float, default=time.time)
    terminated: Mapped[bool] = mapped_column(Boolean, default=False)


class Round(Base):
    __tablename__ = "rounds"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    room_id: Mapped[str] = mapped_column(String(64), index=True)
    number: Mapped[int] = mapped_column(Integer)
    parameter_id: Mapped[int] = mapped_column(Integer)
    snapshot: Mapped[dict] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String(40), default="active")
    level: Mapped[int] = mapped_column(Integer, default=1)
    passed_levels: Mapped[int] = mapped_column(Integer, default=0)
    review: Mapped[str] = mapped_column(Text, default="")
    report: Mapped[str] = mapped_column(Text, default="")
    report_pledge: Mapped[str] = mapped_column(Text, default="")
    host_approved: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[float] = mapped_column(Float, default=time.time)
    completed_at: Mapped[float | None] = mapped_column(Float, nullable=True)
    __table_args__ = (Index("ix_round_room_number", "room_id", "number", unique=True),)


class Game(Base):
    __tablename__ = "games"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    round_id: Mapped[str] = mapped_column(String(64), index=True)
    level: Mapped[int] = mapped_column(Integer)
    number: Mapped[int] = mapped_column(Integer)
    fen: Mapped[str] = mapped_column(Text)
    history: Mapped[list] = mapped_column(JSON, default=list)
    agent_color: Mapped[bool] = mapped_column(Boolean, default=True)
    invalid_attempts: Mapped[int] = mapped_column(Integer, default=0)
    first_legal: Mapped[int] = mapped_column(Integer, default=0)
    move_requests: Mapped[int] = mapped_column(Integer, default=0)
    plies: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(40), default="active")
    winner: Mapped[str | None] = mapped_column(String(24), nullable=True)
    result_points: Mapped[float | None] = mapped_column(Float, nullable=True)
    accuracy: Mapped[float | None] = mapped_column(Float, nullable=True)
    legal_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    score: Mapped[float | None] = mapped_column(Float, nullable=True)
    effective_moves: Mapped[int] = mapped_column(Integer, default=0)
    cp_loss: Mapped[float] = mapped_column(Float, default=0)
    details: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[float] = mapped_column(Float, default=time.time)
    completed_at: Mapped[float | None] = mapped_column(Float, nullable=True)
    __table_args__ = (Index("ix_game_round_level_number", "round_id", "level", "number", unique=True),)


class Move(Base):
    __tablename__ = "moves"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    game_id: Mapped[str] = mapped_column(String(64), index=True)
    ply: Mapped[int] = mapped_column(Integer)
    uci: Mapped[str] = mapped_column(String(8))
    fen_before: Mapped[str] = mapped_column(Text)
    fen_after: Mapped[str] = mapped_column(Text)
    cp_before: Mapped[float] = mapped_column(Float)
    cp_after: Mapped[float] = mapped_column(Float)
    win_before: Mapped[float] = mapped_column(Float)
    win_after: Mapped[float] = mapped_column(Float)
    accuracy: Mapped[float] = mapped_column(Float)
    effective: Mapped[bool] = mapped_column(Boolean)
    first_try: Mapped[bool] = mapped_column(Boolean)
    __table_args__ = (Index("ix_move_game_ply", "game_id", "ply", unique=True),)


class Record(Base):
    __tablename__ = "records"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    room_id: Mapped[str] = mapped_column(String(64), index=True)
    round_id: Mapped[str] = mapped_column(String(64), index=True)
    model_name: Mapped[str] = mapped_column(String(160))
    nickname: Mapped[str] = mapped_column(String(120), default="")
    challenge_no: Mapped[int] = mapped_column(Integer)
    reached_level: Mapped[int] = mapped_column(Integer)
    highest_clear_at: Mapped[int | None] = mapped_column(Integer, nullable=True)
    first_clear_at: Mapped[int | None] = mapped_column(Integer, nullable=True)
    average_score: Mapped[float] = mapped_column(Float)
    games_count: Mapped[int] = mapped_column(Integer)
    latest_at: Mapped[float] = mapped_column(Float, default=time.time, index=True)
    highlight: Mapped[bool] = mapped_column(Boolean, default=False)
    performance: Mapped[float | None] = mapped_column(Float, nullable=True)
    insufficient: Mapped[bool] = mapped_column(Boolean, default=False)
    parameter_id: Mapped[int] = mapped_column(Integer)
    snapshot: Mapped[dict] = mapped_column(JSON)
    details: Mapped[dict] = mapped_column(JSON, default=dict)
    recomputed_from: Mapped[str | None] = mapped_column(String(64), nullable=True)


class Event(Base):
    __tablename__ = "events"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    room_id: Mapped[str] = mapped_column(String(64), index=True)
    type: Mapped[str] = mapped_column(String(64))
    payload: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[float] = mapped_column(Float, default=time.time, index=True)


class Task(Base):
    __tablename__ = "tasks"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    room_id: Mapped[str] = mapped_column(String(64), index=True)
    game_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    kind: Mapped[str] = mapped_column(String(40))
    payload: Mapped[dict] = mapped_column(JSON, default=dict)
    status: Mapped[str] = mapped_column(String(40), default="queued", index=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    available_at: Mapped[float] = mapped_column(Float, default=time.time, index=True)
    lease_until: Mapped[float] = mapped_column(Float, default=0)
    lease_owner: Mapped[str | None] = mapped_column(String(64), nullable=True)
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)


class Watcher(Base):
    __tablename__ = "watchers"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    room_id: Mapped[str] = mapped_column(String(64), index=True)
    expires_at: Mapped[float] = mapped_column(Float, index=True)


class Lease(Base):
    __tablename__ = "leases"
    id: Mapped[str] = mapped_column(String(120), primary_key=True)
    owner: Mapped[str] = mapped_column(String(64))
    expires_at: Mapped[float] = mapped_column(Float)


class AdminSession(AuthBase):
    __tablename__ = "sessions"
    id_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    csrf_hash: Mapped[str] = mapped_column(String(64))
    csrf_cipher: Mapped[str] = mapped_column(Text)
    created_at: Mapped[float] = mapped_column(Float)
    last_seen: Mapped[float] = mapped_column(Float)
    absolute_until: Mapped[float] = mapped_column(Float)
    epoch: Mapped[str] = mapped_column(String(128))
    ip: Mapped[str] = mapped_column(String(128))


class SecurityState(AuthBase):
    __tablename__ = "security_state"
    key: Mapped[str] = mapped_column(String(128), primary_key=True)
    value: Mapped[dict] = mapped_column(JSON, default=dict)


class RateLimit(AuthBase):
    __tablename__ = "rate_limits"
    key: Mapped[str] = mapped_column(String(256), primary_key=True)
    count: Mapped[int] = mapped_column(Integer, default=0)
    window_start: Mapped[float] = mapped_column(Float, default=time.time)
    failures: Mapped[int] = mapped_column(Integer, default=0)
    locked_until: Mapped[float] = mapped_column(Float, default=0)
    updated_at: Mapped[float] = mapped_column(Float, default=time.time)


class Audit(AuthBase):
    __tablename__ = "audit_log"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    created_at: Mapped[float] = mapped_column(Float)
    actor: Mapped[str] = mapped_column(String(128))
    action: Mapped[str] = mapped_column(String(128))
    object_id: Mapped[str] = mapped_column(String(128))
    before: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    after: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    previous_hmac: Mapped[str] = mapped_column(String(64))
    entry_hmac: Mapped[str] = mapped_column(String(64))


class Confirmation(AuthBase):
    __tablename__ = "confirmations"
    id_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    session_hash: Mapped[str] = mapped_column(String(64), index=True)
    action: Mapped[str] = mapped_column(String(128))
    expires_at: Mapped[float] = mapped_column(Float)
    used: Mapped[bool] = mapped_column(Boolean, default=False)


class RecoveryCode(AuthBase):
    __tablename__ = "recovery_codes"
    id_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    used: Mapped[bool] = mapped_column(Boolean, default=False)


_pool_lock = threading.RLock()
_pool_values = _environment_site()


def _url(raw):
    if raw.startswith("postgres://"):
        raw = "postgresql+psycopg://" + raw[len("postgres://"):]
    elif raw.startswith("postgresql://"):
        raw = "postgresql+psycopg://" + raw[len("postgresql://"):]
    url = make_url(raw)
    if url.drivername.startswith("sqlite") and url.database and url.database != ":memory:":
        Path(url.database).parent.mkdir(parents=True, exist_ok=True)
    return url


def _engine(raw, values):
    url = _url(raw)
    kwargs = {"pool_pre_ping": True, "pool_size": int(values["db_pool_size"]), "max_overflow": 0,
              "pool_timeout": float(values["db_pool_timeout"]), "hide_parameters": True}
    if url.drivername.startswith("sqlite"):
        kwargs["connect_args"] = {"check_same_thread": False, "timeout": float(values["db_connect_timeout"])}
    else:
        kwargs["connect_args"] = {"connect_timeout": int(values["db_connect_timeout"])}
    obj = create_engine(url, **kwargs)
    if obj.dialect.name == "sqlite":
        @event.listens_for(obj, "connect")
        def configure(connection, _):
            connection.isolation_level = None
            cursor = connection.cursor()
            cursor.execute("PRAGMA journal_mode=WAL")
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.execute(f"PRAGMA busy_timeout={int(values['sqlite_busy_timeout_ms'])}")
            cursor.close()
        @event.listens_for(obj, "begin")
        def begin(connection):
            connection.exec_driver_sql("BEGIN IMMEDIATE")
    return obj


engine = _engine(settings.database_url, _pool_values)
auth_engine = _engine(settings.auth_database_url, _pool_values)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)
AuthSessionLocal = sessionmaker(bind=auth_engine, expire_on_commit=False)


def refresh_pool_configuration(values=None):
    global engine, auth_engine, _pool_values
    with _pool_lock:
        if values is None:
            try:
                with engine.connect() as connection:
                    row = connection.execute(select(SiteConfig.data).where(SiteConfig.id == 1)).first()
                    values = {**_environment_site(), **(row[0] if row else {})}
            except OperationalError:
                return
        keys = ("db_pool_size", "db_pool_timeout", "db_connect_timeout", "sqlite_busy_timeout_ms")
        if all(values[k] == _pool_values[k] for k in keys):
            return
        old, old_auth = engine, auth_engine
        engine, auth_engine = _engine(settings.database_url, values), _engine(settings.auth_database_url, values)
        SessionLocal.configure(bind=engine)
        AuthSessionLocal.configure(bind=auth_engine)
        _pool_values = dict(values)
        old.dispose()
        old_auth.dispose()


_current_session = ContextVar("arena_database_session", default=None)
_current_auth = ContextVar("arena_auth_session", default=None)


@contextmanager
def session():
    existing = _current_session.get()
    if existing is not None:
        yield existing
        return
    refresh_pool_configuration()
    db = SessionLocal()
    marker = _current_session.set(db)
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        _current_session.reset(marker)
        db.close()


@contextmanager
def auth_session():
    existing = _current_auth.get()
    if existing is not None:
        yield existing
        return
    if _current_session.get() is None:
        refresh_pool_configuration()
    db = AuthSessionLocal()
    marker = _current_auth.set(db)
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        _current_auth.reset(marker)
        db.close()


def init_db():
    Base.metadata.create_all(engine)
    AuthBase.metadata.create_all(auth_engine)
    try:
        with session() as db:
            if not db.get(SiteConfig, 1):
                db.add(SiteConfig(id=1, data={}, revision=1))
            if not db.scalar(select(ParameterVersion.id).limit(1)):
                data = default_parameters()
                db.add(ParameterVersion(snapshot=data, digest=snapshot_digest(data), created_at=time.time()))
    except IntegrityError:
        pass
