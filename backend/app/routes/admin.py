from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta
from functools import wraps

from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required

from app import db
from app.models import Dialog, EmergencyRecord, KnowledgeBase, User
from app.utils.emotion_metrics import build_message_metrics, calc_trend_label
from app.utils.jwt_identity import get_current_user_id

admin_bp = Blueprint("admin", __name__)

_INSIGHTS_CACHE: dict[int, dict] = {}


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


def _safe_days(value, default=30):
    try:
        days = int(value)
    except (TypeError, ValueError):
        days = default
    return max(1, min(days, 365))


def _is_truthy(value) -> bool:
    return str(value).strip().lower() in {"1", "true", "yes", "on"}


def _date_labels(days: int):
    today = datetime.utcnow().date()
    return [
        (today - timedelta(days=offset)).isoformat()
        for offset in range(days - 1, -1, -1)
    ]


def _normalize_dialog_metrics(dialog: Dialog):
    score = float(dialog.emotion_score if dialog.emotion_score is not None else 0.5)
    fallback = build_message_metrics(score, is_extreme=bool(dialog.is_extreme))

    emotion_type = dialog.emotion_type or fallback["emotion_type"]
    if emotion_type == "extreme":
        emotion_type = "negative"

    risk_score = dialog.risk_score if dialog.risk_score is not None else fallback["risk_score"]
    risk_level = dialog.risk_level if dialog.risk_level in {"low", "medium", "high"} else fallback["risk_level"]
    is_extreme = bool(dialog.is_extreme)

    return score, emotion_type, int(risk_score), risk_level, is_extreme


