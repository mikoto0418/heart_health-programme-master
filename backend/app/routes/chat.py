import json

from flask import Blueprint, Response, current_app, jsonify, request, stream_with_context
from flask_jwt_extended import jwt_required

from app import db
from app.models import Dialog
from app.utils.ai_service import AIService
from app.utils.jwt_identity import get_current_user_id
from app.utils.openai_client import OpenAICompatibleClient
from app.utils.text_codec import repair_mojibake_text

chat_bp = Blueprint("chat", __name__)
ai_service = AIService()


def _sse(payload: dict) -> str:
    return f"data: {json.dumps(payload, ensure_ascii=False)}\\n\\n"


def _conversation_key(dialog: Dialog) -> str:
    conversation_id = (dialog.conversation_id or "").strip()
    if conversation_id:
        return conversation_id
    created = dialog.created_at.date().isoformat() if dialog.created_at else "legacy"
    return f"legacy-{dialog.user_id}-{created}"


@chat_bp.route("/message", methods=["POST"])
@jwt_required()
def send_chat_message():
    user_id = get_current_user_id()
    data = request.get_json() or {}
    message = (data.get("message") or "").strip()
    conversation_id = (data.get("conversation_id") or "").strip() or None

    if not message:
        return jsonify({"error": "消息不能为空"}), 400

    try:
        result = ai_service.process_message(user_id, message, conversation_id=conversation_id)
        return jsonify(result), 200
    except Exception as exc:  # noqa: BLE001
        current_app.logger.error("AI 对话处理失败: %s", exc)
        return (
            jsonify(
                {
                    "success": False,
                    "response": "抱歉，暂时无法处理您的消息，请稍后再试。",
                    "emotion_score": 0.5,
                    "emotion_type": "neutral",
                    "risk_score": 50,
                    "risk_level": "medium",
                    "is_extreme": False,
                    "emergency_level": "low",
                    "needs_attention": False,
                    "conversation_id": conversation_id,
                }
            ),
            500,
        )


