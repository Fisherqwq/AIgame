"""Persistent competition state machine, leased workers, and public/AI APIs."""
from __future__ import annotations

import asyncio
import contextlib
import copy
import hashlib
import json
import re
import secrets
import time
import uuid
from statistics import fmean
from typing import Any

import chess
from fastapi import Body, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, StreamingResponse
from sqlalchemy import and_, delete, func, or_, select, update
from sqlalchemy.exc import IntegrityError

from . import db, engine, links, security
from .config import get_parameters, get_site, settings
from .scoring import move_accuracy, score_game, summarize_games, win_chance

_UCI = re.compile(r"^[a-h][1-8][a-h][1-8][qrbn]?$")
_RUNNING: set[asyncio.Task] = set()
_STOPPING = False
_LAST_CLEANUP = 0.0


def _now() -> float:
    return time.time()


def _id() -> str:
    return uuid.uuid4().hex


def _snapshot() -> tuple[int, dict]:
    parameters = get_parameters()
    return parameters.id, copy.deepcopy(parameters.snapshot)


def _lock_room(session, room_id: str):
    # A first write serializes SQLite mutations; PostgreSQL locks this row too.
    result = session.execute(update(db.Room).where(db.Room.id == room_id).values(updated_at=_now()))
    if not result.rowcount:
        raise HTTPException(404, "房间不存在")
    return session.get(db.Room, room_id, populate_existing=True)


def _global_lock(session) -> None:
    key = "competition-admission"
    if session.get(db.Lease, key) is None:
        try:
            with session.begin_nested():
                session.add(db.Lease(id=key, owner="coordination", expires_at=0))
                session.flush()
        except IntegrityError:
            pass
    session.execute(update(db.Lease).where(db.Lease.id == key).values(owner="coordination", expires_at=0))


def _event(session, room_id: str, kind: str, payload: dict | None = None) -> None:
    session.add(db.Event(room_id=room_id, type=kind, payload=dict(payload or {}), created_at=_now()))


def _queue(session, room_id: str, game_id: str | None, kind: str, payload: dict,
           task_id: str | None = None, enforce_limit: bool = False):
    if enforce_limit:
        _global_lock(session)
        count = session.scalar(select(func.count()).select_from(db.Task).where(db.Task.status.in_(["pending", "running"]))) or 0
        if count >= int(get_site().get("task_queue_limit", 128)):
            raise HTTPException(429, "任务队列已满，请稍后重试")
    task = db.Task(id=task_id or _id(), room_id=room_id, game_id=game_id,
                   kind=kind, payload=dict(payload), status="pending", attempts=0,
                   available_at=_now(), lease_until=0, lease_owner=None, last_error=None)
    session.add(task)
    return task


def _board(game) -> chess.Board:
    board = chess.Board((game.details or {}).get("start_fen", chess.STARTING_FEN))
    for item in game.history or []:
        value = item.get("uci") if isinstance(item, dict) else item
        board.push_uci(value)
    if board.fen() != game.fen:
        raise engine.InfrastructureError("Persisted game FEN/history mismatch")
    return board


def _active_game(session, round_id: str):
    return session.scalar(select(db.Game).where(db.Game.round_id == round_id, db.Game.status.in_(["active", "infrastructure_paused"])).order_by(db.Game.created_at.desc()).limit(1))


def _round_games(session, round_id: str) -> list:
    return list(session.scalars(select(db.Game).where(db.Game.round_id == round_id).order_by(db.Game.level, db.Game.number, db.Game.created_at)))


def _sequence(session, room_id: str) -> int:
    return int(session.scalar(select(func.max(db.Event.id)).where(db.Event.room_id == room_id)) or 0)


def _new_game(session, room, round_, number: int) -> Any:
    color = (number % 2) == 1
    now = _now()
    game = db.Game(
        id=_id(), round_id=round_.id, level=round_.level, number=number,
        fen=chess.STARTING_FEN, history=[], agent_color=color,
        invalid_attempts=0, first_legal=0, move_requests=0, plies=0,
        status="active", winner=None, result_points=None, accuracy=None,
        legal_pct=None, score=None, effective_moves=0, cp_loss=0,
        details={"start_fen": chess.STARTING_FEN, "turn_started_at": now if color else None,
                 "awaiting_move": color, "invalid_total": 0},
        created_at=now, completed_at=None,
    )
    session.add(game)
    session.flush()
    if not color:
        _queue(session, room.id, game.id, "opponent", {"expected_ply": 0})
    _event(session, room.id, "state", {"game_id": game.id, "level": game.level,
                                      "number": number, "fen": game.fen,
                                      "agent_color": "white" if color else "black"})
    return game


def _new_round(session, room, parameter_id: int, snapshot: dict) -> Any:
    now = _now()
    round_ = db.Round(id=_id(), room_id=room.id, number=room.round_no,
                      parameter_id=parameter_id, snapshot=copy.deepcopy(snapshot),
                      status="active", level=1, passed_levels=0, review="",
                      report="", report_pledge="", host_approved=False,
                      created_at=now, completed_at=None)
    session.add(round_)
    session.flush()
    room.active_round_id = round_.id
    room.status = "active"
    room.updated_at = now
    _new_game(session, room, round_, 1)
    return round_


def create_room(nickname: str, mode: str, model_name: str = "AI") -> dict:
    nickname = str(nickname).strip()
    model_name = str(model_name).strip()
    if len(nickname) > 80 or not model_name or len(model_name) > 100:
        raise HTTPException(422, "昵称或模型名称长度无效")
    if mode not in ("manual", "auto"):
        raise HTTPException(422, "模式应为 manual 或 auto")
    parameter_id, snapshot = _snapshot()
    ai_token, host_token, watch_token = (secrets.token_urlsafe(32) for _ in range(3))
    now = _now()
    with db.session() as session:
        room = db.Room(id=_id(), nickname=nickname, mode=mode, model_name=model_name,
                       ai_hash=security.token_hash(ai_token), host_hash=security.token_hash(host_token),
                       watch_hash=security.token_hash(watch_token), ai_cipher=security.encrypt_secret(ai_token),
                       watch_cipher=security.encrypt_secret(watch_token),
                       round_no=1, status="active", active_round_id=None,
                       created_at=now, updated_at=now, terminated=False)
        session.add(room)
        session.flush()
        _new_round(session, room, parameter_id, snapshot)
        session.flush()
        session.expunge(room)
    return {"room": room, "room_id": room.id, "ai_token": ai_token,
            "host_token": host_token, "watch_token": watch_token}


