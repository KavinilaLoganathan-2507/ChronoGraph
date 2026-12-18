import json
from typing import List, Optional

import httpx

from app.core.config import Settings
from app.core.logging import get_logger
from app.extraction.schemas import ExtractionBundle
from app.ingestion.cleaner import TextChunk

logger = get_logger(__name__)

_EXTRACTION_SYSTEM_PROMPT = (
    "You are an enterprise forensic information extractor. "
    "Extract ONLY facts explicitly stated in the text. Return strict JSON matching: "
    "{source_document, entities: [{name, entity_type, description, source_document, confidence}], "
    "relationships: [{source_name, source_type, target_name, target_type, rel_type, role, valid_from, valid_to, event_time, source_document, evidence_passage, confidence}], "
    "events: [{title, event_type, description, event_time, participant_names, target_name, source_document, evidence_passage, confidence}]}. "
    "Allowed entity_type: Employee, Department, Project, Organization, System, Location. "
    "Allowed rel_type: WORKS_IN, ASSIGNED_TO, MANAGES, MEMBER_OF, PARTICIPATED_IN, TRANSFERRED_TO, CONNECTED_TO, LOCATED_IN. "
    "Use ISO 8601 UTC dates if explicitly stated, otherwise null. Never invent dates or facts."
)


class LLMExtractionClient:
    """Optional structured-output LLM extractor activated only when LLM_API_KEY is configured."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    @property
    def is_available(self) -> bool:
        return self._settings.is_llm_configured

    def extract_chunk(self, chunk: TextChunk, doc_id: str) -> Optional[ExtractionBundle]:
        """Extract structured JSON from a text chunk via configured OpenAI-compatible endpoint."""
        if not self.is_available:
            return None

        if self._settings.llm_provider.lower() != "openai":
            logger.info(
                "LLM extraction skipped for provider '%s'; deterministic extractor will be used.",
                self._settings.llm_provider,
            )
            return None

        try:
            response = httpx.post(
                "https://api.openai.com/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {self._settings.llm_api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": self._settings.llm_model,
                    "temperature": 0.0,
                    "response_format": {"type": "json_object"},
                    "messages": [
                        {"role": "system", "content": _EXTRACTION_SYSTEM_PROMPT},
                        {
                            "role": "user",
                            "content": f"Document ID: {doc_id}\nText:\n{chunk.text}",
                        },
                    ],
                },
                timeout=30.0,
            )
            response.raise_for_status()
            content = response.json()["choices"][0]["message"]["content"]
            payload = json.loads(content)
            payload["source_document"] = doc_id
            return ExtractionBundle.model_validate(payload)
        except Exception as exc:
            logger.warning(
                "LLM structured extraction failed for chunk %s; falling back to deterministic extractor: %s",
                chunk.chunk_id,
                exc,
            )
            return None

    def extract_chunks(self, chunks: List[TextChunk], doc_id: str) -> Optional[ExtractionBundle]:
        """Extract and combine structured outputs across chunks if LLM is configured."""
        if not self.is_available:
            return None

        combined = ExtractionBundle(source_document=doc_id)
        for chunk in chunks:
            bundle = self.extract_chunk(chunk, doc_id)
            if bundle:
                combined.entities.extend(bundle.entities)
                combined.relationships.extend(bundle.relationships)
                combined.events.extend(bundle.events)

        if not (combined.entities or combined.relationships or combined.events):
            return None
        return combined
