"""Pydantic request / response schemas for the AI service."""

from typing import Annotated, Any, Dict, List, Literal, Optional, Union

from pydantic import BaseModel, Field, StringConstraints

# Every text below ends up in an LLM prompt, paid per token: without a bound,
# one request within the rate limits could still cost as much as thousands.
# The chat limit leaves room for the context the welcome chat prepends.
MAX_CHAT_MESSAGE = 4_000
MAX_TRANSLATION_TEXT = 5_000
MAX_DOCUMENT_CONTENT = 20_000
LANGUAGE_PATTERN = r"^(?i:fr|en|ar|es)$"

# Dossier data sent by the client is written into the prompt as the dossier
# state: bounded in count and length, like the message itself.
MAX_ITEMS = 50
MAX_LABEL = 200
MAX_FIELD_VALUE = 500
Label = Annotated[str, StringConstraints(max_length=MAX_LABEL)]
Labels = Annotated[List[Label], Field(max_length=MAX_ITEMS)]
LabelMap = Annotated[Dict[Label, Label], Field(max_length=MAX_ITEMS)]
FieldMap = Annotated[
    Dict[Label, Union[Annotated[str, StringConstraints(max_length=MAX_FIELD_VALUE)], int, float, bool, None]],
    Field(max_length=MAX_ITEMS),
]
SkillName = Literal["qa", "checklist", "precheck", "prefill", "refuse"]


# ---------------------------------------------------------------------------
# Chat
# ---------------------------------------------------------------------------


class ChatRequest(BaseModel):
    """Request body for the chat endpoint."""

    message: str = Field(..., min_length=1, max_length=MAX_CHAT_MESSAGE, description="User message")
    conversation_id: Optional[str] = Field(
        None, max_length=64, description="Existing conversation ID (optional)"
    )
    language: str = Field(
        "FR", pattern=LANGUAGE_PATTERN, description="Response language code (FR, EN, AR, ES)"
    )
    chemin_id: Optional[str] = Field(None, max_length=64, description="Active procedure path id")
    pack_slug: Optional[str] = Field(None, max_length=64, description="Pack slug if in workspace")
    provided_documents: Optional[Labels] = Field(
        None, description="Document labels already uploaded"
    )
    piece_statuses: Optional[LabelMap] = Field(
        None, description="Pre-check status per uploaded label: ok|warning|error|unknown"
    )
    skill: Optional[SkillName] = Field(
        None, description="Force skill: qa|checklist|precheck|prefill|refuse (never overrides a refusal)"
    )


class ChatResponse(BaseModel):
    """Response body for the chat endpoint."""

    response: str
    conversation_id: str
    sources: List[str] = []
    skill: Optional[str] = None
    dossier_state: Optional[Dict[str, Any]] = None
    # The stored answer, to rate it with POST /ai/feedback.
    message_id: Optional[str] = None


class FeedbackRequest(BaseModel):
    """A user's rating of one assistant answer."""

    message_id: str = Field(..., min_length=36, max_length=36)
    # 1 = useful, -1 = not useful, 0 = withdraw the rating.
    rating: Literal[1, -1, 0]


# ---------------------------------------------------------------------------
# Translation
# ---------------------------------------------------------------------------


class TranslationRequest(BaseModel):
    """Request body for the translation endpoint."""

    text: str = Field(..., min_length=1, max_length=MAX_TRANSLATION_TEXT, description="Text to translate")
    target_language: str = Field(..., pattern=LANGUAGE_PATTERN, description="Target language code (FR, EN, AR, ES)")
    source_language: str = Field("FR", pattern=LANGUAGE_PATTERN, description="Source language code")


class TranslationResponse(BaseModel):
    """Response body for the translation endpoint."""

    translated_text: str
    source_language: str
    target_language: str


# ---------------------------------------------------------------------------
# Document analysis
# ---------------------------------------------------------------------------


class DocumentAnalysisRequest(BaseModel):
    """Request body for the document analysis endpoint."""

    document_content: str = Field(
        ..., min_length=1, max_length=MAX_DOCUMENT_CONTENT, description="Raw text content of the document"
    )
    document_type: str = Field(
        ..., min_length=1, max_length=100, description="Type of document (e.g. 'titre_sejour')"
    )
    language: str = Field("FR", pattern=LANGUAGE_PATTERN, description="Language of the response")
    pack_slug: Optional[str] = Field(None, max_length=64)
    chemin_id: Optional[str] = Field(None, max_length=64)
    provided_documents: Optional[Labels] = None
    missing_documents: Optional[Labels] = None
    piece_statuses: Optional[LabelMap] = None
    extracted_fields: Optional[FieldMap] = None


class DocumentAnalysisResponse(BaseModel):
    """Response body for the document analysis endpoint."""

    analysis: str
    missing_info: List[str] = []
    recommendations: List[str] = []
    dossier_state: Optional[Dict[str, Any]] = None
    deterministic: bool = False


# ---------------------------------------------------------------------------
# Skills / dossier
# ---------------------------------------------------------------------------


class DossierStateRequest(BaseModel):
    chemin_id: Optional[str] = Field(None, max_length=64)
    pack_slug: Optional[str] = Field(None, max_length=64)
    provided_documents: Optional[Labels] = None
    piece_statuses: Optional[LabelMap] = None
    extracted_fields: Optional[FieldMap] = None
    anomalies: Optional[Labels] = None


class PrefillRequest(BaseModel):
    chemin_id: Optional[str] = Field(None, max_length=64)
    pack_slug: Optional[str] = Field(None, max_length=64)
    extracted_fields: Optional[FieldMap] = None


class SkillRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=MAX_CHAT_MESSAGE)
    skill: Optional[SkillName] = None
    chemin_id: Optional[str] = Field(None, max_length=64)
    pack_slug: Optional[str] = Field(None, max_length=64)
    provided_documents: Optional[Labels] = None
    piece_statuses: Optional[LabelMap] = None
    extracted_fields: Optional[FieldMap] = None
    language: str = Field("FR", pattern=LANGUAGE_PATTERN)


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------


class HealthResponse(BaseModel):
    """Standard health-check response."""

    status: str = "UP"
    service: str = "ai-service"
    version: str = "1.0.0"