def _record_dict(record) -> dict:
    keys = ("id", "room_id", "round_id", "model_name", "nickname", "challenge_no", "reached_level",
            "highest_clear_at", "first_clear_at", "average_score", "games_count", "latest_at",
            "highlight", "performance", "insufficient", "parameter_id", "snapshot", "details", "recomputed_from")
    result = {key: copy.deepcopy(getattr(record, key)) for key in keys}
    result["version"] = "v" + str(record.parameter_id)
    result["completed_at"] = record.latest_at
    result["performance_label"] = "自定义表现刻度（非官方Elo）"
    result.update(engine.search_metadata(record.snapshot))
    return result


def _game_dict(game, unlocked: bool, moves: list | None = None, watch: bool = False) -> dict:
    history = []
    for row in game.history or []:
        item = dict(row) if isinstance(row, dict) else {"uci": row}
        if not watch and not unlocked:
            item.pop("cp", None)
        history.append(item)
    data = {"id": game.id, "game_id": game.id, "level": game.level, "number": game.number,
            "fen": game.fen, "history": history, "status": game.status,
            "winner": game.winner, "plies": game.plies,
            "agent_color": "white" if game.agent_color else "black"}
    if unlocked:
        data.update({key: getattr(game, key) for key in ("result_points", "accuracy", "legal_pct", "score", "effective_moves", "cp_loss", "first_legal", "move_requests")})
        data["end_reason"] = (game.details or {}).get("end_reason")
        if moves is not None:
            data["moves"] = [{key: getattr(move, key) for key in ("id", "ply", "uci", "fen_before", "fen_after", "cp_before", "cp_after", "win_before", "win_after", "accuracy", "effective", "first_try")} for move in moves]
    return data


def _previous_review(session, room, round_) -> str:
    previous = session.scalar(select(db.Round).where(db.Round.room_id == room.id, db.Round.number < round_.number).order_by(db.Round.number.desc()).limit(1))
    return previous.review if previous is not None else ""


def _state(session, room, watch: bool = False) -> dict:
    round_ = session.get(db.Round, room.active_round_id)
    if round_ is None:
        raise HTTPException(409, "比赛状态尚未就绪")
    games = _round_games(session, round_.id)
    game = next((item for item in reversed(games) if item.status in ("active", "infrastructure_paused")), games[-1] if games else None)
    locked = round_.status in ("active", "infrastructure_paused")
    awaiting = bool(game and game.status == "active" and (game.details or {}).get("awaiting_move", False) and not room.terminated)
    board = _board(game) if game else chess.Board()
    history = _game_dict(game, False, watch=watch)["history"] if game else []
    data = {"room_id": room.id, "nickname": room.nickname, "model_name": room.model_name,
            "status": room.status, "challenge_no": round_.number, "level": round_.level,
            "game_id": game.id if game else None, "fen": game.fen if game else None,
            "history": history, "previous_review": _previous_review(session, room, round_),
            "previous_review_label": "历史反馈（上一轮）", "score_locked": locked,
            "awaiting_report": not locked and not room.terminated, "awaiting_move": awaiting,
            "host_approved": bool(round_.host_approved), "mode": room.mode,
            "agent_color": "white" if game and game.agent_color else "black",
            "sequence": _sequence(session, room.id), "parameter_id": round_.parameter_id,
            **engine.search_metadata(round_.snapshot)}
    if not watch:
        data["legal_moves"] = [move.uci() for move in board.legal_moves] if awaiting else []
    else:
        data["games"] = [_game_dict(item, not locked, watch=True) for item in games]
        record = session.scalar(select(db.Record).where(db.Record.round_id == round_.id).order_by(db.Record.latest_at.desc(), db.Record.id.desc()).limit(1)) if not locked else None
        data["record"] = _record_dict(record) if record else None
        data["review"] = round_.review if not locked else None
    if room.status == "infrastructure_paused":
        data["infrastructure"] = {"paused": True, "reason": (game.details or {}).get("pause_reason", "infrastructure"), "resumable": not room.terminated}
    return data


def _save_game_score(session, game, snapshot: dict) -> dict:
    moves = list(session.scalars(select(db.Move).where(db.Move.game_id == game.id).order_by(db.Move.ply)))
    result = score_game(moves, game.first_legal, game.move_requests, game.winner, snapshot)
    for key in ("result_points", "accuracy", "legal_pct", "score", "effective_moves", "cp_loss"):
        setattr(game, key, result[key])
    details = dict(game.details or {})
    details["legal_penalized"] = result["penalized"]
    game.details = details
    for move, item in zip(moves, result["moves"]):
        for key in ("win_before", "win_after", "accuracy", "effective"):
            setattr(move, key, item[key])
    return result


def _build_record(session, room, round_, games: list, recomputed_from: str | None = None,
                  scoring_snapshot: dict | None = None, game_values: list | None = None):
    snapshot = scoring_snapshot if scoring_snapshot is not None else round_.snapshot
    values = game_values if game_values is not None else games
    summary = summarize_games(values, snapshot)
    cleared = round_.passed_levels >= 4
    history = list(session.scalars(select(db.Record).where(db.Record.room_id == room.id, db.Record.highlight.is_(True)))) if cleared else []
    clear_numbers = [record.challenge_no for record in history] + ([round_.number] if cleared else [])
    clear_scores = [(record.average_score, record.challenge_no) for record in history]
    if cleared:
        clear_scores.append((summary["average_score"], round_.number))
    highest_clear = min(clear_scores, key=lambda item: (-item[0], item[1]))[1] if clear_scores else None
    details = dict(summary)
    details["passed_levels"] = round_.passed_levels
    details["games"] = [{"game_id": game.id, "level": game.level, "number": game.number,
                         "winner": game.winner, **{key: (value.get(key) if isinstance(value, dict) else getattr(value, key)) for key in ("score", "accuracy", "legal_pct", "result_points", "effective_moves", "cp_loss")}}
                        for game, value in zip(games, values)]
    record = db.Record(id=_id(), room_id=room.id, round_id=round_.id,
                       model_name=room.model_name, nickname=room.nickname,
                       challenge_no=round_.number, reached_level=max((game.level for game in games), default=1),
                       highest_clear_at=highest_clear,
                       first_clear_at=min(clear_numbers) if clear_numbers else None,
                       average_score=summary["average_score"], games_count=summary["games_count"],
                       latest_at=_now(), highlight=cleared, performance=summary["performance"],
                       insufficient=summary["insufficient"], parameter_id=round_.parameter_id,
                       snapshot=copy.deepcopy(snapshot), details=details,
                       recomputed_from=recomputed_from)
    session.add(record)
    return record


