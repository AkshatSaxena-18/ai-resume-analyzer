from resume_analyzer.config import Settings


def test_settings_have_safe_defaults() -> None:
    settings = Settings()

    assert settings.gemini_model == "gemini-3.5-flash-lite"
    assert settings.max_upload_mb == 10
    assert settings.max_pdf_pages == 20

