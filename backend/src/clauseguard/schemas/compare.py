"""Pydantic schemas for Document Comparison API."""

from __future__ import annotations

import uuid
from typing import Any

from pydantic import BaseModel, Field


class CreateComparisonRequest(BaseModel):
    doc_a_id: uuid.UUID
    doc_b_id: uuid.UUID


class ComparisonCounts(BaseModel):
    unchanged: int = 0
    modified: int = 0
    added: int = 0
    removed: int = 0
    moved: int = 0
    retitled: int = 0
    material_changes: int = 0


class ComparisonSummaryItem(BaseModel):
    id: uuid.UUID
    doc_a_id: uuid.UUID
    doc_b_id: uuid.UUID
    doc_a_name: str
    doc_b_name: str
    status: str
    counts: ComparisonCounts
    too_different: bool
    algorithm_version: str
    created_at: str


class PaginatedComparisonsResponse(BaseModel):
    items: list[ComparisonSummaryItem]
    total: int
    limit: int
    offset: int


class ComparisonDetailResponse(BaseModel):
    id: uuid.UUID
    doc_a_id: uuid.UUID
    doc_b_id: uuid.UUID
    doc_a_name: str
    doc_b_name: str
    status: str
    result: dict[str, Any]
    summary: dict[str, Any] | None = None
    algorithm_version: str
    created_at: str


class ExplainSummaryRequest(BaseModel):
    consent_granted: bool = False
    preferred_provider: str | None = None


class ExplainSummaryResponse(BaseModel):
    summary: str
    citations: list[dict[str, Any]] = Field(default_factory=list)
    verified: bool = True
    verification_note: str | None = None
    requires_consent: bool = False
    provider: str = "none"
    error_reason: str | None = None