def _review_feedback(games: list[dict], snapshot: dict) -> dict:
    precision = int(snapshot.get("accuracy", {}).get("precision", 6))
    grouped: dict[int, list[dict]] = {}
    worst_moves = []
    for game in games:
        level = int(game["level"])
        grouped.setdefault(level, []).append(game)
        for move in game.get("moves", []):
            drop = float(move["win_before"]) - float(move["win_after"])
            if drop > 0:
                worst_moves.append({"game_id": game["id"], "level": level,
                                    "number": game["number"], "ply": move["ply"],
                                    "uci": move["uci"], "fen_before": move["fen_before"],
                                    "win_before": move["win_before"], "win_after": move["win_after"],
                                    "win_drop": round(drop, precision)})
    levels = []
    for level, played in sorted(grouped.items()):
        # Display summaries average played-game metrics; they do not rescore moves.
        average = {key: round(fmean(float(game.get(key) or 0) for game in played), precision)
                   for key in ("accuracy", "legal_pct", "result_points", "score")}
        names = snapshot.get("levels", [])
        name = names[level - 1].get("name", "L" + str(level)) if 1 <= level <= len(names) else "L" + str(level)
        levels.append({"level": level, "name": name, "games_count": len(played),
                       **average, "result": average["result_points"],
                       "wdl": {"wins": sum(game["winner"] == "ai" for game in played),
                               "draws": sum(game["winner"] == "draw" for game in played),
                               "losses": sum(game["winner"] == "opponent" for game in played)},
                       "aggregation": "played_game_arithmetic_mean"})
    worst_moves.sort(key=lambda move: (-(float(move["win_before"]) - float(move["win_after"])),
                                       move["level"], move["number"], move["ply"], move["game_id"]))
    limit = max(0, int(get_site().get("review_worst_moves", 5)))
    return {"levels": levels, "worst_moves": worst_moves[:limit]}


def _finish_round(session, room, round_, reason: str) -> None:
    round_.status = "terminated" if room.terminated else "completed"
    round_.completed_at = _now()
    room.status = "terminated" if room.terminated else "completed"
    games = [game for game in _round_games(session, round_.id) if game.status in ("completed", "terminated")]
    record = _build_record(session, room, round_, games)
    session.flush()
    game_reviews = [_game_dict(game, True, list(session.scalars(select(db.Move).where(db.Move.game_id == game.id).order_by(db.Move.ply)))) for game in games]
    round_.review = json.dumps({"label": "本轮完整复盘", "challenge_no": round_.number,
                               "reason": reason, "passed_levels": round_.passed_levels,
                               "record": _record_dict(record), "games": game_reviews,
                               **_review_feedback(game_reviews, round_.snapshot)}, ensure_ascii=False, separators=(",", ":"))
    _event(session, room.id, "round_end", {"challenge_no": round_.number, "reason": reason, "score_locked": False, "passed_levels": round_.passed_levels})


def _finish_game(session, room, round_, game, winner: str, reason: str, terminate: bool = False) -> None:
    game.status = "terminated" if terminate else "completed"
    game.winner = winner
    game.completed_at = _now()
    details = dict(game.details or {})
    details.update({"awaiting_move": False, "turn_started_at": None, "end_reason": reason})
    game.details = details
    _save_game_score(session, game, round_.snapshot)
    _event(session, room.id, "game_end", {"game_id": game.id, "level": game.level, "number": game.number,
                                         "winner": winner, "reason": reason, "fen": game.fen, "score_locked": True})
    session.flush()
    if terminate:
        _finish_round(session, room, round_, "terminated")
        return
    games = [item for item in _round_games(session, round_.id) if item.level == game.level]
    wins = sum(item.winner == "ai" for item in games)
    losses = sum(item.winner == "opponent" for item in games)
    draws = sum(item.winner == "draw" for item in games)
    bo3 = round_.snapshot.get("bo3", {})
    if wins >= int(bo3.get("wins_to_advance", 2)):
        round_.passed_levels = max(round_.passed_levels, game.level)
        if game.level >= 5:
            _finish_round(session, room, round_, "all_levels_passed")
        else:
            round_.level = game.level + 1
            _event(session, room.id, "level", {"level": round_.level, "passed_levels": round_.passed_levels})
            _new_game(session, room, round_, 1)
    elif losses >= int(bo3.get("losses_to_end", 2)):
        _finish_round(session, room, round_, "loss_limit")
    elif draws >= int(bo3.get("draws_to_end", 3)):
        _finish_round(session, room, round_, "draw_limit")
    else:
        _new_game(session, room, round_, len(games) + 1)


def _outcome(board: chess.Board, game, snapshot: dict) -> tuple[str, str] | None:
    outcome = board.outcome(claim_draw=True)
    if outcome is not None:
        winner = "draw" if outcome.winner is None else "ai" if outcome.winner == game.agent_color else "opponent"
        return winner, outcome.termination.name.lower()
    if len(board.move_stack) >= int(snapshot.get("max_plies", 240)):
        return "draw", "max_plies"
    return None


def _append_move(game, board: chess.Board, move: chess.Move, actor: str, cp: float | None = None) -> dict:
    san = board.san(move)
    color = "white" if board.turn else "black"
    board.push(move)
    item = {"ply": len(board.move_stack), "uci": move.uci(), "san": san,
            "fen": board.fen(), "color": color, "actor": actor}
    if cp is not None:
        item["cp"] = cp
    game.history = [*(game.history or []), item]
    game.fen = board.fen()
    game.plies = len(board.move_stack)
    return item


def _owned_task(session, task_id: str, owner: str):
    task = session.get(db.Task, task_id, populate_existing=True)
    if task is None or task.status != "running" or task.lease_owner != owner or task.lease_until <= _now():
        return None
    return task


def _task_done(task) -> None:
    task.status = "done"
    task.lease_until = 0
    task.lease_owner = None
    task.last_error = None


def _resume_status(room, round_, game) -> None:
    if room.terminated:
        return
    if room.status == "infrastructure_paused":
        room.status = "active"
        round_.status = "active"
        game.status = "active"
        details = dict(game.details or {})
        details.pop("pause_reason", None)
        game.details = details