def _build_insights_snapshot(days: int):
    start_at = datetime.utcnow() - timedelta(days=days)
    labels = _date_labels(days)

    students = User.query.filter_by(role="student").all()
    all_users = User.query.filter(User.role.in_(("student", "admin"))).all()

    dialogs = (
        Dialog.query.filter(
            Dialog.role == "user",
            Dialog.created_at >= start_at,
            Dialog.emotion_score.isnot(None),
        )
        .order_by(Dialog.created_at.asc())
        .all()
    )

    daily_message_count = {label: 0 for label in labels}
    daily_score = {label: {"total": 0.0, "count": 0} for label in labels}
    daily_emotion_mix = {
        label: {"positive": 0, "neutral": 0, "negative": 0}
        for label in labels
    }
    risk_distribution = {"low": 0, "medium": 0, "high": 0}

    user_agg = defaultdict(
        lambda: {
            "message_count": 0,
            "score_total": 0.0,
            "risk_total": 0,
            "high_risk_count": 0,
            "extreme_count": 0,
            "last_message_at": None,
            "emotion_count": {"positive": 0, "neutral": 0, "negative": 0},
            "risk_count": {"low": 0, "medium": 0, "high": 0},
        }
    )

    for dialog in dialogs:
        label = dialog.created_at.date().isoformat()
        if label not in daily_message_count:
            continue

        score, emotion_type, risk_score, risk_level, is_extreme = _normalize_dialog_metrics(dialog)

        daily_message_count[label] += 1
        daily_score[label]["total"] += score
        daily_score[label]["count"] += 1
        daily_emotion_mix[label][emotion_type] += 1
        risk_distribution[risk_level] += 1

        agg = user_agg[dialog.user_id]
        agg["message_count"] += 1
        agg["score_total"] += score
        agg["risk_total"] += risk_score
        agg["risk_count"][risk_level] += 1
        agg["emotion_count"][emotion_type] += 1
        if risk_level == "high":
            agg["high_risk_count"] += 1
        if is_extreme:
            agg["extreme_count"] += 1
        agg["last_message_at"] = dialog.created_at.isoformat()

    avg_emotion_series = []
    valid_daily_scores = {}
    for label in labels:
        if daily_score[label]["count"]:
            value = daily_score[label]["total"] / daily_score[label]["count"]
            valid_daily_scores[label] = value
            avg_emotion_series.append(round(value, 4))
        else:
            avg_emotion_series.append(None)

    recent_dates = labels[-7:]
    previous_dates = labels[-14:-7]
    recent_values = [valid_daily_scores[d] for d in recent_dates if d in valid_daily_scores]
    previous_values = [valid_daily_scores[d] for d in previous_dates if d in valid_daily_scores]

    if recent_values and previous_values:
        recent_avg = sum(recent_values) / len(recent_values)
        previous_avg = sum(previous_values) / len(previous_values)
        trend_label = calc_trend_label(recent_avg, previous_avg)
        delta = recent_avg - previous_avg
    else:
        recent_avg = None
        previous_avg = None
        trend_label = "stable"
        delta = 0.0

    emergency_records = EmergencyRecord.query.filter(
        EmergencyRecord.triggered_at >= start_at
    ).all()

    emergency_status = {"pending": 0, "resolved": 0}
    resolved_daily = {label: {"count": 0, "hours_total": 0.0} for label in labels}
    total_resolve_hours = 0.0
    resolved_with_duration = 0

    for record in emergency_records:
        if record.status not in emergency_status:
            continue
        emergency_status[record.status] += 1

        if record.status != "resolved":
            continue
        if not record.resolved_at or not record.triggered_at:
            continue

        resolved_label = record.resolved_at.date().isoformat()
        if resolved_label not in resolved_daily:
            continue

        hours = max(
            0.0,
            (record.resolved_at - record.triggered_at).total_seconds() / 3600,
        )
        resolved_daily[resolved_label]["count"] += 1
        resolved_daily[resolved_label]["hours_total"] += hours
        total_resolve_hours += hours
        resolved_with_duration += 1

    all_users_insights = []
    for profile in all_users:
        agg = user_agg.get(profile.id)
        message_count = agg["message_count"] if agg else 0
        score_total = agg["score_total"] if agg else 0.0
        risk_total = agg["risk_total"] if agg else 0
        high_risk_count = agg["high_risk_count"] if agg else 0
        last_message_at = agg["last_message_at"] if agg else None

        avg_emotion = round(score_total / message_count, 4) if message_count else None
        avg_risk = round(risk_total / message_count, 2) if message_count else 0.0
        high_ratio = round(high_risk_count / message_count, 4) if message_count else 0.0
        negative_count = (agg["emotion_count"]["negative"] if agg else 0)
        negative_ratio = round(negative_count / message_count, 4) if message_count else 0.0

        all_users_insights.append(
            {
                "user_id": profile.id,
                "student_id": profile.student_id,
                "username": profile.username,
                "role": profile.role,
                "message_count": message_count,
                "avg_emotion_score": avg_emotion,
                "avg_risk_score": avg_risk,
                "high_risk_ratio": high_ratio,
                "negative_ratio": negative_ratio,
                "last_message_at": last_message_at,
                "emotion_count": agg["emotion_count"] if agg else {
                    "positive": 0,
                    "neutral": 0,
                    "negative": 0,
                },
                "risk_count": agg["risk_count"] if agg else {
                    "low": 0,
                    "medium": 0,
                    "high": 0,
                },
            }
        )

    all_users_insights.sort(
        key=lambda item: (item["avg_risk_score"], item["message_count"]),
        reverse=True,
    )
    students_insights = [item for item in all_users_insights if item["role"] == "student"]

    ranking = [
        {
            "user_id": item["user_id"],
            "student_id": item["student_id"],
            "username": item["username"],
            "avg_risk_score": item["avg_risk_score"],
            "avg_emotion_score": item["avg_emotion_score"],
            "message_count": item["message_count"],
        }
        for item in students_insights[:10]
        if item["message_count"] > 0
    ]

    scatter = [
        {
            "user_id": item["user_id"],
            "username": item["username"],
            "student_id": item["student_id"],
            "message_count": item["message_count"],
            "avg_emotion_score": item["avg_emotion_score"] if item["avg_emotion_score"] is not None else 0.5,
            "avg_risk_score": item["avg_risk_score"],
            "value": [
                item["message_count"],
                item["avg_emotion_score"] if item["avg_emotion_score"] is not None else 0.5,
                item["avg_risk_score"],
            ],
        }
        for item in students_insights
        if item["message_count"] > 0
    ]

    total_user_messages = len(dialogs)
    active_students = len([item for item in students_insights if item["message_count"] > 0])

    snapshot = {
        "days": days,
        "generated_at": datetime.utcnow().isoformat(),
        "overview": {
            "cards": {
                "total_students": len(students),
                "active_students": active_students,
                "total_user_messages": total_user_messages,
                "high_risk_messages": risk_distribution["high"],
                "pending_emergencies": emergency_status["pending"],
            },
            "trend_summary": {
                "label": trend_label,
                "recent_avg": round(recent_avg, 4) if recent_avg is not None else None,
                "previous_avg": round(previous_avg, 4) if previous_avg is not None else None,
                "delta": round(delta, 4),
            },
            "charts": {
                "message_trend": {
                    "dates": labels,
                    "counts": [daily_message_count[label] for label in labels],
                },
                "avg_emotion_trend": {
                    "dates": labels,
                    "scores": avg_emotion_series,
                },
                "risk_distribution": [
                    {"name": "low", "value": risk_distribution["low"]},
                    {"name": "medium", "value": risk_distribution["medium"]},
                    {"name": "high", "value": risk_distribution["high"]},
                ],
                "daily_emotion_mix": [
                    {
                        "date": label,
                        "positive": daily_emotion_mix[label]["positive"],
                        "neutral": daily_emotion_mix[label]["neutral"],
                        "negative": daily_emotion_mix[label]["negative"],
                    }
                    for label in labels
                ],
                "emergency_efficiency": {
                    "status": emergency_status,
                    "dates": labels,
                    "resolved_counts": [resolved_daily[label]["count"] for label in labels],
                    "avg_handle_hours": [
                        round(
                            resolved_daily[label]["hours_total"] / resolved_daily[label]["count"],
                            2,
                        )
                        if resolved_daily[label]["count"]
                        else None
                        for label in labels
                    ],
                    "overall_avg_handle_hours": round(total_resolve_hours / resolved_with_duration, 2)
                    if resolved_with_duration
                    else None,
                },
                "user_risk_ranking": ranking,
                "activity_emotion_scatter": scatter,
            },
        },
        "users": students_insights,
        "all_users": all_users_insights,
    }

    return snapshot


