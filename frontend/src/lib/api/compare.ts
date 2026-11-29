/**
 * Types for Document Version Comparison ("Compare") Module 7.
 */

export interface ComparisonCounts {
  unchanged: number;
  modified: number;
  added: number;
  removed: number;
  moved: number;
  retitled: number;
  material_changes: number;
}

export interface DiffSegment {
  op: "equal" | "insert" | "delete";
  text: string;
}

export interface AlignedClause {
  clause_a_id: string | null;
  clause_b_id: string | null;
  status: "unchanged" | "modified" | "added" | "removed";
  moved: boolean;
  retitled: boolean;
  rewritten?: boolean;
  similarity: number;
  heading_a: string | null;
  heading_b: string | null;
  type_a: string | null;
  type_b: string | null;
  diff_segments: DiffSegment[];
  material_change_ids: string[];
}

export interface MaterialChange {
  id: string;
  kind: string;
  clause_a: string | null;
  clause_b: string | null;
  old: string;
  new: string;
}

export interface FindingDeltaItem {
  type: string;
  severity: string;
  title?: string;
  clause_ref: string | null;
  explanation: string;
  evidence?: string | null;
  module?: string | null;
  details?: Record<string, unknown>;
}

export interface FindingsDelta {
  resolved: FindingDeltaItem[];
  new: FindingDeltaItem[];
  unchanged: FindingDeltaItem[];
}

export interface ComparisonResult {
  algorithm_version: string;
  too_different: boolean;
  counts: ComparisonCounts;
  aligned_clauses: AlignedClause[];
  material_changes: MaterialChange[];
  findings_delta: FindingsDelta;
}

export interface ComparisonSummaryItem {
  id: string;
  doc_a_id: string;
  doc_b_id: string;
  doc_a_name: string;
  doc_b_name: string;
  status: string;
  counts: ComparisonCounts;
  too_different: boolean;
  algorithm_version: string;
  created_at: string;
}

export interface PaginatedComparisonsResponse {
  items: ComparisonSummaryItem[];
  total: number;
  limit: number;
  offset: number;
}

export interface ComparisonDetailResponse {
  id: string;
  doc_a_id: string;
  doc_b_id: string;
  doc_a_name: string;
  doc_b_name: string;
  status: string;
  result: ComparisonResult;
  summary?: ExplainSummaryResponse | null;
  algorithm_version: string;
  created_at: string;
}

export interface ExplainSummaryRequest {
  consent_granted?: boolean;
  preferred_provider?: string | null;
}

export interface ChangeCitation {
  change_id: string;
  kind: string;
  clause_a?: string | null;
  clause_b?: string | null;
}

export interface ExplainSummaryResponse {
  summary: string;
  citations: ChangeCitation[];
  verified: boolean;
  verification_note?: string | null;
  requires_consent: boolean;
  provider: string;
  error_reason?: string | null;
}