def _run_ai(task_id: str, owner: str) -> None:
    with db.session() as session:
        task = session.get(db.Task, task_id)
        if task is None:
            return
        room_id, game_id = task.room_id, task.game_id
        payload = copy.deepcopy(task.payload)
        game = session.get(db.Game, game_id)
        round_ = session.get(db.Round, game.round_id) if game else None
        if game is None or round_ is None:
            return
        snapshot = copy.deepcopy(round_.snapshot)
        board = _board(game)
        agent_color = game.agent_color
    legal = False
    move = None
    if payload.get("uci_syntax_valid", True):
        try:
            move = chess.Move.from_uci(str(payload.get("uci", "")))
            legal = move in board.legal_moves and board.turn == agent_color
        except ValueError:
            pass
    before = after = None
    if legal:
        before = engine.evaluate(board, agent_color, snapshot)
        after_board = board.copy(stack=True)
        after_board.push(move)
        after = engine.evaluate(after_board, agent_color, snapshot)
    with db.session() as session:
        room = _lock_room(session, room_id)
        task = _owned_task(session, task_id, owner)
        if task is None:
            return
        game = session.get(db.Game, game_id, populate_existing=True)
        round_ = session.get(db.Round, game.round_id)
        if room.terminated or game.status not in ("active", "infrastructure_paused") or round_.status not in ("active", "infrastructure_paused") or game.plies != int(payload.get("expected_ply", -1)):
            task.status = "cancelled"
            task.lease_owner = None
            task.lease_until = 0
            return
        _resume_status(room, round_, game)
        first_try = game.invalid_attempts == 0
        if first_try:
            game.move_requests += 1
        if not legal:
            game.invalid_attempts += 1
            details = dict(game.details or {})
            details["invalid_total"] = int(details.get("invalid_total", 0)) + 1
            details["awaiting_move"] = True
            details["turn_started_at"] = _now()
            game.details = details
            _event(session, room.id, "invalid", {"game_id": game.id, "ply": game.plies,
                                               "attempt": game.invalid_attempts, "retry_allowed": game.invalid_attempts < 2,
                                               "reason": "illegal_move"})
            _task_done(task)
            if game.invalid_attempts >= 2:
                _finish_game(session, room, round_, game, "opponent", "two_illegal_moves")
            return
        current_board = _board(game)
        if current_board.fen() != board.fen():
            raise engine.InfrastructureError("Game changed while evaluating a move")
        if first_try:
            game.first_legal += 1
        fen_before = game.fen
        event = _append_move(game, current_board, move, "ai", after.white_cp)
        before_win = win_chance(before.cp, snapshot)
        after_win = win_chance(after.cp, snapshot)
        session.add(db.Move(game_id=game.id, ply=game.plies, uci=move.uci(),
                            fen_before=fen_before, fen_after=game.fen,
                            cp_before=before.cp, cp_after=after.cp,
                            win_before=before_win, win_after=after_win,
                            accuracy=move_accuracy(before_win, after_win, snapshot),
                            effective=float(snapshot.get("effective_min", 5)) <= before_win <= float(snapshot.get("effective_max", 95)),
                            first_try=first_try))
        details = dict(game.details or {})
        details.update({"awaiting_move": False, "turn_started_at": None,
                        "judge_identity": after.identity,
                        "judge_searches": [*details.get("judge_searches", []),
                                           {"ply": game.plies, "before_depth": before.depth, "before_nodes": before.nodes,
                                            "after_depth": after.depth, "after_nodes": after.nodes}]})
        game.details = details
        game.invalid_attempts = 0
        _task_done(task)
        _event(session, room.id, "move", {"game_id": game.id, **event})
        terminal = _outcome(current_board, game, snapshot)
        if terminal:
            session.flush()
            _finish_game(session, room, round_, game, *terminal)
        else:
            _queue(session, room.id, game.id, "opponent", {"expected_ply": game.plies})


def _run_opponent(task_id: str, owner: str) -> None:
    with db.session() as session:
        task = session.get(db.Task, task_id)
        if task is None:
            return
        room_id, game_id = task.room_id, task.game_id
        expected_ply = int(task.payload.get("expected_ply", -1))
        game = session.get(db.Game, game_id)
        if game is None:
            return
        round_ = session.get(db.Round, game.round_id)
        snapshot = copy.deepcopy(round_.snapshot)
        board = _board(game)
        level, number = game.level, game.number
        agent_color = game.agent_color
    if board.turn == agent_color:
        raise engine.InfrastructureError("Opponent task was scheduled on the AI turn")
    move, identity = engine.opponent_move(board, level, number, snapshot)
    with db.session() as session:
        room = _lock_room(session, room_id)
        task = _owned_task(session, task_id, owner)
        if task is None:
            return
        game = session.get(db.Game, game_id, populate_existing=True)
        round_ = session.get(db.Round, game.round_id)
        if room.terminated or game.status not in ("active", "infrastructure_paused") or game.plies != expected_ply:
            task.status = "cancelled"
            task.lease_until = 0
            task.lease_owner = None
            return
        _resume_status(room, round_, game)
        current_board = _board(game)
        if current_board.fen() != board.fen():
            raise engine.InfrastructureError("Game changed during opponent search")
        event = _append_move(game, current_board, move, "opponent")
        details = dict(game.details or {})
        details.update({"awaiting_move": True, "turn_started_at": _now(), "opponent_identity": identity})
        game.details = details
        _task_done(task)
        _event(session, room.id, "move", {"game_id": game.id, **event})
        terminal = _outcome(current_board, game, snapshot)
        if terminal:
            _finish_game(session, room, round_, game, *terminal)


def _pause_task(task_id: str, owner: str, failure: Exception) -> None:
    reason = "engine_timeout" if isinstance(failure, engine.EngineTimeout) else "engine_infrastructure"
    with db.session() as session:
        task0 = session.get(db.Task, task_id)
        if task0 is None:
            return
        room = _lock_room(session, task0.room_id)
        task = _owned_task(session, task_id, owner)
        if task is None or room.terminated:
            return
        retry_limit = max(1, int(get_site().get("task_retry_limit", 3)))
        task.status = "pending" if task.attempts < retry_limit else "paused"
        task.available_at = _now() + min(30, 2 ** min(task.attempts, 5))
        task.lease_until = 0
        task.lease_owner = None
        task.last_error = reason + ": " + str(failure)[:300]
        game = session.get(db.Game, task.game_id) if task.game_id else None
        if game and game.status in ("active", "infrastructure_paused"):
            round_ = session.get(db.Round, game.round_id)
            room.status = round_.status = game.status = "infrastructure_paused"
            details = dict(game.details or {})
            details["pause_reason"] = reason
            game.details = details
        _event(session, room.id, "infrastructure_paused", {"game_id": task.game_id, "reason": reason,
                                                           "automatic_retry": task.status == "pending",
                                                           "scores_unchanged": True})


