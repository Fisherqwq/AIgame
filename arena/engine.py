"""Fresh-process Stockfish operations with native-time or fixed-work budgets."""
from __future__ import annotations

import asyncio
import contextlib
import hashlib
import math
import os
import random
import re
import shutil
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import chess
import chess.engine

from .config import get_site, settings


class InfrastructureError(RuntimeError):
    """A task may be retried, without awarding a win or changing its board."""


class EngineTimeout(InfrastructureError):
    pass


@dataclass(frozen=True)
class Evaluation:
    cp: float
    white_cp: float
    depth: int
    nodes: int
    identity: dict


_identity_cache: dict[tuple, dict] = {}
_identity_lock = threading.Lock()


def search_metadata(snapshot: dict | None = None) -> dict:
    mode = (snapshot or {}).get("search_mode", "fixed_work")
    if mode not in ("native", "fixed_work"):
        raise InfrastructureError("Unknown Stockfish search mode")
    native = mode == "native"
    return {
        "search_mode": mode,
        "scheduling_dependent": native,
        "determinism": "runtime_dependent_native_time_and_threads" if native else "single_thread_fixed_depth_and_nodes_fresh_hash",
        "variability_notice": ("原生时间与多线程搜索：机器性能、负载和线程调度可能影响选招、评估及分数。" if native
                               else "固定工作量搜索：单线程、固定节点和深度；复现还取决于引擎构建、NNUE、CPU架构及选项一致。"),
    }


def _search_identity(identity: dict, parameters: dict, limit: chess.engine.Limit) -> dict:
    return {**identity, "threads": int(parameters.get("threads", 1)),
            "limits": {"time": limit.time, "depth": limit.depth, "nodes": limit.nodes}}


def _wall_timeout() -> float:
    return max(0.1, float(get_site().get("engine_timeout_seconds", 120)))


def _path() -> Path:
    raw = os.path.expanduser(settings.stockfish_path)
    path = Path(shutil.which(raw) or raw).resolve()
    if not path.is_file():
        raise InfrastructureError("Stockfish executable is missing")
    return path


def _binary_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _identify(engine: chess.engine.SimpleEngine, path: Path) -> dict:
    stat = path.stat()
    nnue = {key: str(option.default) for key, option in engine.options.items() if key.startswith("EvalFile")}
    network_files = {}
    for option, filename in nnue.items():
        candidates = [Path.cwd() / filename, path.parent / filename]
        network_files[option] = next((candidate for candidate in candidates if candidate.is_file()), None)
    network_stats = tuple((key, str(value), value.stat().st_mtime_ns, value.stat().st_size)
                          for key, value in sorted(network_files.items()) if value is not None)
    key = (str(path), stat.st_mtime_ns, stat.st_size, network_stats)
    with _identity_lock:
        cached = _identity_cache.get(key)
        if cached is not None:
            return dict(cached)
    name = str(engine.id.get("name", ""))
    match = re.search(r"Stockfish\s+(\d+(?:\.\d+)*)", name.replace("ArenaSeed-1", ""), re.IGNORECASE)
    version = match.group(1) if match else "unknown"
    network_hashes = {}
    for option, filename in nnue.items():
        network = network_files[option]
        if network is None:
            network_hashes[option] = "embedded_in_binary"
            continue
        digest = _binary_hash(network)
        expected = re.fullmatch(r"nn-([a-f0-9]+)\.nnue", Path(filename).name)
        if expected is None or not digest.startswith(expected.group(1)):
            raise InfrastructureError("Stockfish NNUE file fingerprint mismatch")
        network_hashes[option] = digest
    identity = {
        "name": "Stockfish", "uci_name": name, "version": version,
        "source_tag": "sf_" + version, "nnue": nnue, "nnue_sha256": network_hashes,
        "binary_sha256": _binary_hash(path), "seeded_strength": "ArenaSeed-1" in name,
        "portability": "Engine identity alone does not guarantee cross-machine results; search mode and runtime environment also matter.",
    }
    with _identity_lock:
        _identity_cache.clear()
        _identity_cache[key] = identity
    return dict(identity)


def _validate_identity(identity: dict, snapshot: dict | None) -> None:
    expected = (snapshot or {}).get("engine_identity", {})
    name = str(expected.get("name", "Stockfish"))
    version = str(expected.get("version", "17.1"))
    if identity["name"].lower() != name.lower() or identity["version"] != version:
        raise InfrastructureError("Stockfish identity mismatch: expected " + name + " " + version)
    source_tag = expected.get("source_tag")
    if source_tag and identity["source_tag"] != source_tag:
        raise InfrastructureError("Stockfish source tag mismatch")
    digest = expected.get("sha256")
    if digest and str(digest).lower() != identity["binary_sha256"]:
        raise InfrastructureError("Stockfish binary SHA256 mismatch")
    expected_nnue = expected.get("nnue")
    if not expected_nnue and version == "17.1":
        expected_nnue = {"EvalFile": "nn-1c0000000000.nnue", "EvalFileSmall": "nn-37f18f62d772.nnue"}
    if expected_nnue and expected_nnue != identity["nnue"]:
        raise InfrastructureError("Stockfish NNUE option identity mismatch")


