from __future__ import annotations

POSITIVE_THRESHOLD = 0.70
NEGATIVE_THRESHOLD = 0.40

RISK_MEDIUM_THRESHOLD = 40
RISK_HIGH_THRESHOLD = 70

TREND_EPSILON = 0.05


def clamp_score(score: float | int | None) -> float:
    """Clamp emotion score to [0, 1] and normalize to float."""
    if score is None:
        return 0.5
    value = float(score)
    if value < 0:
        return 0.0
    if value > 1:
        return 1.0
    return value


def classify_emotion(score: float | int | None) -> str:
    value = clamp_score(score)
    if value >= POSITIVE_THRESHOLD:
        return "positive"
    if value < NEGATIVE_THRESHOLD:
        return "negative"
    return "neutral"


def calculate_risk_score(score: float | int | None, is_extreme: bool = False) -> int:
    value = clamp_score(score)
    base = int(round((1.0 - value) * 100))
    if is_extreme:
        return max(base, 85)
    return base


def classify_risk_level(risk_score: int | float | None) -> str:
    value = int(risk_score or 0)
    if value >= RISK_HIGH_THRESHOLD:
        return "high"
    if value >= RISK_MEDIUM_THRESHOLD:
        return "medium"
    return "low"


def build_message_metrics(score: float | int | None, is_extreme: bool = False) -> dict:
    normalized_score = clamp_score(score)
    emotion_type = classify_emotion(normalized_score)
    if is_extreme:
        emotion_type = "extreme"

    risk_score = calculate_risk_score(normalized_score, is_extreme=is_extreme)
    risk_level = classify_risk_level(risk_score)

    return {
        "emotion_score": normalized_score,
        "emotion_type": emotion_type,
        "risk_score": risk_score,
        "risk_level": risk_level,
        "is_extreme": bool(is_extreme),
    }


def calc_trend_label(recent_avg: float, previous_avg: float) -> str:
    delta = recent_avg - previous_avg
    if delta > TREND_EPSILON:
        return "improving"
    if delta < -TREND_EPSILON:
        return "declining"
    return "stable"
