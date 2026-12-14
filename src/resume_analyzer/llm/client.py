"""Typed Gemini adapter with structured-output validation and retries."""

from typing import Any, Protocol, TypeVar

from google import genai
from google.genai import types
from pydantic import BaseModel, ValidationError
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from resume_analyzer.config import Settings
from resume_analyzer.exceptions import ResumeAnalyzerError
from resume_analyzer.models import JobProfile, ResumeProfile

from .prompts import job_prompt, resume_prompt


class LLMIntegrationError(ResumeAnalyzerError):
    """Raised when Gemini cannot return a valid structured analysis."""


class ContentGenerator(Protocol):
    def generate_content(self, *, model: str, contents: str, config: Any) -> Any: ...


ModelT = TypeVar("ModelT", bound=BaseModel)


class GeminiAnalyzer:
    """Application-facing Gemini service.

    The optional ``model_client`` argument exists for deterministic tests and
    keeps the rest of the application independent from the SDK implementation.
    """

    def __init__(
        self,
        settings: Settings,
        *,
        model_client: ContentGenerator | None = None,
    ) -> None:
        self._client: genai.Client | None = None
        if model_client is None:
            if not settings.gemini_api_key:
                raise LLMIntegrationError("GEMINI_API_KEY is not configured.")
            self._client = genai.Client(api_key=settings.gemini_api_key)
            model_client = self._client.models
        self._model_client = model_client
        self._model = settings.gemini_model
        self._max_input_chars = settings.max_llm_input_chars
        self._api_key = settings.gemini_api_key

    def analyze_resume(self, text: str) -> ResumeProfile:
        return self._analyze(text, ResumeProfile, resume_prompt)

    def analyze_job_description(self, text: str) -> JobProfile:
        return self._analyze(text, JobProfile, job_prompt)

    def _analyze(
        self,
        text: str,
        output_model: type[ModelT],
        prompt_builder: Any,
    ) -> ModelT:
        normalized = text.strip()
        if not normalized:
            raise LLMIntegrationError("Cannot analyze empty document text.")
        if len(normalized) > self._max_input_chars:
            raise LLMIntegrationError("Document text exceeds the Gemini input limit.")
        try:
            response = self._request(prompt_builder(normalized), output_model)
            raw_json = getattr(response, "text", None)
            if not isinstance(raw_json, str) or not raw_json.strip():
                raise LLMIntegrationError("Gemini returned an empty response.")
            return output_model.model_validate_json(raw_json)
        except ValidationError as exc:
            raise LLMIntegrationError("Gemini returned data with an invalid structure.") from exc
        except LLMIntegrationError:
            raise
        except Exception as exc:
            message = str(exc).replace(self._api_key, "[redacted]")[:400]
            raise LLMIntegrationError(
                f"Gemini analysis failed after retries ({type(exc).__name__}): {message}"
            ) from exc

    @retry(
        retry=retry_if_exception_type(Exception),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=0.25, min=0.25, max=2),
        reraise=True,
    )
    def _request(self, prompt: str, output_model: type[BaseModel]) -> Any:
        return self._model_client.generate_content(
            model=self._model,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0,
                response_mime_type="application/json",
                response_schema=output_model.model_json_schema(),
            ),
        )

