"""Validated API and model-output schemas."""
from enum import Enum
from pydantic import BaseModel, Field, HttpUrl, field_validator


class EvidenceStatus(str, Enum):
    supported = "supported"
    partially_supported = "partially_supported"
    conflicting_evidence = "conflicting_evidence"
    insufficient_evidence = "insufficient_evidence"


class EvidenceRelation(str, Enum):
    supports = "supports"
    contradicts = "contradicts"


class EvidenceQuote(BaseModel):
    source_id: str
    relation: EvidenceRelation
    quote: str = Field(min_length=12, max_length=700)


class Finding(BaseModel):
    claim: str = Field(min_length=8, max_length=280)
    status: EvidenceStatus
    explanation: str = Field(min_length=10, max_length=900)
    supporting_source_ids: list[str] = Field(default_factory=list)
    conflicting_source_ids: list[str] = Field(default_factory=list)
    evidence_quotes: list[EvidenceQuote] = Field(default_factory=list)


class ResearchAnalysis(BaseModel):
    title: str = Field(min_length=4, max_length=180)
    executive_summary: str = Field(min_length=30, max_length=1800)
    findings: list[Finding] = Field(min_length=2, max_length=8)
    limitations: list[str] = Field(default_factory=list, max_length=8)
    follow_up_questions: list[str] = Field(default_factory=list, max_length=5)


class FollowUpCitation(BaseModel):
    source_id: str
    quote: str = Field(min_length=12, max_length=700)


class FollowUpAnalysis(BaseModel):
    answer: str = Field(min_length=10, max_length=1600)
    citations: list[FollowUpCitation] = Field(default_factory=list, max_length=5)
    evidence_note: str = Field(default="", max_length=400)


class ResearchRequest(BaseModel):
    question: str = Field(min_length=12, max_length=500)

    @field_validator("question")
    @classmethod
    def question_must_be_meaningful(cls, value: str) -> str:
        cleaned = " ".join(value.split())
        if len(cleaned) < 12:
            raise ValueError("Please enter a research question with at least 12 characters.")
        return cleaned


class JobRead(BaseModel):
    job_id: str
    status: str
    stage: str
    message: str
    investigation_id: str | None = None
    error: str | None = None


class FollowUpRequest(BaseModel):
    question: str = Field(min_length=5, max_length=500)

    @field_validator("question")
    @classmethod
    def trim_question(cls, value: str) -> str:
        return " ".join(value.split())
