import json

import requests


class OpenAICompatibleClient:
    """兼容 OpenAI Chat Completions 协议的通用客户端。"""

    def __init__(self, base_url: str, api_key: str):
        self.base_url = base_url.rstrip('/')
        self.api_key = api_key

    def generate_response(self, model: str, messages: list, timeout: int = 120):
        if not self.api_key:
            return False, "未配置 API Key，无法调用外部模型。"

        url = f"{self.base_url}/chat/completions"
        payload = {
            "model": model,
            "messages": messages,
            "temperature": 0.7,
            "top_p": 0.9
        }
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        try:
            response = requests.post(url, json=payload, headers=headers, timeout=(10, timeout))
            if response.status_code == 200:
                data = response.json()
                content = self._extract_content(data)
                if content:
                    return True, content
                return False, "外部模型返回空响应。"

            return False, f"外部模型调用失败: {response.status_code} {response.text}"
        except requests.exceptions.Timeout:
            return False, "外部模型请求超时，请稍后重试。"
        except Exception as exc:  # noqa: BLE001
            return False, f"外部模型调用异常: {exc}"

    def stream_response(self, model: str, messages: list, timeout: int = 240):
        if not self.api_key:
            return False, "未配置 API Key，无法调用外部模型。"

        url = f"{self.base_url}/chat/completions"
        payload = {
            "model": model,
            "messages": messages,
            "temperature": 0.7,
            "top_p": 0.9,
            "stream": True
        }
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        try:
            response = requests.post(
                url,
                json=payload,
                headers=headers,
                timeout=(10, timeout),
                stream=True,
            )
        except requests.exceptions.Timeout:
            return False, "外部模型流式请求超时，请稍后重试。"
        except Exception as exc:  # noqa: BLE001
            return False, f"外部模型流式请求异常: {exc}"

        if response.status_code != 200:
            text = response.text
            response.close()
            return False, f"外部模型流式调用失败: {response.status_code} {text}"

        def iterator():
            try:
                for raw_line in response.iter_lines(decode_unicode=True):
                    if not raw_line:
                        continue
                    line = raw_line.strip()
                    if not line.startswith("data:"):
                        continue

                    payload_str = line[5:].strip()
                    if not payload_str:
                        continue
                    if payload_str == "[DONE]":
                        break

                    try:
                        data = json.loads(payload_str)
                    except json.JSONDecodeError:
                        continue

                    if data.get("error"):
                        err = data["error"]
                        message = err.get("message") if isinstance(err, dict) else str(err)
                        yield {"type": "error", "message": message or "外部模型流式返回错误"}
                        break

                    choices = data.get("choices") or []
                    if not choices:
                        continue

                    delta = choices[0].get("delta") or {}
                    reasoning = delta.get("reasoning_content") or delta.get("reasoning") or ""
                    content = delta.get("content") or ""

                    if isinstance(reasoning, str) and reasoning:
                        yield {"type": "reasoning", "delta": reasoning}
                    if isinstance(content, str) and content:
                        yield {"type": "content", "delta": content}
            except requests.exceptions.Timeout:
                yield {"type": "error", "message": "外部模型流式读取超时，请稍后重试。"}
            except Exception as exc:  # noqa: BLE001
                yield {"type": "error", "message": f"外部模型流式读取异常: {exc}"}
            finally:
                response.close()

        return True, iterator()

    def check_health(self):
        if not self.api_key:
            return False, "API Key 未配置"

        url = f"{self.base_url}/models"
        headers = {"Authorization": f"Bearer {self.api_key}"}

        try:
            response = requests.get(url, headers=headers, timeout=8)
            if response.status_code == 200:
                return True, "ok"
            return False, f"health check failed: {response.status_code}"
        except requests.exceptions.Timeout:
            return False, "health check timeout"
        except Exception as exc:  # noqa: BLE001
            return False, f"health check exception: {exc}"

    @staticmethod
    def _extract_content(data: dict) -> str:
        choices = data.get("choices") or []
        if not choices:
            return ""

        message = choices[0].get("message") or {}
        content = message.get("content")

        if isinstance(content, str):
            return content.strip()

        if isinstance(content, list):
            parts = []
            for item in content:
                if isinstance(item, str):
                    parts.append(item)
                    continue
                if not isinstance(item, dict):
                    continue
                text = item.get("text") or item.get("content")
                if isinstance(text, str):
                    parts.append(text)
            return "\n".join(part.strip() for part in parts if part and part.strip())

        return ""