def _get_insights_snapshot(days: int, force_refresh=False):
    if force_refresh or days not in _INSIGHTS_CACHE:
        _INSIGHTS_CACHE[days] = _build_insights_snapshot(days)
    return _INSIGHTS_CACHE[days]


def _get_latest_student_message_at():
    latest_record = (
        db.session.query(Dialog.created_at)
        .join(User, User.id == Dialog.user_id)
        .filter(User.role == "student", Dialog.role == "user")
        .order_by(Dialog.created_at.desc())
        .first()
    )
    return latest_record[0] if latest_record else None


@admin_bp.route("/dashboard", methods=["GET"])
@admin_required
def admin_dashboard():
    total_users = User.query.count()
    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    today_logins = User.query.filter(User.last_login >= today_start).count()

    total_dialogs = Dialog.query.count()
    pending_emergencies = EmergencyRecord.query.filter_by(status="pending").count()

    return (
        jsonify(
            {
                "user_stats": {"total_users": total_users, "today_logins": today_logins},
                "dialog_stats": {"total_dialogs": total_dialogs},
                "emergency_stats": {"pending_emergencies": pending_emergencies},
            }
        ),
        200,
    )


@admin_bp.route("/users", methods=["GET"])
@admin_required
def get_users_list():
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 20, type=int)

    users = (
        User.query.order_by(User.created_at.desc())
        .paginate(page=page, per_page=per_page, error_out=False)
    )

    user_list = [
        {
            "id": user.id,
            "student_id": user.student_id,
            "username": user.username,
            "role": user.role,
            "emergency_contact": user.emergency_contact,
            "last_login": user.last_login.isoformat() if user.last_login else None,
            "created_at": user.created_at.isoformat(),
        }
        for user in users.items
    ]

    return (
        jsonify(
            {
                "users": user_list,
                "total": users.total,
                "pages": users.pages,
                "current_page": page,
            }
        ),
        200,
    )


