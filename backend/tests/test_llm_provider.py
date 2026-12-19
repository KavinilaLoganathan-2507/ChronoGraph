from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from pydantic import ValidationError

from app.core.config import Settings
from app.llm.provider import (
    AnthropicProvider,
    DeterministicGroundedProvider,
    GeminiProvider,
    LLMStructuredResponse,
    OpenAIProvider,
    build_llm_provider,
)
from app.retrieval.graphrag_engine import GraphRAGEngine
from app.services.document_store import DocumentStore
from app.services.investigation_store import InvestigationStore
from app.temporal.reasoning_service import TemporalReasoningService
from tests.test_graphrag_engine import FullInMemoryRepository


def test_llm_structured_response_validation() -> None:
    valid = LLMStructuredResponse(
        answer="Employee A worked in Finance in February 2026.",
        cited_evidence_ids=["rel_1"],
        confidence=0.95,
    )
    assert valid.confidence == 0.95

    with pytest.raises(ValidationError):
        LLMStructuredResponse(answer="", confidence=1.5)


def test_provider_factory_selects_configured_provider() -> None:
    assert isinstance(
        build_llm_provider(Settings(LLM_API_KEY="")),
        DeterministicGroundedProvider,
    )
    assert isinstance(
        build_llm_provider(Settings(LLM_PROVIDER="openai", LLM_API_KEY="sk-test-123")),
        OpenAIProvider,
    )
    assert isinstance(
        build_llm_provider(Settings(LLM_PROVIDER="anthropic", LLM_API_KEY="ak-test-123")),
        AnthropicProvider,
    )
    assert isinstance(
        build_llm_provider(Settings(LLM_PROVIDER="gemini", LLM_API_KEY="gk-test-123")),
        GeminiProvider,
    )


def test_openai_provider_and_citation_sanitization(tmp_path: Path) -> None:
    repo = FullInMemoryRepository()
    reasoning = TemporalReasoningService(repo)  # type: ignore[arg-type]
    doc_store = DocumentStore(tmp_path / "u", tmp_path / "p" / "docs.json")
    inv_store = InvestigationStore(tmp_path / "p" / "invs.json")
    settings = Settings(LLM_PROVIDER="openai", LLM_API_KEY="sk-mock-key", LLM_MODEL="gpt-4o-mini")
    engine = GraphRAGEngine(
        repository=repo,  # type: ignore[arg-type]
        reasoning_service=reasoning,
        document_store=doc_store,
        investigation_store=inv_store,
        settings=settings,
    )

    mock_http_resp = MagicMock()
    mock_http_resp.raise_for_status.return_value = None
    mock_http_resp.json.return_value = {
        "choices": [
            {
                "message": {
                    "content": (
                        '{"answer": "In February 2026, Employee A worked in Finance Department.", '
                        '"cited_evidence_ids": ["rel_emp01_works_finance_jan", "hallucinated_id"], '
                        '"confidence": 0.96, "limitations": [], "follow_up_questions": []}'
                    )
                }
            }
        ]
    }

    with patch("app.llm.provider.httpx.post", return_value=mock_http_resp):
        result = engine.run_investigation("Which department did Employee A belong to in February?")

    assert result.status == "completed"
    assert result.answer_mode == "llm"
    assert result.llm_provider == "openai"
    assert "Finance Department" in result.answer
    assert any("Removed unverified citation IDs" in lim for lim in result.limitations)


def test_llm_error_falls_back_gracefully_to_deterministic(tmp_path: Path) -> None:
    repo = FullInMemoryRepository()
    reasoning = TemporalReasoningService(repo)  # type: ignore[arg-type]
    doc_store = DocumentStore(tmp_path / "u", tmp_path / "p" / "docs.json")
    inv_store = InvestigationStore(tmp_path / "p" / "invs.json")
    settings = Settings(LLM_PROVIDER="openai", LLM_API_KEY="sk-mock-key")
    engine = GraphRAGEngine(
        repository=repo,  # type: ignore[arg-type]
        reasoning_service=reasoning,
        document_store=doc_store,
        investigation_store=inv_store,
        settings=settings,
    )

    with patch("app.llm.provider.httpx.post", side_effect=RuntimeError("Upstream timeout")):
        result = engine.run_investigation("Which department did Employee A belong to in February?")

    assert result.status == "completed"
    assert result.answer_mode == "deterministic_grounded"
    assert "Finance Department" in result.answer
    assert any("fell back to deterministic" in lim for lim in result.limitations)
