import json
from abc import ABC, abstractmethod
from typing import Any, Dict, List

import httpx
from pydantic import BaseModel, Field

from app.core.config import Settings
from app.core.logging import get_logger
from app.llm.prompts import INVESTIGATION_SYSTEM_PROMPT, build_investigation_user_prompt

logger = get_logger(__name__)


class LLMStructuredResponse(BaseModel):
    """Validated JSON schema required from every LLM or deterministic answer provider."""

    answer: str = Field(..., min_length=1)
    cited_evidence_ids: List[str] = Field(default_factory=list)
    confidence: float = Field(default=0.85, ge=0.0, le=1.0)
    limitations: List[str] = Field(default_factory=list)
    follow_up_questions: List[str] = Field(default_factory=list)


class LLMProviderError(RuntimeError):
    """Raised when an external LLM provider fails or returns invalid structured output."""


class BaseLLMProvider(ABC):
    """Abstract base class for ChronoGraph answer generation providers."""

    provider_name: str
    model_name: str

    @abstractmethod
    def generate_grounded_answer(
        self,
        question: str,
        context: Dict[str, Any],
    ) -> LLMStructuredResponse:
        """Generate an evidence-grounded response validated against LLMStructuredResponse."""


class OpenAIProvider(BaseLLMProvider):
    """OpenAI Chat Completions provider using strict JSON output mode."""

    def __init__(self, api_key: str, model: str) -> None:
        self.provider_name = "openai"
        self.model_name = model
        self._api_key = api_key

    def generate_grounded_answer(
        self,
        question: str,
        context: Dict[str, Any],
    ) -> LLMStructuredResponse:
        user_prompt = build_investigation_user_prompt(question, context)
        try:
            response = httpx.post(
                "https://api.openai.com/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {self._api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": self.model_name,
                    "temperature": 0.0,
                    "response_format": {"type": "json_object"},
                    "messages": [
                        {"role": "system", "content": INVESTIGATION_SYSTEM_PROMPT},
                        {"role": "user", "content": user_prompt},
                    ],
                },
                timeout=30.0,
            )
            response.raise_for_status()
            raw_content = response.json()["choices"][0]["message"]["content"]
            return LLMStructuredResponse.model_validate(json.loads(raw_content))
        except Exception as exc:
            raise LLMProviderError(f"OpenAI request failed: {exc}") from exc


class AnthropicProvider(BaseLLMProvider):
    """Anthropic Messages API provider."""

    def __init__(self, api_key: str, model: str) -> None:
        self.provider_name = "anthropic"
        self.model_name = model
        self._api_key = api_key

    def generate_grounded_answer(
        self,
        question: str,
        context: Dict[str, Any],
    ) -> LLMStructuredResponse:
        user_prompt = build_investigation_user_prompt(question, context)
        try:
            response = httpx.post(
                "https://api.anthropic.com/v1/messages",
                headers={
                    "x-api-key": self._api_key,
                    "anthropic-version": "2023-06-01",
                    "Content-Type": "application/json",
                },
                json={
                    "model": self.model_name,
                    "max_tokens": 1200,
                    "temperature": 0.0,
                    "system": INVESTIGATION_SYSTEM_PROMPT,
                    "messages": [{"role": "user", "content": user_prompt}],
                },
                timeout=30.0,
            )
            response.raise_for_status()
            raw_text = response.json()["content"][0]["text"]
            return LLMStructuredResponse.model_validate(json.loads(raw_text))
        except Exception as exc:
            raise LLMProviderError(f"Anthropic request failed: {exc}") from exc


class GeminiProvider(BaseLLMProvider):
    """Google Gemini Generative Language API provider with JSON output."""

    def __init__(self, api_key: str, model: str) -> None:
        self.provider_name = "gemini"
        self.model_name = model
        self._api_key = api_key

    def generate_grounded_answer(
        self,
        question: str,
        context: Dict[str, Any],
    ) -> LLMStructuredResponse:
        user_prompt = build_investigation_user_prompt(question, context)
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model_name}:generateContent"
        )
        try:
            response = httpx.post(
                url,
                headers={
                    "x-goog-api-key": self._api_key,
                    "Content-Type": "application/json",
                },
                json={
                    "systemInstruction": {"parts": [{"text": INVESTIGATION_SYSTEM_PROMPT}]},
                    "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
                    "generationConfig": {
                        "temperature": 0.0,
                        "responseMimeType": "application/json",
                    },
                },
                timeout=30.0,
            )
            response.raise_for_status()
            raw_text = response.json()["candidates"][0]["content"]["parts"][0]["text"]
            return LLMStructuredResponse.model_validate(json.loads(raw_text))
        except Exception as exc:
            raise LLMProviderError(f"Gemini request failed: {exc}") from exc


