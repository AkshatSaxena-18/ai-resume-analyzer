from resume_analyzer.extraction.text_cleaning import normalize_text


def test_normalize_text_handles_unicode_bullets_and_whitespace() -> None:
    text = "  Experience\r\n•  Python   and  SQL  \n\n"

    assert normalize_text(text) == "Experience\n- Python and SQL"