@admin_bp.route("/emergencies", methods=["GET"])
@admin_required
def get_emergencies_list():
    status = request.args.get("status")
    query = EmergencyRecord.query
    if status in {"pending", "resolved"}:
        query = query.filter_by(status=status)

    emergencies = query.order_by(EmergencyRecord.triggered_at.desc()).all()

    emergency_list = [
        {
            "id": emergency.id,
            "user_id": emergency.user_id,
            "username": emergency.user.username,
            "triggered_at": emergency.triggered_at.isoformat(),
            "status": emergency.status,
            "resolved_at": emergency.resolved_at.isoformat() if emergency.resolved_at else None,
            "handled_by": emergency.handled_by,
            "notes": emergency.notes,
            "created_at": emergency.created_at.isoformat() if emergency.created_at else None,
        }
        for emergency in emergencies
    ]

    return jsonify({"emergencies": emergency_list}), 200


@admin_bp.route("/emergencies/<int:emergency_id>/resolve", methods=["PUT"])
@admin_required
def resolve_emergency_record(emergency_id):
    data = request.get_json() or {}
    emergency = db.session.get(EmergencyRecord, emergency_id)

    if not emergency:
        return jsonify({"error": "紧急记录不存在"}), 404

    emergency.status = "resolved"
    emergency.resolved_at = datetime.utcnow()
    emergency.handled_by = data.get("handler", "系统管理员")
    emergency.notes = data.get("notes", "")

    db.session.commit()

    return jsonify({"message": "处理完成"}), 200


@admin_bp.route("/system/data-control", methods=["POST"])
@admin_required
def system_data_control():
    data = request.get_json() or {}
    action = data.get("action")

    if action == "clear_dialogs":
        Dialog.query.delete(synchronize_session=False)
        db.session.commit()
        return jsonify({"message": "对话记录已清空"}), 200

    if action == "clear_emergencies":
        EmergencyRecord.query.delete(synchronize_session=False)
        db.session.commit()
        return jsonify({"message": "紧急记录已清空"}), 200

    if action == "clear_knowledge_base":
        KnowledgeBase.query.delete(synchronize_session=False)
        db.session.commit()
        return jsonify({"message": "知识库已清空"}), 200

    return jsonify({"error": "未知的操作类型"}), 400


@admin_bp.route("/insights/refresh", methods=["POST"])
@admin_required
def refresh_insights():
    payload = request.get_json(silent=True) or {}
    days = _safe_days(payload.get("days", 30))
    snapshot = _get_insights_snapshot(days, force_refresh=True)

    return (
        jsonify(
            {
                "message": "洞察数据已刷新",
                "days": days,
                "refreshed_at": snapshot["generated_at"],
            }
        ),
        200,
    )


@admin_bp.route("/insights/overview", methods=["GET"])
@admin_required
def get_insights_overview():
    days = _safe_days(request.args.get("days", 30))
    snapshot = _get_insights_snapshot(days, force_refresh=False)

    return (
        jsonify(
            {
                "days": days,
                "generated_at": snapshot["generated_at"],
                "overview": snapshot["overview"],
            }
        ),
        200,
    )