class DeterministicGroundedProvider(BaseLLMProvider):
    """Zero-hallucination deterministic answer synthesizer from retrieved graph evidence."""

    def __init__(self, model: str = "deterministic-graphrag-v1") -> None:
        self.provider_name = "deterministic"
        self.model_name = model

    def generate_grounded_answer(
        self,
        _question: str,
        context: Dict[str, Any],
    ) -> LLMStructuredResponse:
        relationships: List[Dict[str, Any]] = context.get("relationships", [])
        events: List[Dict[str, Any]] = context.get("events", [])
        changes: List[Dict[str, Any]] = context.get("changes", [])
        evidence: List[Dict[str, Any]] = context.get("evidence", [])
        comparison_summary: str = context.get("comparison_summary", "")
        entity_names: List[str] = [e["name"] for e in context.get("entities", [])]

        if not relationships and not events and not evidence:
            return LLMStructuredResponse(
                answer=(
                    "Insufficient evidence in the Temporal Knowledge Graph to answer this question. "
                    "No matching relationships, events, or supporting document passages were found."
                ),
                cited_evidence_ids=[],
                confidence=0.0,
                limitations=[
                    "No matching graph facts or document passages were retrieved for the specified entities or time period."
                ],
                follow_up_questions=[
                    "Which specific employee, department, or project would you like to investigate?",
                    "Would you like to upload or seed additional enterprise records first?",
                ],
            )

        lines: List[str] = []
        if comparison_summary:
            lines.append(comparison_summary)

        if changes:
            lines.append("Detected historical changes:")
            for ch in changes:
                docs = ", ".join(ch.get("source_documents", [])) or "unknown source"
                lines.append(
                    f"- {ch.get('change_kind')}: {ch.get('target_name')} "
                    f"(before={ch.get('before_role') or 'N/A'}, after={ch.get('after_role') or 'N/A'}, "
                    f"effective_from={ch.get('effective_from') or 'N/A'}, sources={docs})"
                )

        if relationships and not comparison_summary:
            lines.append("Retrieved temporal relationships:")
            for rel in relationships[:10]:
                window = f"{rel.get('valid_from') or 'unknown'} to {rel.get('valid_to') or 'present'}"
                role_txt = f" as {rel.get('role')}" if rel.get("role") else ""
                lines.append(
                    f"- {rel.get('source_name')} [{rel.get('rel_type')}] {rel.get('target_name')}{role_txt} "
                    f"(valid: {window}; source: {rel.get('source_document') or 'N/A'})"
                )

        if events:
            lines.append("Supporting chronological events:")
            for evt in events[:8]:
                lines.append(
                    f"- {evt.get('event_time')}: {evt.get('title')} — {evt.get('description')} "
                    f"(source: {evt.get('source_document') or 'N/A'})"
                )

        if not lines and evidence:
            lines.append("Supporting passages retrieved:")
            for item in evidence[:5]:
                lines.append(
                    f"- [{item.get('source_document') or 'doc'}] {item.get('evidence_passage')}"
                )

        cited_ids = [item["evidence_id"] for item in evidence if item.get("evidence_id")]
        avg_conf = (
            sum(float(item.get("confidence", 0.9)) for item in evidence) / len(evidence)
            if evidence
            else 0.85
        )
        follow_ups = []
        if entity_names:
            primary = entity_names[0]
            follow_ups = [
                f"Show the full chronological timeline for {primary}.",
                f"Which source documents support {primary}'s role and department records?",
            ]

        return LLMStructuredResponse(
            answer="\n".join(lines),
            cited_evidence_ids=cited_ids[:15],
            confidence=round(min(max(avg_conf, 0.0), 1.0), 2),
            limitations=[
                "Generated using deterministic evidence synthesis (external LLM API key not configured or bypassed)."
            ],
            follow_up_questions=follow_ups,
        )


def build_llm_provider(settings: Settings, prefer_llm: bool = True) -> BaseLLMProvider:
    """Instantiate configured LLM provider, or DeterministicGroundedProvider if unconfigured."""
    if not prefer_llm or not settings.is_llm_configured:
        return DeterministicGroundedProvider()

    provider = settings.llm_provider.strip().lower()
    if provider == "openai":
        return OpenAIProvider(api_key=settings.llm_api_key, model=settings.llm_model)
    if provider == "anthropic":
        return AnthropicProvider(api_key=settings.llm_api_key, model=settings.llm_model)
    if provider == "gemini":
        return GeminiProvider(api_key=settings.llm_api_key, model=settings.llm_model)

    logger.warning(
        "Unsupported LLM_PROVIDER '%s'; falling back to deterministic grounded synthesis.",
        settings.llm_provider,
    )
    return DeterministicGroundedProvider()
