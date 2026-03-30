from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

from app import db
from app.models import Dialog
from app.utils.emotion_analyzer import EmotionAnalyzer
from app.utils.emotion_metrics import build_message_metrics
from app.utils.emergency_notifier import EmergencyNotifier
from app.utils.openai_client import OpenAICompatibleClient
from app.utils.text_codec import repair_mojibake_text


@dataclass
class ReplyPayload:
    text: str
    source: str  # external | local_fallback
    error: str = ""
    reasoning: str = ""


class AIService:
    """统一管理 AI 对话、情绪指标和会话落库。"""

    LOCAL_FALLBACK_PREFIX = "当前处于本地支持模式，我会继续陪你梳理当前感受。"

    def __init__(self):
        self.emotion_analyzer = EmotionAnalyzer()
        self.emergency_notifier = EmergencyNotifier()

    def _resolve_conversation_id(self, user_id: int, conversation_id: str | None = None) -> str:
        normalized = (conversation_id or "").strip()
        if normalized:
            return normalized

        latest = (
            Dialog.query.filter_by(user_id=user_id)
            .order_by(Dialog.created_at.desc())
            .first()
        )

        now = datetime.utcnow()
        if (
            latest
            and latest.conversation_id
            and latest.created_at
            and now - latest.created_at <= timedelta(minutes=30)
        ):
            return latest.conversation_id

        return f"session-{user_id}-{int(now.timestamp() * 1000)}"

    def prepare_user_message(
        self,
        user_id: int,
        content: str,
        conversation_id: str | None = None,
    ):
        normalized_conversation_id = self._resolve_conversation_id(user_id, conversation_id)
        score, _, is_extreme = self.emotion_analyzer.analyze_emotion(content)
        metrics = build_message_metrics(score, is_extreme=is_extreme)

        user_dialog = Dialog(
            user_id=user_id,
            conversation_id=normalized_conversation_id,
            role="user",
            content=content,
            emotion_score=metrics["emotion_score"],
            emotion_type=metrics["emotion_type"],
            risk_score=metrics["risk_score"],
            risk_level=metrics["risk_level"],
            is_extreme=metrics["is_extreme"],
            created_at=datetime.utcnow(),
        )
        db.session.add(user_dialog)
        db.session.flush()

        return metrics, user_dialog.id, normalized_conversation_id

    def finalize_conversation(
        self,
        user_id: int,
        user_dialog_id: int,
        conversation_id: str,
        user_content: str,
        ai_text: str,
        metrics: dict,
        reply_source: str,
        reasoning: str = "",
    ):
        normalized_ai_text = repair_mojibake_text(ai_text)
        ai_dialog = Dialog(
            user_id=user_id,
            conversation_id=conversation_id,
            role="ai",
            content=normalized_ai_text,
            created_at=datetime.utcnow(),
        )
        db.session.add(ai_dialog)
        db.session.commit()

        emergency_level = self._resolve_emergency_level(
            risk_level=metrics["risk_level"],
            is_extreme=metrics["is_extreme"],
        )
        needs_attention = emergency_level != "low"

        if emergency_level == "high":
            self._trigger_emergency(user_id, metrics=metrics, message=user_content)

        return {
            "success": True,
            "response": normalized_ai_text,
            "reply_source": reply_source,
            "reasoning": reasoning,
            "emotion_score": metrics["emotion_score"],
            "emotion_type": metrics["emotion_type"],
            "risk_score": metrics["risk_score"],
            "risk_level": metrics["risk_level"],
            "is_extreme": metrics["is_extreme"],
            "emergency_level": emergency_level,
            "needs_attention": needs_attention,
            "user_dialog_id": user_dialog_id,
            "conversation_id": conversation_id,
        }

    def process_message(
        self,
        user_id: int,
        content: str,
        conversation_id: str | None = None,
    ):
        try:
            metrics, user_dialog_id, normalized_conversation_id = self.prepare_user_message(
                user_id,
                content,
                conversation_id=conversation_id,
            )
            reply_payload = self._generate_ai_reply(
                user_id,
                content,
                metrics,
                conversation_id=normalized_conversation_id,
            )
            return self.finalize_conversation(
                user_id=user_id,
                user_dialog_id=user_dialog_id,
                conversation_id=normalized_conversation_id,
                user_content=content,
                ai_text=reply_payload.text,
                metrics=metrics,
                reply_source=reply_payload.source,
                reasoning=reply_payload.reasoning,
            )
        except Exception:
            db.session.rollback()
            raise

    def _generate_ai_reply(
        self,
        user_id: int,
        prompt: str,
        metrics: dict,
        conversation_id: str | None = None,
    ) -> ReplyPayload:
        context = self._load_recent_context(user_id, conversation_id=conversation_id)
        messages = self._build_messages(prompt, context)

        from flask import current_app

        config = current_app.config
        base_url = config.get("AI_API_BASE_URL", "https://api.siliconflow.cn/v1")
        configured_model = config.get("AI_MODEL", "")
        api_key = config.get("AI_API_KEY", "")
        request_timeout = int(config.get("AI_REQUEST_TIMEOUT", 120))

        if not configured_model or not api_key:
            fallback = self._build_local_support_reply(prompt, metrics)
            reason = "系统说明：未配置模型或 API Key，已使用本地支持模式。"
            return ReplyPayload(text=fallback, source="local_fallback", error="model/api_key missing", reasoning=reason)

        client = OpenAICompatibleClient(base_url, api_key)
        last_error = ""

        for model in self._candidate_models(configured_model):
            success, result = client.generate_response(model, messages, timeout=request_timeout)
            if success and result:
                if model != configured_model:
                    current_app.logger.warning(
                        "AI model fallback success: configured=%s, actual=%s",
                        configured_model,
                        model,
                    )
                return ReplyPayload(text=result, source="external")
            last_error = result

        current_app.logger.warning("AI external unavailable, fallback to local reply: %s", last_error)
        fallback = self._build_local_support_reply(prompt, metrics)
        reason = f"系统说明：外部模型不可用（{last_error}），已切换本地支持模式。"
        return ReplyPayload(text=fallback, source="local_fallback", error=last_error, reasoning=reason)

    def _load_recent_context(self, user_id: int, conversation_id: str | None = None):
        query = Dialog.query.filter_by(user_id=user_id)
        if conversation_id:
            query = query.filter(Dialog.conversation_id == conversation_id)

        dialogs = query.order_by(Dialog.created_at.desc()).limit(6).all()
        return list(
            reversed([
                {
                    "role": dialog.role,
                    "content": repair_mojibake_text(dialog.content),
                }
                for dialog in dialogs
            ])
        )

    @staticmethod
    def _build_messages(prompt: str, context: list):
        messages = [
            {
                "role": "system",
                "content": (
                    "你是一名专业的心理支持助手，请以共情、支持、尊重的态度回应。"
                    "避免医疗诊断，必要时提醒联系线下心理老师或紧急资源。"
                ),
            }
        ]

        for item in context:
            role = "user" if item["role"] == "user" else "assistant"
            messages.append({"role": role, "content": item["content"]})

        messages.append({"role": "user", "content": prompt})
        return messages

    @staticmethod
    def _resolve_emergency_level(risk_level: str, is_extreme: bool) -> str:
        if is_extreme or risk_level == "high":
            return "high"
        if risk_level == "medium":
            return "medium"
        return "low"

    def _trigger_emergency(self, user_id: int, metrics: dict, message: str):
        if metrics.get("risk_level") != "high" and not metrics.get("is_extreme"):
            return
        self.emergency_notifier.notify_emergency_contact(user_id, message)
        self.emergency_notifier.notify_admin(user_id, message)

    @staticmethod
    def _candidate_models(configured_model: str) -> list[str]:
        candidates = [configured_model]
        if configured_model.startswith("Pro/"):
            candidates.append(configured_model.removeprefix("Pro/"))
        if "deepseek-chat" not in candidates:
            candidates.append("deepseek-chat")

        seen = set()
        ordered = []
        for model in candidates:
            if not model or model in seen:
                continue
            ordered.append(model)
            seen.add(model)
        return ordered

    def _build_local_support_reply(self, prompt: str, metrics: dict) -> str:
        emotion_type = metrics.get("emotion_type")
        risk_level = metrics.get("risk_level")
        is_extreme = bool(metrics.get("is_extreme"))

        if is_extreme or risk_level == "high":
            return (
                f"{self.LOCAL_FALLBACK_PREFIX}\n\n"
                "我注意到你现在可能处在非常痛苦或危险的状态。请先做两件事：\n"
                "1. 立刻联系你信任的人（家人/朋友/辅导员）并告知你需要陪伴。\n"
                "2. 若你有伤害自己的冲动，请马上拨打当地紧急电话或前往最近医院急诊。\n\n"
                "如果你愿意，我可以陪你做一个 60 秒的稳定练习：\n"
                "慢慢吸气 4 秒，停 2 秒，呼气 6 秒，连续做 5 轮。"
            )

        if emotion_type == "negative":
            return (
                f"{self.LOCAL_FALLBACK_PREFIX}\n\n"
                "你已经把感受说出来了，这本身就很不容易。\n"
                "我们可以先把压力拆小一点：\n"
                "1. 现在最让你难受的一件事是什么？\n"
                "2. 这件事里你能控制的一小步是什么？\n"
                "3. 今天 30 分钟内你愿意尝试的一个微行动是什么？\n\n"
                "你可以先从第 1 个问题开始，我会跟着你一起梳理。"
            )

        if emotion_type == "positive":
            return (
                f"{self.LOCAL_FALLBACK_PREFIX}\n\n"
                "看到你此刻状态不错，真好。\n"
                "为了把这份状态延续下去，你可以试试：\n"
                "1. 记录今天最让你有能量的一件事；\n"
                "2. 给自己安排一个可完成的小目标；\n"
                "3. 和一个重要的人分享这份积极感受。\n\n"
                "你想先做哪一个？"
            )

        return (
            f"{self.LOCAL_FALLBACK_PREFIX}\n\n"
            "我在认真听你说。\n"
            "如果你愿意，我们可以从这三个角度快速梳理：\n"
            "1. 现在身体最明显的感觉是什么（紧、累、空、躁）？\n"
            "2. 这份状态从什么时候开始加重的？\n"
            "3. 此刻你最希望先被解决的一件小事是什么？\n\n"
            "你回复任意一点，我们就继续往下走。"
        )