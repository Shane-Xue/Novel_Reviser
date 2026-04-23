def detect_output_language(text: str) -> str:
    cjk_count = sum(1 for char in text if "\u4e00" <= char <= "\u9fff")
    letter_count = sum(1 for char in text if char.isalpha())

    if cjk_count >= 20 or (cjk_count >= 8 and cjk_count >= max(1, letter_count // 4)):
        return "zh"

    return "en"


def output_language_instruction(text: str) -> str:
    language = detect_output_language(text)
    if language == "zh":
        return (
            "The article is written in Chinese. Keep all user-facing review text, "
            "comments, revision advice, and rewritten excerpts in Chinese. "
            "Do not switch to English unless the draft itself does so deliberately. "
            "JSON field names must stay exactly as specified in the schema."
        )

    return (
        "The article is written in English. Keep all user-facing review text, "
        "comments, revision advice, and rewritten excerpts in English. "
        "JSON field names must stay exactly as specified in the schema."
    )