def _execute_task(task_id: str, owner: str) -> None:
    try:
        with db.session() as session:
            task = session.get(db.Task, task_id)
            if task is None:
                return
            kind = task.kind
        if kind == "ai_move":
            _run_ai(task_id, owner)
        elif kind == "opponent":
            _run_opponent(task_id, owner)
        else:
            raise engine.InfrastructureError("Unknown persistent task kind")
    except Exception as exc:
        _pause_task(task_id, owner, exc)


def _claim_task(owner: str) -> tuple[str, str] | None:
    now = _now()
    site = get_site()
    concurrency = max(1, int(site.get("engine_concurrency", 1)))
    lease_seconds = max(1.0, float(site.get("task_lease_seconds", 150)))
    with db.session() as session:
        _global_lock(session)
        leases = list(session.scalars(select(db.Lease).where(db.Lease.id.like("engine-slot:%"), db.Lease.expires_at > now)))
        if len(leases) >= concurrency:
            return None
        task = session.scalar(select(db.Task).where(or_(and_(db.Task.status == "pending", db.Task.available_at <= now),
                                                         and_(db.Task.status == "running", db.Task.lease_until <= now))).order_by(db.Task.available_at, db.Task.id).limit(1).with_for_update(skip_locked=True))
        if task is None:
            return None
        occupied = {lease.id for lease in leases}
        slot_id = next(("engine-slot:" + str(index) for index in range(concurrency) if "engine-slot:" + str(index) not in occupied), None)
        if slot_id is None:
            return None
        slot = session.get(db.Lease, slot_id)
        if slot is None:
            slot = db.Lease(id=slot_id, owner=owner, expires_at=now + lease_seconds)
            session.add(slot)
        else:
            slot.owner = owner
            slot.expires_at = now + lease_seconds
        task.status = "running"
        task.attempts += 1
        task.lease_owner = owner
        task.lease_until = now + lease_seconds
        return task.id, slot_id


def _renew(task_id: str, slot_id: str, owner: str) -> bool:
    with db.session() as session:
        now = _now()
        until = now + max(1.0, float(get_site().get("task_lease_seconds", 150)))
        result = session.execute(update(db.Task).where(db.Task.id == task_id, db.Task.status == "running", db.Task.lease_owner == owner).values(lease_until=until))
        if not result.rowcount:
            return False
        session.execute(update(db.Lease).where(db.Lease.id == slot_id, db.Lease.owner == owner).values(expires_at=until))
        return True


def _release(slot_id: str, owner: str) -> None:
    with db.session() as session:
        session.execute(delete(db.Lease).where(db.Lease.id == slot_id, db.Lease.owner == owner))


async def _heartbeat(task_id: str, slot_id: str, owner: str) -> None:
    while True:
        await asyncio.sleep(max(0.2, min(5.0, float(get_site().get("task_lease_seconds", 150)) / 3)))
        if not await asyncio.to_thread(_renew, task_id, slot_id, owner):
            return


async def _worker_task(task_id: str, slot_id: str, owner: str) -> None:
    heartbeat = asyncio.create_task(_heartbeat(task_id, slot_id, owner))
    try:
        await asyncio.to_thread(_execute_task, task_id, owner)
    finally:
        heartbeat.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await heartbeat
        await asyncio.to_thread(_release, slot_id, owner)


def _expire_move_deadlines() -> None:
    timeout = max(1.0, float(get_site().get("move_timeout_seconds", 180)))
    now = _now()
    with db.session() as session:
        candidates = list(session.scalars(select(db.Game).where(db.Game.status == "active")))
        for candidate in candidates:
            details = dict(candidate.details or {})
            started = details.get("turn_started_at")
            if not details.get("awaiting_move") or not started or now - float(started) < timeout:
                continue
            round0 = session.get(db.Round, candidate.round_id)
            room = _lock_room(session, round0.room_id)
            game = session.get(db.Game, candidate.id, populate_existing=True)
            details = dict(game.details or {})
            if game.status != "active" or not details.get("awaiting_move") or not details.get("turn_started_at") or now - float(details["turn_started_at"]) < timeout:
                continue
            pending = session.scalar(select(func.count()).select_from(db.Task).where(db.Task.game_id == game.id, db.Task.kind == "ai_move", db.Task.status.in_(["pending", "running"]))) or 0
            if pending:
                continue
            round_ = session.get(db.Round, game.round_id)
            room.status = round_.status = game.status = "infrastructure_paused"
            details["pause_reason"] = "move_timeout"
            game.details = details
            _event(session, room.id, "infrastructure_paused", {"game_id": game.id, "reason": "move_timeout", "automatic_retry": False, "scores_unchanged": True})


def _prune_state() -> None:
    global _LAST_CLEANUP
    site = get_site()
    now = _now()
    interval = min(float(site.get("sse_heartbeat_seconds", 15)), float(site.get("watcher_ttl_seconds", 45)))
    if now - _LAST_CLEANUP < interval:
        return
    with db.session() as session:
        session.execute(delete(db.Watcher).where(db.Watcher.expires_at <= now))
        session.execute(delete(db.Event).where(db.Event.created_at < now - float(site.get("events_retention_seconds", 604800))))
    _LAST_CLEANUP = now


def _worker_finished(task: asyncio.Task) -> None:
    _RUNNING.discard(task)
    if not task.cancelled():
        # Retrieve errors; an uncommitted task remains recoverable by its lease.
        task.exception()


async def _dispatcher() -> None:
    try:
        while not _STOPPING:
            try:
                site = get_site()
                capacity = max(1, int(site.get("engine_concurrency", 1)))
                while len(_RUNNING) < capacity and not _STOPPING:
                    owner = uuid.uuid4().hex
                    claimed = await asyncio.to_thread(_claim_task, owner)
                    if claimed is None:
                        break
                    task_id, slot_id = claimed
                    task = asyncio.create_task(_worker_task(task_id, slot_id, owner), name="arena-task-" + task_id)
                    _RUNNING.add(task)
                    task.add_done_callback(_worker_finished)
                await asyncio.to_thread(_expire_move_deadlines)
                await asyncio.to_thread(_prune_state)
                delay = max(0.05, float(get_site().get("worker_poll_seconds", settings.worker_poll_seconds)))
            except Exception:
                # A database outage must not permanently stop task recovery.
                delay = max(0.1, float(settings.worker_poll_seconds))
            await asyncio.sleep(delay)
    finally:
        if _RUNNING:
            await asyncio.gather(*list(_RUNNING), return_exceptions=True)


