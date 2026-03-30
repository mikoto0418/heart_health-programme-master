import logging
from datetime import datetime

import requests
from flask import current_app, has_app_context

from app import db
from app.models import EmergencyRecord, User

logger = logging.getLogger(__name__)


class EmergencyNotifier:
    def __init__(self):
        self.mode = "mock"
        self.webhook_url = None
        self.timeout = 10
        self.retries = 2

    def _load_runtime_config(self):
        if not has_app_context():
            return

        config = current_app.config
        self.mode = str(config.get("EMERGENCY_NOTIFY_MODE", "mock")).lower()
        self.webhook_url = config.get("EMERGENCY_NOTIFY_WEBHOOK_URL")
        self.timeout = int(config.get("EMERGENCY_NOTIFY_TIMEOUT", 10))
        self.retries = max(1, int(config.get("EMERGENCY_NOTIFY_RETRIES", 2)))

    def _dispatch_webhook(self, payload: dict) -> bool:
        if not self.webhook_url:
            logger.warning("Emergency webhook url is empty")
            return False

        last_error = None
        for attempt in range(1, self.retries + 1):
            try:
                response = requests.post(
                    self.webhook_url,
                    json=payload,
                    timeout=self.timeout
                )
                if 200 <= response.status_code < 300:
                    return True

                last_error = (
                    f"status={response.status_code}, "
                    f"body={response.text[:200]}"
                )
            except Exception as exc:  # noqa: BLE001
                last_error = str(exc)

            logger.warning(
                "Emergency webhook attempt failed",
                extra={"attempt": attempt, "error": last_error}
            )

        logger.error(
            "Emergency webhook dispatch failed",
            extra={"error": last_error, "retries": self.retries}
        )
        return False

    def _dispatch_notification(self, payload: dict) -> bool:
        self._load_runtime_config()

        if self.mode == "webhook":
            return self._dispatch_webhook(payload)

        logger.info("Emergency notification(mock)", extra={"payload": payload})
        return True

    def notify_emergency_contact(self, user_id, emergency_message):
        """Notify emergency contact and persist audit record."""
        try:
            user = db.session.get(User, user_id)
            if not user:
                return False

            emergency_record = EmergencyRecord(
                user_id=user_id,
                triggered_at=datetime.utcnow(),
                status='pending'
            )
            db.session.add(emergency_record)
            db.session.commit()

            if not user.emergency_contact:
                emergency_record.notes = "未配置紧急联系人，系统已记录事件待人工跟进。"
                db.session.commit()
                return False

            payload = {
                "event": "emergency_contact_notify",
                "user_id": user.id,
                "student_id": user.student_id,
                "username": user.username,
                "emergency_contact": user.emergency_contact,
                "message": emergency_message,
                "triggered_at": emergency_record.triggered_at.isoformat(),
            }

            success = self._dispatch_notification(payload)
            notify_status = "成功" if success else "失败"
            emergency_record.notes = f"紧急联系人通知{notify_status}；联系电话：{user.emergency_contact}"
            db.session.commit()
            return success
        except Exception as exc:  # noqa: BLE001
            logger.exception("Emergency contact notify failed", extra={"error": str(exc)})
            return False

    def notify_admin(self, user_id, emergency_message):
        """Notify admin channel for an emergency event."""
        try:
            user = db.session.get(User, user_id)
            if not user:
                return False

            payload = {
                "event": "emergency_admin_notify",
                "user_id": user.id,
                "student_id": user.student_id,
                "username": user.username,
                "message": emergency_message,
                "triggered_at": datetime.utcnow().isoformat(),
            }
            return self._dispatch_notification(payload)
        except Exception as exc:  # noqa: BLE001
            logger.exception("Emergency admin notify failed", extra={"error": str(exc)})
            return False
