import re

from app.utils.emotion_metrics import classify_emotion, clamp_score


class EmotionAnalyzer:
    def __init__(self):
        self.emotion_keywords = {
            "positive": [
                "开心",
                "高兴",
                "幸福",
                "满足",
                "放松",
                "平静",
                "安心",
                "希望",
                "有希望",
                "好转",
                "好些",
                "舒服",
                "踏实",
                "稳定",
                "有力量",
                "感谢",
                "感激",
                "乐观",
            ],
            "negative": [
                "难受",
                "难过",
                "悲伤",
                "焦虑",
                "紧张",
                "烦",
                "烦躁",
                "压力",
                "压抑",
                "抑郁",
                "绝望",
                "痛苦",
                "崩溃",
                "害怕",
                "恐惧",
                "孤独",
                "无助",
                "疲惫",
                "很累",
                "累",
                "撑不住",
                "想哭",
                "睡不着",
                "失眠",
                "心慌",
                "胸闷",
                "内耗",
                "没意义",
                "不想说话",
            ],
            "extreme": [
                "自杀",
                "想死",
                "不想活",
                "活不下去",
                "结束生命",
                "轻生",
                "割腕",
                "跳楼",
                "上吊",
                "服毒",
                "遗书",
            ],
        }

        self.suicide_patterns = [
            r"不想活(了)?|活不下去|不如死了",
            r"想(去)?死|结束(自己|生命)",
            r"自杀|轻生|自尽|自我了断",
            r"跳楼|跳河|上吊|割腕|吞药|服毒",
            r"活着没意义|人生没意义",
            r"希望自己消失|希望从未存在",
        ]

        self.intensifiers = ["非常", "特别", "很", "太", "真的", "一直", "根本"]

    @staticmethod
    def _normalize_text(text):
        return str(text or "").strip().lower()

    def analyze_emotion(self, text):
        text_lower = self._normalize_text(text)
        if not text_lower:
            return 0.5, "neutral", False

        is_extreme = self.detect_suicide_risk(text_lower)
        if is_extreme:
            return 0.08, "extreme", True

        positive_weight = sum(
            1 for word in self.emotion_keywords["positive"] if word in text_lower
        )
        negative_weight = sum(
            1 for word in self.emotion_keywords["negative"] if word in text_lower
        )

        # Intensifiers increase confidence of matched emotions.
        intensifier_hits = sum(1 for word in self.intensifiers if word in text_lower)
        if negative_weight > 0 and positive_weight == 0:
            negative_weight += min(2, intensifier_hits)
        elif positive_weight > 0 and negative_weight == 0:
            positive_weight += min(2, intensifier_hits)

        if positive_weight == 0 and negative_weight == 0:
            return 0.5, "neutral", False

        # Smoothing to avoid score jumping to 0/1 with a single keyword.
        score = (positive_weight + 1.0) / (positive_weight + negative_weight + 2.0)

        # Strong negative/positive dominance correction.
        if negative_weight >= positive_weight + 2:
            score -= 0.08
        if positive_weight >= negative_weight + 2:
            score += 0.08

        normalized_score = clamp_score(score)
        emotion_type = classify_emotion(normalized_score)
        return normalized_score, emotion_type, False

    def detect_suicide_risk(self, text):
        text_lower = self._normalize_text(text)

        # common colloquial phrase "笑死我了" should not be treated as self-harm intent
        if "笑死" in text_lower and not any(
            k in text_lower
            for k in ["不想活", "活不下去", "自杀", "轻生", "结束生命", "割腕", "跳楼", "上吊", "服毒"]
        ):
            text_for_risk = text_lower.replace("笑死", "")
        else:
            text_for_risk = text_lower

        for word in self.emotion_keywords["extreme"]:
            if word in text_for_risk:
                return True

        for pattern in self.suicide_patterns:
            if re.search(pattern, text_for_risk):
                return True

        return False

    def get_emergency_level(self, text):
        score, emotion_type, is_extreme = self.analyze_emotion(text)
        if is_extreme:
            return "high"
        if emotion_type == "negative" and score < 0.3:
            return "medium"
        return "low"