@chat_bp.route("/stream", methods=["POST"])
@jwt_required()
def stream_chat_message():
    user_id = get_current_user_id()
    data = request.get_json() or {}
    message = (data.get("message") or "").strip()
    conversation_id = (data.get("conversation_id") or "").strip() or None

    if not message:
        return jsonify({"error": "消息不能为空"}), 400

    try:
        metrics, user_dialog_id, normalized_conversation_id = ai_service.prepare_user_message(
            user_id,
            message,
            conversation_id=conversation_id,
        )
    except Exception as exc:  # noqa: BLE001
        db.session.rollback()
        current_app.logger.error("流式会话预处理失败: %s", exc)
        return jsonify({"error": "消息预处理失败，请重试"}), 500

    def generate():
        ai_text = ""
        reasoning_text = ""
        reply_source = "external"
        finalized = False

        try:
            config = current_app.config
            base_url = config.get("AI_API_BASE_URL", "https://api.siliconflow.cn/v1")
            configured_model = config.get("AI_MODEL", "")
            api_key = config.get("AI_API_KEY", "")
            stream_timeout = int(config.get("AI_STREAM_TIMEOUT", 240))

            if configured_model and api_key:
                context = ai_service._load_recent_context(
                    user_id,
                    conversation_id=normalized_conversation_id,
                )
                messages = ai_service._build_messages(message, context)
                client = OpenAICompatibleClient(base_url, api_key)

                last_error = ""
                external_success = False

                for model in ai_service._candidate_models(configured_model):
                    ok, stream_or_error = client.stream_response(model, messages, timeout=stream_timeout)
                    if not ok:
                        last_error = stream_or_error
                        continue

                    model_failed = False
                    partial_text = ""
                    partial_reasoning = ""

                    for event in stream_or_error:
                        event_type = event.get("type")
                        if event_type == "error":
                            model_failed = True
                            last_error = event.get("message", "流式读取失败")
                            break

                        if event_type == "reasoning":
                            delta = event.get("delta", "")
                            if delta:
                                partial_reasoning += delta
                                yield _sse({"type": "reasoning", "delta": delta})

                        if event_type == "content":
                            delta = event.get("delta", "")
                            if delta:
                                partial_text += delta
                                yield _sse({"type": "content", "delta": delta})

                    if not model_failed and partial_text.strip():
                        ai_text = partial_text
                        reasoning_text = partial_reasoning
                        external_success = True
                        if model != configured_model:
                            yield _sse({"type": "status", "message": f"模型已自动回退为 {model}"})
                        break

                if not external_success:
                    reply_source = "local_fallback"
                    fallback_reason = last_error or "外部模型不可用，已切换本地支持模式。"
                    reasoning_text = f"系统说明：{fallback_reason}"
                    fallback_text = ai_service._build_local_support_reply(message, metrics)
                    ai_text = fallback_text
                    yield _sse({"type": "reasoning", "delta": reasoning_text})
                    yield _sse({"type": "content", "delta": fallback_text})
            else:
                reply_source = "local_fallback"
                reasoning_text = "系统说明：未配置模型或 API Key，已切换本地支持模式。"
                fallback_text = ai_service._build_local_support_reply(message, metrics)
                ai_text = fallback_text
                yield _sse({"type": "reasoning", "delta": reasoning_text})
                yield _sse({"type": "content", "delta": fallback_text})

            result = ai_service.finalize_conversation(
                user_id=user_id,
                user_dialog_id=user_dialog_id,
                conversation_id=normalized_conversation_id,
                user_content=message,
                ai_text=ai_text,
                metrics=metrics,
                reply_source=reply_source,
                reasoning=reasoning_text,
            )
            finalized = True
            yield _sse({"type": "done", "payload": result})
        except GeneratorExit:
            if not finalized and ai_text.strip():
                try:
                    ai_service.finalize_conversation(
                        user_id=user_id,
                        user_dialog_id=user_dialog_id,
                        conversation_id=normalized_conversation_id,
                        user_content=message,
                        ai_text=ai_text,
                        metrics=metrics,
                        reply_source=reply_source,
                        reasoning=reasoning_text,
                    )
                except Exception:  # noqa: BLE001
                    db.session.rollback()
            raise
        except Exception as exc:  # noqa: BLE001
            db.session.rollback()
            current_app.logger.error("流式会话失败: %s", exc)
            yield _sse({"type": "error", "message": "流式回复失败，请重试。"})
            yield _sse({"type": "done", "payload": {"success": False}})

    return Response(
        stream_with_context(generate()),
        mimetype="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@chat_bp.route("/history", methods=["GET"])
@jwt_required()
def get_chat_history():
    user_id = get_current_user_id()
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 20, type=int)
    conversation_id = (request.args.get("conversation_id") or "").strip()

    query = Dialog.query.filter_by(user_id=user_id)
    if conversation_id:
        query = query.filter(Dialog.conversation_id == conversation_id)

    dialogs = query.order_by(Dialog.created_at.desc()).paginate(
        page=page,
        per_page=per_page,
        error_out=False,
    )

    history = []
    for dialog in dialogs.items:
        history.append(
            {
                "id": dialog.id,
                "conversation_id": _conversation_key(dialog),
                "role": dialog.role,
                "content": repair_mojibake_text(dialog.content),
                "emotion_score": dialog.emotion_score,
                "emotion_type": dialog.emotion_type,
                "risk_score": dialog.risk_score,
                "risk_level": dialog.risk_level,
                "is_extreme": bool(dialog.is_extreme),
                "created_at": dialog.created_at.isoformat(),
            }
        )

    return (
        jsonify(
            {
                "history": history[::-1],
                "conversation_id": conversation_id or None,
                "total": dialogs.total,
                "pages": dialogs.pages,
                "current_page": page,
            }
        ),
        200,
    )


@chat_bp.route("/sessions", methods=["GET"])
@jwt_required()
def get_chat_sessions():
    user_id = get_current_user_id()
    dialogs = (
        Dialog.query.filter_by(user_id=user_id)
        .order_by(Dialog.created_at.asc())
        .all()
    )

    sessions_map = {}
    for dialog in dialogs:
        conversation_id = _conversation_key(dialog)
        content = repair_mojibake_text(dialog.content or "").strip()
        created_at = dialog.created_at.isoformat() if dialog.created_at else None

        if conversation_id not in sessions_map:
            sessions_map[conversation_id] = {
                "conversation_id": conversation_id,
                "title": "新会话",
                "message_count": 0,
                "created_at": created_at,
                "last_message_at": created_at,
                "last_message_preview": "",
            }

        session_item = sessions_map[conversation_id]
        session_item["message_count"] += 1
        session_item["last_message_at"] = created_at

        if content:
            session_item["last_message_preview"] = content[:80]

        if dialog.role == "user" and content and session_item["title"] == "新会话":
            session_item["title"] = content[:20]

    sessions = sorted(
        sessions_map.values(),
        key=lambda item: item["last_message_at"] or "",
        reverse=True,
    )

    return jsonify({"sessions": sessions}), 200