def start_workers() -> list[asyncio.Task]:
    global _STOPPING
    _STOPPING = False
    engine.check_engine(get_parameters().snapshot)
    return [asyncio.create_task(_dispatcher(), name="arena-dispatcher")]


async def stop_workers(tasks: list[asyncio.Task]) -> None:
    global _STOPPING
    _STOPPING = True
    for task in tasks:
        task.cancel()
    await asyncio.gather(*tasks, return_exceptions=True)


def terminate_room(room_id: str) -> dict:
    with db.session() as session:
        room = _lock_room(session, room_id)
        if room.terminated:
            return {"room_id": room.id, "status": room.status, "terminated": True}
        room.terminated = True
        room.status = "terminated"
        round_ = session.get(db.Round, room.active_round_id)
        session.execute(update(db.Task).where(db.Task.room_id == room.id, db.Task.status.in_(["pending", "running", "paused"])).values(status="cancelled", lease_until=0, lease_owner=None))
        game = _active_game(session, round_.id) if round_ else None
        if game:
            _finish_game(session, room, round_, game, "opponent", "terminated", terminate=True)
        elif round_ and round_.status in ("active", "infrastructure_paused"):
            _finish_round(session, room, round_, "terminated")
        _event(session, room.id, "terminated", {"terminated": True})
        return {"room_id": room.id, "status": room.status, "terminated": True}


def recompute_record(record_id: str):
    with db.session() as session:
        original = session.get(db.Record, record_id)
        if original is None:
            raise HTTPException(404, "记录不存在")
        room = _lock_room(session, original.room_id)
        round_ = session.get(db.Round, original.round_id)
        if round_ is None or round_.status in ("active", "infrastructure_paused"):
            raise HTTPException(409, "比赛尚未结束")
        games = [game for game in _round_games(session, round_.id) if game.status in ("completed", "terminated")]
        values = []
        for game in games:
            moves = list(session.scalars(select(db.Move).where(db.Move.game_id == game.id).order_by(db.Move.ply)))
            value = score_game(moves, game.first_legal, game.move_requests, game.winner, original.snapshot)
            value["level"] = game.level
            values.append(value)
        record = _build_record(session, room, round_, games, recomputed_from=original.id,
                               scoring_snapshot=original.snapshot, game_values=values)
        # A recomputation retains the identity displayed by its source record.
        record.model_name, record.nickname = original.model_name, original.nickname
        record.challenge_no, record.parameter_id = original.challenge_no, original.parameter_id
        record.highlight = original.highlight
        record.first_clear_at, record.highest_clear_at = original.first_clear_at, original.highest_clear_at
        session.flush()
        session.expunge(record)
        return record


def host_invite(room_id: str, host_token: str, request: Request) -> dict:
    with db.session() as session:
        room = session.get(db.Room, room_id, with_for_update=True)
        if room is None or not secrets.compare_digest(room.host_hash, security.token_hash(host_token)):
            raise HTTPException(403, "访问受限")
        ai_token = security.decrypt_secret(room.ai_cipher)
        migrated_watch = not room.watch_cipher
        if migrated_watch:
            watch_token = secrets.token_urlsafe(32)
            room.watch_hash = security.token_hash(watch_token)
            room.watch_cipher = security.encrypt_secret(watch_token)
        else:
            watch_token = security.decrypt_secret(room.watch_cipher)
    base, source = links.effective_base(request)
    result = {"room_id": room_id, **links.room_urls(room_id, ai_token, base, watch_token=watch_token), "base_source": source}
    if migrated_watch:
        result["notice"] = "此旧房间的只读观战凭据已更新，请使用新观战链接。"
    return result


def _viewer_id(request: Request, room_id: str) -> tuple[str, str]:
    visitor = request.cookies.get("__Host-arena-viewer", "")
    if not re.fullmatch(r"[a-f0-9]{32}", visitor):
        visitor = _id()
    return hashlib.sha256((room_id + ":" + visitor).encode()).hexdigest(), visitor


def _touch_watcher(room_id: str, watcher_id: str) -> None:
    with db.session() as session:
        until = _now() + float(get_site().get("watcher_ttl_seconds", 45))
        watcher = session.get(db.Watcher, watcher_id)
        if watcher is None:
            try:
                with session.begin_nested():
                    session.add(db.Watcher(id=watcher_id, room_id=room_id, expires_at=until))
                    session.flush()
            except IntegrityError:
                session.execute(update(db.Watcher).where(db.Watcher.id == watcher_id).values(expires_at=until))
        else:
            watcher.expires_at = until


def _room_auth(request: Request, room_id: str, role: str):
    return security.require_room(request, room_id, role)