def _close(engine: chess.engine.SimpleEngine | None) -> None:
    if engine is None:
        return
    try:
        engine.timeout = 1.0
        engine.quit()
    except Exception:
        engine.close()


def _open(snapshot: dict | None, board: chess.Board | None = None) -> tuple[chess.engine.SimpleEngine, dict, float]:
    started = time.monotonic()
    engine = None
    try:
        metadata = search_metadata(snapshot)
        path = _path()
        material = str((snapshot or {}).get("seed", 0)) + "|" + (board.fen() if board is not None else "startup")
        seed = int.from_bytes(hashlib.sha256(material.encode("utf-8")).digest()[:8], "big") or 1
        process_env = os.environ.copy()
        process_env["ARENA_ENGINE_SEED"] = str(seed)
        engine = chess.engine.SimpleEngine.popen_uci(str(path), timeout=_wall_timeout(), env=process_env)
        identity = _identify(engine, path)
        _validate_identity(identity, snapshot)
        # Physical identity is cached; per-snapshot search metadata is not.
        return engine, {**identity, **metadata}, started
    except TimeoutError as exc:
        _close(engine)
        raise EngineTimeout("Stockfish startup wall deadline exceeded") from exc
    except InfrastructureError:
        _close(engine)
        raise
    except (OSError, chess.engine.EngineError) as exc:
        _close(engine)
        raise InfrastructureError("Stockfish startup failed: " + type(exc).__name__) from exc


def check_engine(snapshot: dict | None = None) -> dict:
    engine, identity, _ = _open(snapshot)
    try:
        return identity
    finally:
        _close(engine)


def _prepare(engine: chess.engine.SimpleEngine, parameters: dict, judge: bool, started: float,
             mode: str = "fixed_work") -> chess.engine.Limit:
    if mode not in ("native", "fixed_work"):
        raise InfrastructureError("Unknown Stockfish search mode")
    threads = parameters.get("threads", 1)
    if type(threads) is not int or threads < 1:
        raise InfrastructureError("Stockfish Threads must be a positive integer")
    if mode == "fixed_work" and threads != 1:
        raise InfrastructureError("Ranked deterministic searches require Threads=1")
    thread_option = engine.options.get("Threads")
    if mode == "native" and thread_option is None:
        raise InfrastructureError("Stockfish does not expose a Threads option")
    if thread_option is not None and ((thread_option.min is not None and threads < thread_option.min)
                                      or (thread_option.max is not None and threads > thread_option.max)):
        raise InfrastructureError("Requested Threads is outside this Stockfish build's range")
    if mode == "fixed_work" and not judge and (parameters.get("limit_strength", False) or int(parameters.get("skill", 20)) < 20):
        if "ArenaSeed-1" not in str(engine.id.get("name", "")):
            raise InfrastructureError("Limited-strength ranked play requires the ArenaSeed-1 Stockfish build")
    options: dict[str, Any] = {}
    if thread_option is not None:
        options["Threads"] = threads
    if "Hash" in engine.options:
        # Search memory belongs to frozen A; B supplies only a legacy default.
        options["Hash"] = int(parameters.get("hash_mb", get_site().get("engine_hash_mb", 16)))
    if "UCI_LimitStrength" in engine.options:
        options["UCI_LimitStrength"] = bool(parameters.get("limit_strength", False)) and not judge
    if not judge and parameters.get("limit_strength", False):
        elo = int(parameters.get("elo", 1320))
        option = engine.options.get("UCI_Elo")
        if option is None or (option.min is not None and elo < option.min) or (option.max is not None and elo > option.max):
            raise InfrastructureError("Requested UCI_Elo is outside this Stockfish build's range")
        options["UCI_Elo"] = elo
    if "Skill Level" in engine.options:
        options["Skill Level"] = 20 if judge else int(parameters.get("skill", 20))
    if "UCI_AnalyseMode" in engine.options:
        options["UCI_AnalyseMode"] = bool(judge)
    remaining = _wall_timeout() - (time.monotonic() - started)
    if remaining <= 0:
        raise EngineTimeout("Stockfish wall deadline exceeded before setup")
    engine.timeout = remaining
    engine.configure(options)
    if "Clear Hash" in engine.options:
        remaining = _wall_timeout() - (time.monotonic() - started)
        if remaining <= 0:
            raise EngineTimeout("Stockfish wall deadline exceeded before Clear Hash")
        engine.timeout = remaining
        engine.configure({"Clear Hash": None})
    remaining = _wall_timeout() - (time.monotonic() - started)
    if remaining <= 0:
        raise EngineTimeout("Stockfish wall deadline exceeded during setup")
    engine.timeout = remaining
    depth = max(1, int(parameters.get("depth", 16)))
    if mode == "native":
        think_ms = float(parameters.get("think_ms", 500))
        if not math.isfinite(think_ms) or think_ms <= 0:
            raise InfrastructureError("Stockfish think_ms must be positive and finite")
        return chess.engine.Limit(time=think_ms / 1000.0, depth=depth)
    nodes = max(1, int(float(parameters.get("think_ms", 500)) * float(parameters.get("nodes_per_ms", 100))))
    return chess.engine.Limit(depth=depth, nodes=nodes)


