import os

from flask import Flask
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import inspect, text

from config import get_config

db = SQLAlchemy()
jwt = JWTManager()


@jwt.user_identity_loader
def _user_identity_lookup(identity):
    """PyJWT>=2.10 validates that the subject claim is a string."""
    return str(identity)


def _validate_security_config(app: Flask, config_name=None):
    env_name = (config_name or os.getenv("APP_ENV") or "development").strip().lower()
    if env_name not in {"production", "prod"}:
        return

    insecure_values = {None, "", "dev-secret-key"}
    missing_items = []

    if app.config.get("SECRET_KEY") in insecure_values:
        missing_items.append("SECRET_KEY")
    if app.config.get("JWT_SECRET_KEY") in insecure_values:
        missing_items.append("JWT_SECRET_KEY")

    if missing_items:
        raise RuntimeError(
            "Missing secure config in production environment: "
            + ", ".join(missing_items)
        )


def _ensure_runtime_schema(app: Flask):
    """Lightweight runtime migration for environments without Alembic."""
    with app.app_context():
        db.create_all()

        inspector = inspect(db.engine)
        table_names = set(inspector.get_table_names())

        statements = []

        if "dialogs" in table_names:
            dialog_columns = {col["name"] for col in inspector.get_columns("dialogs")}
            if "conversation_id" not in dialog_columns:
                statements.append("ALTER TABLE dialogs ADD COLUMN conversation_id VARCHAR(64)")
            if "emotion_type" not in dialog_columns:
                statements.append("ALTER TABLE dialogs ADD COLUMN emotion_type VARCHAR(20)")
            if "risk_score" not in dialog_columns:
                statements.append("ALTER TABLE dialogs ADD COLUMN risk_score INTEGER")
            if "risk_level" not in dialog_columns:
                statements.append("ALTER TABLE dialogs ADD COLUMN risk_level VARCHAR(20)")
            if "is_extreme" not in dialog_columns:
                statements.append("ALTER TABLE dialogs ADD COLUMN is_extreme BOOLEAN DEFAULT 0")

        if "emergency_records" in table_names:
            emergency_columns = {col["name"] for col in inspector.get_columns("emergency_records")}
            if "resolved_at" not in emergency_columns:
                statements.append("ALTER TABLE emergency_records ADD COLUMN resolved_at DATETIME")

        if not statements:
            return

        try:
            for stmt in statements:
                db.session.execute(text(stmt))
            db.session.commit()
        except Exception as exc:  # noqa: BLE001
            db.session.rollback()
            app.logger.warning("Runtime schema migration failed: %s", exc)


def create_app(config_name=None, config_overrides=None):
    app = Flask(__name__)
    app.config.from_object(get_config(config_name))

    if config_overrides:
        app.config.update(config_overrides)

    _validate_security_config(app, config_name)

    db.init_app(app)
    jwt.init_app(app)
    CORS(app)

    _ensure_runtime_schema(app)

    from app.routes.admin import admin_bp
    from app.routes.auth import auth_bp, login as auth_login, register as auth_register
    from app.routes.chat import chat_bp
    from app.routes.emergency import emergency_bp
    from app.routes.emotion import emotion_bp
    from app.routes.knowledge import knowledge_bp
    from app.routes.system import system_bp

    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.add_url_rule(
        "/api/login",
        view_func=auth_login,
        methods=["POST"],
        endpoint="api_login",
    )
    app.add_url_rule(
        "/api/register",
        view_func=auth_register,
        methods=["POST"],
        endpoint="api_register",
    )
    app.register_blueprint(chat_bp, url_prefix="/api/chat")
    app.register_blueprint(emotion_bp, url_prefix="/api/emotion")
    app.register_blueprint(emergency_bp, url_prefix="/api/emergency")
    app.register_blueprint(admin_bp, url_prefix="/api/admin")
    app.register_blueprint(knowledge_bp, url_prefix="/api/knowledge")
    app.register_blueprint(system_bp, url_prefix="/api/system")

    return app
