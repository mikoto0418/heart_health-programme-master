import pytest

from app import create_app
from app.models import EmergencyRecord, User
from app.utils.emergency_notifier import EmergencyNotifier


class FakeResponse:
    def __init__(self, status_code, text=""):
        self.status_code = status_code
        self.text = text


def test_production_requires_secure_secrets():
    with pytest.raises(RuntimeError):
        create_app(
            "production",
            config_overrides={
                "SECRET_KEY": "dev-secret-key",
                "JWT_SECRET_KEY": "dev-secret-key"
            }
        )


def test_production_accepts_secure_secrets():
    app = create_app(
        "production",
        config_overrides={
            "SECRET_KEY": "prod-secret-key-001",
            "JWT_SECRET_KEY": "prod-jwt-secret-001",
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"
        }
    )
    assert app.config["DEBUG"] is False


def test_notifier_webhook_retry_and_audit(app, monkeypatch):
    calls = []
    responses = [
        FakeResponse(500, "fail once"),
        FakeResponse(200, "ok")
    ]

    def fake_post(url, json, timeout):
        calls.append({"url": url, "payload": json, "timeout": timeout})
        return responses.pop(0)

    monkeypatch.setattr("app.utils.emergency_notifier.requests.post", fake_post)

    with app.app_context():
        app.config.update(
            EMERGENCY_NOTIFY_MODE="webhook",
            EMERGENCY_NOTIFY_WEBHOOK_URL="https://example.com/webhook",
            EMERGENCY_NOTIFY_TIMEOUT=3,
            EMERGENCY_NOTIFY_RETRIES=2
        )
        user = User.query.filter_by(student_id="test").first()
        assert user is not None

        notifier = EmergencyNotifier()
        notified = notifier.notify_emergency_contact(user.id, "需要帮助")

        assert notified is True
        assert len(calls) == 2
        assert calls[0]["url"] == "https://example.com/webhook"
        assert calls[0]["timeout"] == 3

        latest_record = EmergencyRecord.query.filter_by(user_id=user.id) \
            .order_by(EmergencyRecord.id.desc()) \
            .first()
        assert latest_record is not None
        assert "紧急联系人通知成功" in (latest_record.notes or "")