def _bounded_search(engine: chess.engine.SimpleEngine, coroutine, started: float):
    # Bound both modes independently; no partial result is accepted at the wall deadline.
    remaining = _wall_timeout() - (time.monotonic() - started)
    if remaining <= 0:
        coroutine.close()
        raise EngineTimeout("Stockfish wall deadline exceeded before search")
    future = asyncio.run_coroutine_threadsafe(coroutine, engine.protocol.loop)
    try:
        return future.result(timeout=remaining)
    except TimeoutError as exc:
        # Terminate before cancelling analysis: cancellation propagates to
        # python-chess's result future and races its process-exit callback.
        engine.close()
        with contextlib.suppress(Exception):
            future.result(timeout=1.0)
        raise EngineTimeout("Stockfish wall deadline exceeded; partial search discarded") from exc


def evaluate(board: chess.Board, perspective: chess.Color, snapshot: dict) -> Evaluation:
    """Each invocation starts and closes its own independent judge process."""
    engine = None
    try:
        engine, identity, started = _open(snapshot, board)
        parameters = snapshot.get("judge", {})
        limit = _prepare(engine, parameters, True, started, snapshot.get("search_mode", "fixed_work"))
        identity = _search_identity(identity, parameters, limit)
        info = _bounded_search(engine, engine.protocol.analyse(board, limit, info=chess.engine.INFO_SCORE | chess.engine.INFO_BASIC), started)
        score = info.get("score")
        if score is None:
            raise InfrastructureError("Stockfish completed without a score")
        mate_cp = int(parameters.get("mate_cp", 100000))
        cp = score.pov(perspective).score(mate_score=mate_cp)
        white_cp = score.white().score(mate_score=mate_cp)
        if cp is None or white_cp is None or not math.isfinite(cp) or not math.isfinite(white_cp):
            raise InfrastructureError("Stockfish returned an invalid score")
        return Evaluation(float(cp), float(white_cp), int(info.get("depth", 0)), int(info.get("nodes", 0)), identity)
    except TimeoutError as exc:
        raise EngineTimeout("Stockfish judge wall deadline exceeded") from exc
    except chess.engine.EngineError as exc:
        raise InfrastructureError("Stockfish judge failed: " + type(exc).__name__) from exc
    finally:
        _close(engine)


def opponent_move(board: chess.Board, level: int, number: int, snapshot: dict) -> tuple[chess.Move, dict]:
    parameters = snapshot["levels"][level - 1]
    if parameters.get("random_bot", False) or str(parameters.get("opponent", "")).lower() == "random":
        legal = sorted(board.legal_moves, key=lambda move: move.uci())
        if not legal:
            raise InfrastructureError("Opponent has no legal move")
        material = "|".join([str(snapshot.get("seed", 0)), str(level), str(number), board.fen(), *(move.uci() for move in board.move_stack)])
        seed = int.from_bytes(hashlib.sha256(material.encode("utf-8")).digest(), "big")
        return random.Random(seed).choice(legal), {"name": "seeded_random", "seed": str(snapshot.get("seed", 0)), **search_metadata(snapshot)}
    engine = None
    try:
        engine, identity, started = _open(snapshot, board)
        limit = _prepare(engine, parameters, False, started, snapshot.get("search_mode", "fixed_work"))
        identity = _search_identity(identity, parameters, limit)
        result = _bounded_search(engine, engine.protocol.play(board, limit, info=chess.engine.INFO_BASIC), started)
        move = result.move
        if move is None or move not in board.legal_moves:
            raise InfrastructureError("Stockfish returned no legal opponent move")
        return move, identity
    except TimeoutError as exc:
        raise EngineTimeout("Stockfish opponent wall deadline exceeded") from exc
    except chess.engine.EngineError as exc:
        raise InfrastructureError("Stockfish opponent failed: " + type(exc).__name__) from exc
    finally:
        _close(engine)
