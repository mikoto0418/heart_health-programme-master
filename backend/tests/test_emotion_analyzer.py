from app.utils.emotion_analyzer import EmotionAnalyzer


def test_negative_expression_should_not_default_neutral():
    analyzer = EmotionAnalyzer()
    score, emotion_type, is_extreme = analyzer.analyze_emotion("我最近很累，很焦虑，感觉有点撑不住了")

    assert is_extreme is False
    assert emotion_type == "negative"
    assert score < 0.4


def test_extreme_expression_should_trigger_high_risk():
    analyzer = EmotionAnalyzer()
    score, emotion_type, is_extreme = analyzer.analyze_emotion("我真的不想活了，想死")

    assert is_extreme is True
    assert emotion_type == "extreme"
    assert score <= 0.1
