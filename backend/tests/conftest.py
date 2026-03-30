from pathlib import Path
import sys

import pytest

PROJECT_BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_BACKEND_ROOT))

from app import create_app, db  # noqa: E402
from app.models import User  # noqa: E402
from app.routes import chat as chat_routes  # noqa: E402
from app.utils.ai_service import ReplyPayload  # noqa: E402


@pytest.fixture(autouse=True)
def stub_ai_reply(monkeypatch):
    monkeypatch.setattr(
        chat_routes.ai_service,
        '_generate_ai_reply',
        lambda user_id, prompt, metrics, conversation_id=None: ReplyPayload(
            text='测试AI回复',
            source='external',
        ),
    )


@pytest.fixture()
def app():
    app = create_app(
        config_overrides={
            'TESTING': True,
            'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:',
            'JWT_SECRET_KEY': 'test-jwt-secret',
        }
    )

    with app.app_context():
        db.drop_all()
        db.create_all()

        admin = User(student_id='admin', username='系统管理员', role='admin')
        admin.set_password('admin123')

        student = User(
            student_id='test',
            username='测试学生',
            emergency_contact='13800138000',
            role='student',
        )
        student.set_password('test123')

        db.session.add_all([admin, student])
        db.session.commit()

        yield app

        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


def auth_headers(client, student_id, password):
    response = client.post(
        '/api/auth/login',
        json={'student_id': student_id, 'password': password},
    )
    assert response.status_code == 200
    token = response.get_json()['access_token']
    return {'Authorization': f'Bearer {token}'}