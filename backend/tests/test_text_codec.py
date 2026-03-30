from app.utils.text_codec import repair_mojibake_text


def test_repair_mojibake_text_from_utf8_latin1_roundtrip():
    original = "我听到了你现在的难受，我们慢慢来。"
    mojibake = original.encode("utf-8").decode("latin1")

    assert repair_mojibake_text(mojibake) == original


def test_repair_mojibake_text_keeps_normal_chinese():
    text = "这是正常中文，不应该被修改。"

    assert repair_mojibake_text(text) == text
