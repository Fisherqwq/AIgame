"""Deterministic, snapshot-based move and challenge scoring."""
from __future__ import annotations

import math
from statistics import fmean, pstdev
from typing import Any, Iterable


def _value(row: Any, key: str, default: Any = None) -> Any:
    return row.get(key, default) if isinstance(row, dict) else getattr(row, key, default)


def win_chance(cp: float, snapshot: dict) -> float:
    coefficient = float(snapshot.get("accuracy", {}).get("cp_coefficient", 0.00368208))
    exponent = max(-700.0, min(700.0, -coefficient * float(cp)))
    return 100.0 / (1.0 + math.exp(exponent))


def move_accuracy(before: float, after: float, snapshot: dict) -> float:
    config = snapshot.get("accuracy", {})
    loss = max(0.0, float(before) - float(after))
    value = float(config.get("scale", 103.1668)) * math.exp(-float(config.get("decay", 0.04354)) * loss) - float(config.get("offset", 3.1669))
    return round(max(0.0, min(100.0, value)), int(config.get("precision", 6)))


def score_game(moves: Iterable[Any], first_legal: int, move_requests: int,
               winner: str | None, snapshot: dict) -> dict:
    """Use a Lichess-style approximation, not a line-by-line lila port.

    Recent before-position win-probability volatility weights effective moves.
    Accuracy averages that weighted mean and the unweighted harmonic mean.
    First-legal percentage counts turns, including a turn ending in two errors;
    a corrected second submission does not turn the first submission legal.
    """
    settings = snapshot.get("accuracy", {})
    low = float(snapshot.get("effective_min", 5))
    high = float(snapshot.get("effective_max", 95))
    window = max(1, int(settings.get("window", 4)))
    min_weight = max(1e-12, float(settings.get("min_weight", 0.01)))
    floor = max(1e-12, float(settings.get("harmonic_floor", 1)))
    precision = int(settings.get("precision", 6))
    chances: list[float] = []
    effective: list[dict] = []
    all_moves: list[dict] = []
    for row in moves:
        cp_before = float(_value(row, "cp_before", 0))
        cp_after = float(_value(row, "cp_after", 0))
        before = win_chance(cp_before, snapshot)
        after = win_chance(cp_after, snapshot)
        accuracy = move_accuracy(before, after, snapshot)
        chances.append(before)
        weight = max(min_weight, pstdev(chances[-window:]))
        item = {
            "id": _value(row, "id"), "ply": int(_value(row, "ply", 0)),
            "cp_before": cp_before, "cp_after": cp_after,
            "win_before": round(before, precision), "win_after": round(after, precision),
            "accuracy": accuracy, "effective": low <= before <= high,
            "cp_loss": max(0.0, cp_before - cp_after), "weight": weight,
        }
        all_moves.append(item)
        if item["effective"]:
            effective.append(item)
    if effective:
        weighted = sum(item["accuracy"] * item["weight"] for item in effective) / sum(item["weight"] for item in effective)
        harmonic = len(effective) / sum(1.0 / max(floor, item["accuracy"]) for item in effective)
        accuracy = min(100.0, max(0.0, (weighted + harmonic) / 2.0))
        cp_loss = fmean(item["cp_loss"] for item in effective)
    else:
        accuracy = 0.0
        cp_loss = 0.0
    legal_pct = 100.0 * max(0, first_legal) / move_requests if move_requests > 0 else 0.0
    legal_pct = max(0.0, min(100.0, legal_pct))
    result = 100.0 if winner == "ai" else 50.0 if winner == "draw" else 0.0
    weights = snapshot.get("weights", {})
    score = (float(weights.get("accuracy", 0.55)) * accuracy
             + float(weights.get("legal", 0.25)) * legal_pct
             + float(weights.get("result", 0.20)) * result)
    penalized = legal_pct < float(snapshot.get("legal_threshold", 80))
    if penalized:
        score *= float(snapshot.get("legal_penalty", 0.5))
    return {
        "accuracy": round(accuracy, precision), "legal_pct": round(legal_pct, precision),
        "result_points": result, "score": round(score, precision),
        "effective_moves": len(effective), "cp_loss": round(cp_loss, precision),
        "penalized": penalized, "moves": all_moves,
    }


def summarize_games(games: Iterable[Any], snapshot: dict) -> dict:
    played = list(games)
    scores = [float(_value(game, "score", 0) or 0) for game in played]
    fifth = [game for game in played if int(_value(game, "level", 0)) == 5]
    effective = sum(int(_value(game, "effective_moves", 0) or 0) for game in fifth)
    insufficient = bool(fifth) and effective < int(snapshot.get("min_effective_l5", 8))
    eligible = [game for game in played if not insufficient or int(_value(game, "level", 0)) < 5]
    rank_average = fmean(float(_value(game, "score", 0) or 0) for game in eligible) if eligible else 0.0
    performance = None
    accuracy = 0.0
    cp_loss = 0.0
    anchors = [float(item) for item in snapshot.get("anchors", [400, 1320, 1900, 2300])]
    if fifth and not insufficient and effective:
        accuracy = sum(float(_value(game, "accuracy", 0) or 0) * int(_value(game, "effective_moves", 0) or 0) for game in fifth) / effective
        cp_loss = sum(float(_value(game, "cp_loss", 0) or 0) * int(_value(game, "effective_moves", 0) or 0) for game in fifth) / effective
        # A published custom performance scale; this is not an official Elo.
        performance_settings = snapshot.get("performance", {})
        loss_scale = max(1e-12, float(performance_settings.get("loss_scale", 100)))
        accuracy_weight = float(performance_settings.get("accuracy_weight", 1))
        loss_weight = float(performance_settings.get("loss_weight", 1))
        performance = anchors[-1] + (float(snapshot.get("l5_anchor", 3650)) - anchors[-1]) * (accuracy / 100.0) ** accuracy_weight * math.exp(-loss_weight * cp_loss / loss_scale)
    elif not fifth and played:
        highest = min(len(anchors), max(int(_value(game, "level", 1)) for game in played))
        lower = anchors[highest - 2] if highest > 1 else 0.0
        upper = anchors[highest - 1]
        current = [float(_value(game, "score", 0) or 0) for game in played if int(_value(game, "level", 1)) == highest]
        performance = lower + (upper - lower) * (fmean(current) / 100.0)
    return {
        "average_score": round(fmean(scores), 6) if scores else 0.0,
        "rank_average_score": round(rank_average, 6), "games_count": len(played),
        "performance": round(performance, 2) if performance is not None else None,
        "insufficient": insufficient, "l5_effective_moves": effective,
        "l5_accuracy": round(accuracy, 6), "l5_cp_loss": round(cp_loss, 6),
        "performance_formula": "anchor4 + (l5_anchor-anchor4)*(effective_accuracy/100)^accuracy_weight*exp(-loss_weight*mean_effective_cp_loss/loss_scale)",
        "performance_scale": "custom_not_official_elo",
    }
