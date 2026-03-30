from __future__ import annotations


def _contains_c1_controls(text: str) -> bool:
    """Detect C1 control characters (U+0080~U+009F), typical mojibake signal."""
    return any(0x80 <= ord(ch) <= 0x9F for ch in text)


def _count_cjk(text: str) -> int:
    return sum(1 for ch in text if 0x4E00 <= ord(ch) <= 0x9FFF)


def repair_mojibake_text(text: str | None) -> str:
    """
    Repair common mojibake pattern:
    UTF-8 bytes were decoded as latin1/cp1252 before入库.
    """
    if not text:
        return text or ""

    if "\ufffd" in text:
        return text

    try:
        repaired = text.encode("latin1").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return text

    if repaired == text:
        return text

    before_cjk = _count_cjk(text)
    after_cjk = _count_cjk(repaired)

    # Accept repair when Chinese readability clearly improves.
    if after_cjk >= before_cjk + 2:
        return repaired

    # Or accept if original contains C1 controls but repaired removes them.
    if _contains_c1_controls(text) and not _contains_c1_controls(repaired):
        return repaired

    return text
