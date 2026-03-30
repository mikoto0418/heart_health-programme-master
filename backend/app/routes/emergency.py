from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required

from app import db
from app.models import User, EmergencyRecord
from app.utils.emergency_notifier import EmergencyNotifier
from app.utils.jwt_identity import get_current_user_id

emergency_bp = Blueprint('emergency', __name__)
notifier = EmergencyNotifier()


def _get_provider_status():
    mode = str(current_app.config.get("EMERGENCY_NOTIFY_MODE", "mock")).lower()
    webhook_url = current_app.config.get("EMERGENCY_NOTIFY_WEBHOOK_URL")

    if mode == "mock":
        return {
            "mode": mode,
            "status": "in_development",
            "detail": "紧急通知通道正在开发中，当前使用模拟通知。"
        }

    if mode == "webhook" and webhook_url:
        return {
            "mode": mode,
            "status": "ready",
            "detail": "已接入 Webhook 通知通道。"
        }

    return {
        "mode": mode,
        "status": "misconfigured",
        "detail": "通知通道尚未完成配置，系统已记录事件待人工跟进。"
    }


@emergency_bp.route('/notify', methods=['POST'])
@jwt_required()
def notify_emergency():
    """用户主动触发紧急求助。"""
    current_user_id = get_current_user_id()
    user = db.session.get(User, current_user_id)

    if not user:
        return jsonify({'success': False, 'error': '用户不存在'}), 404

    data = request.get_json() or {}
    message = (data.get('message') or '用户主动触发紧急求助，请尽快联系。').strip()

    contact_notified = notifier.notify_emergency_contact(current_user_id, message)
    admin_notified = notifier.notify_admin(current_user_id, message)
    provider_status = _get_provider_status()

    record = EmergencyRecord.query.filter_by(user_id=current_user_id) \
        .order_by(EmergencyRecord.created_at.desc()) \
        .first()

    response_message = '紧急求助已提交，系统正在通知相关人员。'
    if provider_status["status"] == "in_development":
        response_message = '紧急求助已提交，通知通道正在开发中，系统已记录并执行模拟通知。'
    elif provider_status["status"] == "misconfigured":
        response_message = '紧急求助已提交，通知通道未完成配置，系统已记录事件并等待人工跟进。'

    return jsonify({
        'success': True,
        'message': response_message,
        'result': {
            'emergency_id': record.id if record else None,
            'contact_notified': bool(contact_notified),
            'admin_notified': bool(admin_notified),
            'provider': provider_status
        }
    }), 200
