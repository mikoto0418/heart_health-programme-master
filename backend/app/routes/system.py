from flask import Blueprint, current_app, jsonify, request

from app.utils.openai_client import OpenAICompatibleClient

system_bp = Blueprint('system', __name__)


def _probe_external_ai() -> tuple[bool, str]:
    base_url = current_app.config.get("AI_API_BASE_URL", "https://api.siliconflow.cn/v1")
    api_key = current_app.config.get("AI_API_KEY")
    client = OpenAICompatibleClient(base_url, api_key)
    return client.check_health()


@system_bp.route('/health', methods=['GET'])
def system_health():
    """系统健康检查（面向前端 SystemStatus 组件）。"""
    provider_name = current_app.config.get("AI_PROVIDER", "siliconflow")
    current_model = current_app.config.get("AI_MODEL")
    api_key = current_app.config.get("AI_API_KEY")

    ai_configured = bool(current_model and api_key)
    probe = request.args.get("probe", "1").strip().lower() in {"1", "true", "yes", "on"}

    ai_available = False
    ai_error = ""

    if ai_configured:
        if probe:
            ai_available, reason = _probe_external_ai()
            if not ai_available:
                ai_error = reason
        else:
            ai_available = True
    else:
        ai_error = "AI 未配置模型或密钥"

    available_models = [{"name": current_model}] if current_model else []

    return jsonify({
        'success': True,
        'ai_mode': 'external',
        'provider_name': provider_name,
        'current_model': current_model,
        'ai_configured': ai_configured,
        'ai_available': ai_available,
        'ai_error': ai_error,
        'ollama_available': False,
        'available_models': available_models
    })


@system_bp.route('/models', methods=['GET'])
def get_models():
    """获取可用的模型列表（当前为环境配置的硅基流动模型）。"""
    current_model = current_app.config.get("AI_MODEL")
    models = [{"name": current_model}] if current_model else []

    return jsonify({
        'success': True,
        'models': models
    })
