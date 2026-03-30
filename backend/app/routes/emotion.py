from functools import wraps
from datetime import datetime, timedelta

from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required

from app import db
from app.models import Dialog, User
from app.utils.emotion_metrics import calc_trend_label, classify_emotion
from app.utils.jwt_identity import get_current_user_id

emotion_bp = Blueprint("emotion", __name__)


def _to_emotion_type(score: float, stored_type: str | None) -> str:
    if stored_type in {"positive", "neutral", "negative", "extreme"}:
        if stored_type == "extreme":
            return "negative"
        return stored_type
    return classify_emotion(score)


def admin_required(func):
    @wraps(func)
    @jwt_required()
    def decorated(*args, **kwargs):
        current_user_id = get_current_user_id()
        user = db.session.get(User, current_user_id)
        if not user or user.role != "admin":
            return jsonify({"error": "需要管理员权限"}), 403
        return func(*args, **kwargs)

    return decorated


@emotion_bp.route("/analysis", methods=["GET"])
@admin_required
def get_emotion_analysis():
    user_id = get_current_user_id()
    days = request.args.get("days", 7, type=int)
    days = max(1, min(days, 365))

    start_date = datetime.utcnow() - timedelta(days=days)

    emotion_data = (
        db.session.query(Dialog.created_at, Dialog.emotion_score, Dialog.emotion_type)
        .filter(
            Dialog.user_id == user_id,
            Dialog.role == "user",
            Dialog.created_at >= start_date,
            Dialog.emotion_score.isnot(None),
        )
        .order_by(Dialog.created_at.asc())
        .all()
    )

    timeline = []
    scores = []
    positive_count = 0
    negative_count = 0

    for created_at, score, emotion_type in emotion_data:
        normalized = float(score)
        scores.append(normalized)

        cls = _to_emotion_type(normalized, emotion_type)
        if cls == "positive":
            positive_count += 1
        elif cls == "negative":
            negative_count += 1

        timeline.append(
            {
                "timestamp": created_at.isoformat(),
                "score": normalized,
                "date": created_at.strftime("%m-%d %H:%M"),
            }
        )

    avg_score = (sum(scores) / len(scores)) if scores else 0.5

    return (
        jsonify(
            {
                "timeline": timeline,
                "statistics": {
                    "average_score": avg_score,
                    "total_messages": len(scores),
                    "positive_count": positive_count,
                    "negative_count": negative_count,
                },
            }
        ),
        200,
    )


@emotion_bp.route("/summary", methods=["GET"])
@admin_required
def get_emotion_summary():
    user_id = get_current_user_id()
    start_date = datetime.utcnow() - timedelta(days=30)

    emotion_data = (
        db.session.query(Dialog.created_at, Dialog.emotion_score)
        .filter(
            Dialog.user_id == user_id,
            Dialog.role == "user",
            Dialog.created_at >= start_date,
            Dialog.emotion_score.isnot(None),
        )
        .order_by(Dialog.created_at.asc())
        .all()
    )

    scores = [float(row.emotion_score) for row in emotion_data]
    if not scores:
        return (
            jsonify(
                {
                    "message": "暂无情感数据",
                    "average_score": 0.5,
                    "trend": "stable",
                }
            ),
            200,
        )

    avg_score = sum(scores) / len(scores)

    recent_scores = scores[-7:]
    previous_scores = scores[-14:-7]
    if not previous_scores or not recent_scores:
        trend = "stable"
    else:
        trend = calc_trend_label(
            recent_avg=(sum(recent_scores) / len(recent_scores)),
            previous_avg=(sum(previous_scores) / len(previous_scores)),
        )

    return (
        jsonify(
            {
                "average_score": avg_score,
                "total_analyzed": len(scores),
                "trend": trend,
                "recommendation": get_recommendation(avg_score, trend),
            }
        ),
        200,
    )


def get_recommendation(score, trend):
    if score < 0.3:
        return "检测到情绪较低，建议尽快联系心理老师或可信任的人。"
    if score < 0.5:
        if trend == "declining":
            return "近期情绪有下降趋势，建议减少压力源并寻求支持。"
        return "情绪有一定波动，建议保持作息与规律活动。"
    return "情绪状态整体稳定，继续保持。"