def install_routes(app: FastAPI) -> None:
    @app.post("/api/rooms")
    def create(request: Request, body: dict = Body(...)):
        security.enforce_rate(request, "create")
        nickname = body.get("nickname", "")
        mode = body.get("mode") or get_parameters().snapshot.get("default_mode", "manual")
        if not isinstance(nickname, str) or not isinstance(mode, str):
            raise HTTPException(422, "房间参数无效")
        credentials = create_room(nickname, mode)
        base, source = links.effective_base(request)
        urls = links.room_urls(credentials["room_id"], credentials["ai_token"], base, watch_token=credentials["watch_token"])
        response = JSONResponse({"room_id": credentials["room_id"], **urls,
                                 "host_token": credentials["host_token"], "watch_token": credentials["watch_token"],
                                 "base_source": source}, status_code=201)
        security.set_watch_cookie(response, credentials["room_id"], credentials["watch_token"], request)
        return response

    @app.get("/api/stats")
    def stats(request: Request):
        security.enforce_rate(request, "public")
        with db.session() as session:
            active = session.scalar(select(func.count()).select_from(db.Room).where(db.Room.terminated.is_(False), db.Room.status.in_(["active", "infrastructure_paused"]))) or 0
            watchers = session.scalar(select(func.count()).select_from(db.Watcher).where(db.Watcher.expires_at > _now())) or 0
        return {"active_rooms": active, "watchers": watchers}

    @app.get("/api/leaderboard")
    def leaderboard(request: Request, sort: str = "rank", page: int = 1, version: str = "", q: str = ""):
        security.enforce_rate(request, "public")
        if sort not in ("rank", "recent") or page < 1 or len(q) > 100:
            raise HTTPException(422, "榜单参数无效")
        with db.session() as session:
            query = select(db.Record)
            if version:
                try:
                    version_id = int(version.removeprefix("v"))
                except ValueError:
                    raise HTTPException(422, "参数版本无效")
                query = query.where(db.Record.parameter_id == version_id)
            if q:
                escaped = q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
                query = query.where(or_(db.Record.nickname.ilike("%" + escaped + "%", escape="\\"), db.Record.model_name.ilike("%" + escaped + "%", escape="\\")))
            total = int(session.scalar(select(func.count()).select_from(query.subquery())) or 0)
            if sort == "recent":
                query = query.order_by(db.Record.latest_at.desc(), db.Record.id)
            else:
                rank_score = func.coalesce(db.Record.details["rank_average_score"].as_float(), db.Record.average_score)
                query = query.order_by(db.Record.reached_level.desc(), rank_score.desc(), db.Record.latest_at, db.Record.id)
            records = list(session.scalars(query.offset((page - 1) * 10).limit(10)))
            versions = list(session.scalars(select(db.ParameterVersion).order_by(db.ParameterVersion.id.desc())))
            return {"items": [_record_dict(record) for record in records],
                    "total": total, "page": page, "page_size": 10,
                    "versions": [{"id": item.id, "version": "v" + str(item.id), "digest": item.digest, "created_at": item.created_at} for item in versions]}

    @app.post("/api/rooms/{room_id}/claim")
    def claim(room_id: str, request: Request, body: dict = Body(...)):
        _room_auth(request, room_id, "ai")
        security.enforce_rate(request, "public")
        name = body.get("model_name", "")
        if not isinstance(name, str) or not name.strip() or len(name) > 100:
            raise HTTPException(422, "模型名称无效")
        with db.session() as session:
            room = _lock_room(session, room_id)
            if room.terminated:
                raise HTTPException(409, "房间已终止")
            room.model_name = name.strip()
            return {"room_id": room.id, "model_name": room.model_name, "claimed": True}

    @app.get("/api/rooms/{room_id}/state")
    def state(room_id: str, request: Request):
        _room_auth(request, room_id, "ai")
        security.enforce_rate(request, "public")
        with db.session() as session:
            return _state(session, session.get(db.Room, room_id))

    @app.post("/api/rooms/{room_id}/moves", status_code=202)
    def submit_move(room_id: str, request: Request, body: dict = Body(...)):
        _room_auth(request, room_id, "ai")
        security.enforce_rate(request, "move")
        uci, game_id, expected_ply, request_id = (body.get(key) for key in ("uci", "game_id", "expected_ply", "request_id"))
        if (not isinstance(uci, str) or not isinstance(game_id, str) or len(game_id) > 64
                or not isinstance(expected_ply, int) or isinstance(expected_ply, bool) or expected_ply < 0
                or not isinstance(request_id, str) or not 1 <= len(request_id) <= 128):
            raise HTTPException(422, "走子参数无效")
        task_id = "move-" + hashlib.sha256((room_id + "|" + game_id + "|" + request_id).encode()).hexdigest()[:59]
        with db.session() as session:
            room = _lock_room(session, room_id)
            existing = session.get(db.Task, task_id)
            if existing:
                if existing.payload.get("uci") != uci or existing.payload.get("expected_ply") != expected_ply:
                    raise HTTPException(409, "request_id 已用于另一请求")
                return {"accepted": True, "task_id": existing.id, "status": existing.status, "idempotent": True}
            if room.terminated or room.status != "active":
                raise HTTPException(409, "当前状态未开放走子")
            round_ = session.get(db.Round, room.active_round_id)
            game = _active_game(session, round_.id)
            if not game or game.id != game_id or game.plies != expected_ply:
                raise HTTPException(409, "棋局或步序已更新，请重新获取状态")
            if not (game.details or {}).get("awaiting_move") or _board(game).turn != game.agent_color:
                raise HTTPException(409, "尚未轮到 AI 走子")
            other = session.scalar(select(func.count()).select_from(db.Task).where(db.Task.game_id == game.id, db.Task.kind == "ai_move", db.Task.status.in_(["pending", "running", "paused"]))) or 0
            if other:
                raise HTTPException(409, "本步已有待处理请求")
            # The HTTP body limit bounds stored output; invalid syntax is a scored attempt.
            syntax_valid = len(uci) <= int(get_site().get("move_max_chars", 5)) and bool(_UCI.fullmatch(uci))
            _queue(session, room.id, game.id, "ai_move", {"uci": uci, "expected_ply": expected_ply,
                                                         "request_id": request_id, "uci_syntax_valid": syntax_valid}, task_id, True)
            return {"accepted": True, "task_id": task_id}

    @app.get("/api/rooms/{room_id}/result")
    def result(room_id: str, request: Request):
        _room_auth(request, room_id, "ai")
        security.enforce_rate(request, "public")
        with db.session() as session:
            room = session.get(db.Room, room_id)
            round_ = session.get(db.Round, room.active_round_id)
            if round_.status in ("active", "infrastructure_paused"):
                raise HTTPException(423, "本轮进行中，完整结果将在结束后解锁")
            record = session.scalar(select(db.Record).where(db.Record.round_id == round_.id).order_by(db.Record.latest_at.desc(), db.Record.id.desc()).limit(1))
            games = _round_games(session, round_.id)
            return {"room_id": room.id, "challenge_no": round_.number, "status": round_.status,
                    "score_locked": False, "review": round_.review, "record": _record_dict(record) if record else None,
                    "games": [_game_dict(game, True, list(session.scalars(select(db.Move).where(db.Move.game_id == game.id).order_by(db.Move.ply)))) for game in games],
                    "parameter_id": round_.parameter_id, "snapshot": round_.snapshot}

    @app.post("/api/rooms/{room_id}/continue")
    def continue_round(room_id: str, request: Request, body: dict = Body(...)):
        _room_auth(request, room_id, "ai")
        security.enforce_rate(request, "public")
        report, pledge = body.get("report"), body.get("pledge")
        approved = body.get("user_approved", False)
        if not isinstance(report, str) or not report.strip() or len(report) > 20000 or not isinstance(pledge, str) or not pledge.strip() or len(pledge) > 4000 or not isinstance(approved, bool):
            raise HTTPException(422, "续战须提交完整复盘报告及改进承诺")
        parameter_id, snapshot = _snapshot()
        with db.session() as session:
            room = _lock_room(session, room_id)
            round_ = session.get(db.Round, room.active_round_id)
            if room.terminated or round_.status in ("active", "infrastructure_paused"):
                raise HTTPException(409, "本轮尚未结束或房间已终止")
            if room.mode == "manual" and not (approved is True or round_.host_approved):
                raise HTTPException(403, "手动模式等待用户明确同意或房主确认")
            round_.report, round_.report_pledge = report.strip(), pledge.strip()
            room.round_no += 1
            _new_round(session, room, parameter_id, snapshot)
            _event(session, room.id, "continuation", {"challenge_no": room.round_no, "parameter_id": parameter_id, "score_locked": True})
            session.flush()
            return _state(session, room)

    @app.post("/api/rooms/{room_id}/approve")
    def approve(room_id: str, request: Request):
        _room_auth(request, room_id, "host")
        security.enforce_rate(request, "public")
        with db.session() as session:
            room = _lock_room(session, room_id)
            round_ = session.get(db.Round, room.active_round_id)
            if room.terminated or round_.status in ("active", "infrastructure_paused"):
                raise HTTPException(409, "本轮结束后可确认续战")
            round_.host_approved = True
            return {"room_id": room.id, "host_approved": True}

    @app.post("/api/rooms/{room_id}/terminate")
    def terminate(room_id: str, request: Request):
        _room_auth(request, room_id, "either")
        security.enforce_rate(request, "public")
        return terminate_room(room_id)

    @app.post("/api/rooms/{room_id}/resume")
    def resume(room_id: str, request: Request):
        _room_auth(request, room_id, "either")
        security.enforce_rate(request, "public")
        with db.session() as session:
            room = _lock_room(session, room_id)
            round_ = session.get(db.Round, room.active_round_id)
            game = _active_game(session, round_.id)
            if room.terminated or room.status != "infrastructure_paused" or not game:
                raise HTTPException(409, "当前没有待恢复的基础设施暂停")
            _resume_status(room, round_, game)
            details = dict(game.details or {})
            details["turn_started_at"] = _now() if details.get("awaiting_move") else None
            game.details = details
            paused = list(session.scalars(select(db.Task).where(db.Task.game_id == game.id, db.Task.status.in_(["paused", "pending"]))))
            for task in paused:
                task.status, task.attempts, task.available_at, task.last_error = "pending", 0, _now(), None
            _event(session, room.id, "state", {"resumed": True, "game_id": game.id, "fen": game.fen, "scores_unchanged": True})
            return {"room_id": room.id, "resumed": True, "tasks": len(paused)}

    @app.get("/api/rooms/{room_id}/invite")
    def invite(room_id: str, request: Request):
        _room_auth(request, room_id, "host")
        security.enforce_rate(request, "public")
        return host_invite(room_id, request.headers.get("X-Host-Token", ""), request)

    @app.post("/api/rooms/{room_id}/watch-access")
    def watch_access(room_id: str, request: Request, body: Any = Body(None)):
        security.enforce_rate(request, "watch_access", "join_rate_limit")
        token = body.get("token") if isinstance(body, dict) else None
        valid_shape = isinstance(token, str) and re.fullmatch(r"[A-Za-z0-9_-]{1,256}", token) is not None
        supplied_hash = security.token_hash(token if valid_shape else "")
        with db.session() as session:
            room = session.get(db.Room, room_id) if len(room_id) <= 64 else None
            expected_hash = room.watch_hash if room is not None else "0" * 64
            matches = secrets.compare_digest(supplied_hash, expected_hash)
            if not (matches and valid_shape and room is not None):
                raise HTTPException(403, "访问受限")
        response = JSONResponse({"authorized": True}, headers={"Cache-Control": "no-store"})
        security.set_watch_cookie(response, room_id, token, request)
        return response

    @app.get("/api/rooms/{room_id}/watch")
    def watch(room_id: str, request: Request):
        _room_auth(request, room_id, "watch")
        security.enforce_rate(request, "public")
        watcher_id, visitor = _viewer_id(request, room_id)
        _touch_watcher(room_id, watcher_id)
        with db.session() as session:
            data = _state(session, session.get(db.Room, room_id), watch=True)
        response = JSONResponse(data)
        response.set_cookie("__Host-arena-viewer", visitor, secure=True, httponly=True,
                            samesite="strict", path="/", max_age=max(1, int(get_site().get("watch_cookie_seconds", 86400))))
        return response

    @app.get("/api/rooms/{room_id}/events")
    async def events(room_id: str, request: Request):
        _room_auth(request, room_id, "watch")
        security.enforce_rate(request, "public")
        watcher_id, visitor = _viewer_id(request, room_id)
        raw = request.headers.get("last-event-id")
        if raw is None:
            raw = request.query_params.get("after", "0")
        try:
            last_id = int(raw)
            if not 0 <= last_id <= 2 ** 63 - 1:
                raise ValueError
        except (TypeError, ValueError):
            raise HTTPException(422, "事件序号无效")

        def read_events(after: int):
            with db.session() as session:
                rows = list(session.scalars(select(db.Event).where(db.Event.room_id == room_id, db.Event.id > after).order_by(db.Event.id).limit(200)))
                return [(row.id, row.type, dict(row.payload or {})) for row in rows]

        async def stream():
            nonlocal last_id
            heartbeat_at = 0.0
            while not await request.is_disconnected():
                try:
                    _room_auth(request, room_id, "watch")
                except HTTPException:
                    return
                rows = await asyncio.to_thread(read_events, last_id)
                for sequence, kind, payload in rows:
                    last_id = sequence
                    data = json.dumps({**payload, "room_id": room_id, "sequence": sequence}, ensure_ascii=False, separators=(",", ":"))
                    yield "id: " + str(sequence) + "\nevent: " + kind + "\ndata: " + data + "\n\n"
                now = _now()
                if now - heartbeat_at >= float(get_site().get("sse_heartbeat_seconds", 15)):
                    await asyncio.to_thread(_touch_watcher, room_id, watcher_id)
                    heartbeat_at = now
                    yield ": heartbeat\n\n"
                if len(rows) < 200:
                    await asyncio.sleep(max(0.05, float(get_site().get("sse_poll_seconds", 0.5))))
        response = StreamingResponse(stream(), media_type="text/event-stream", headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"})
        response.set_cookie("__Host-arena-viewer", visitor, secure=True, httponly=True,
                            samesite="strict", path="/", max_age=max(1, int(get_site().get("watch_cookie_seconds", 86400))))
        return response