@admin_bp.route("/insights/status", methods=["GET"])
@admin_required
def get_insights_status():
    days = _safe_days(request.args.get("days", 30))
    snapshot = _get_insights_snapshot(days, force_refresh=False)

    latest_student_message_at = _get_latest_student_message_at()
    snapshot_generated_at = datetime.fromisoformat(snapshot["generated_at"])
    has_new_data = bool(
        latest_student_message_at and latest_student_message_at > snapshot_generated_at
    )

    return (
        jsonify(
            {
                "days": days,
                "generated_at": snapshot["generated_at"],
                "latest_student_message_at": latest_student_message_at.isoformat()
                if latest_student_message_at
                else None,
                "has_new_data": has_new_data,
            }
        ),
        200,
    )


@admin_bp.route("/insights/users", methods=["GET"])
@admin_required
def get_insights_users():
    days = _safe_days(request.args.get("days", 30))
    page = max(1, request.args.get("page", 1, type=int))
    per_page = max(1, min(request.args.get("per_page", 20, type=int), 200))
    include_admin = _is_truthy(request.args.get("include_admin"))

    snapshot = _get_insights_snapshot(days, force_refresh=False)
    users = snapshot.get("all_users", snapshot["users"]) if include_admin else snapshot["users"]

    total = len(users)
    pages = (total + per_page - 1) // per_page
    start = (page - 1) * per_page
    end = start + per_page

    return (
        jsonify(
            {
                "days": days,
                "generated_at": snapshot["generated_at"],
                "users": users[start:end],
                "total": total,
                "pages": pages,
                "current_page": page,
            }
        ),
        200,
    )


@admin_bp.route("/insights/users/<int:user_id>", methods=["GET"])
@admin_required
def get_single_user_insight(user_id):
    days = _safe_days(request.args.get("days", 30))
    start_at = datetime.utcnow() - timedelta(days=days)

    user = db.session.get(User, user_id)
    include_admin = _is_truthy(request.args.get("include_admin"))
    allowed_roles = {"student", "admin"} if include_admin else {"student"}
    if not user or user.role not in allowed_roles:
        return jsonify({"error": "用户不存在"}), 404

    dialogs = (
        Dialog.query.filter(
            Dialog.user_id == user_id,
            Dialog.role == "user",
            Dialog.created_at >= start_at,
            Dialog.emotion_score.isnot(None),
        )
        .order_by(Dialog.created_at.asc())
        .all()
    )

    timeline = []
    daily = defaultdict(lambda: {"total": 0.0, "count": 0})
    risk_count = {"low": 0, "medium": 0, "high": 0}

    for dialog in dialogs:
        score, emotion_type, risk_score, risk_level, is_extreme = _normalize_dialog_metrics(dialog)

        timeline.append(
            {
                "dialog_id": dialog.id,
                "timestamp": dialog.created_at.isoformat(),
                "emotion_score": score,
                "emotion_type": emotion_type,
                "risk_score": risk_score,
                "risk_level": risk_level,
                "is_extreme": is_extreme,
            }
        )

        day = dialog.created_at.date().isoformat()
        daily[day]["total"] += score
        daily[day]["count"] += 1
        risk_count[risk_level] += 1

    daily_trend = [
        {
            "date": day,
            "avg_emotion_score": round(info["total"] / info["count"], 4),
            "message_count": info["count"],
        }
        for day, info in sorted(daily.items())
    ]

    message_count = len(timeline)
    avg_emotion = (
        round(sum(item["emotion_score"] for item in timeline) / message_count, 4)
        if message_count
        else None
    )
    avg_risk = (
        round(sum(item["risk_score"] for item in timeline) / message_count, 2)
        if message_count
        else 0.0
    )

    return (
        jsonify(
            {
                "days": days,
                "user": {
                    "user_id": user.id,
                    "student_id": user.student_id,
                    "username": user.username,
                    "role": user.role,
                },
                "summary": {
                    "message_count": message_count,
                    "avg_emotion_score": avg_emotion,
                    "avg_risk_score": avg_risk,
                    "risk_count": risk_count,
                },
                "daily_trend": daily_trend,
                "timeline": timeline,
            }
        ),
        200,
    )
