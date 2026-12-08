/**
 * Data contracts shared with the backend (CLAUDE.md section 9).
 * Mirrors backend/app/schemas. Change both sides together, on purpose.
 */

export type UUID = string;
/** ISO 8601 timestamp, as serialised by the API. */
export type ISODateTime = string;

export type MimeType =
  "application/pdf" | "application/vnd.openxmlformats-officedocument.wordprocessingml.document";
export type Language = "en" | "sw" | "mixed";
export type DocumentStatus = "uploaded" | "extracted" | "failed";
/** Why it was uploaded, fixed at upload: to be checked, or straight into the thesis library. */
export type DocumentPurpose = "check" | "library";
export type SectionKind =
  "title_page" | "toc" | "abstract" | "body" | "references" | "appendix" | "other";
export type SourceType =
  "repository" | "openalex" | "crossref" | "core" | "semantic_scholar" | "web";
export type MatchType = "exact" | "paraphrase" | "translation";
export type Verdict =
  "plagiarism" | "common_academic_phrase" | "properly_cited" | "false_match" | "unverified";
export type AnalysisStatus = "queued" | "running" | "completed" | "failed";

export interface Document {
  id: UUID;
  title: string;
  filename: string;
  mime_type: MimeType;
  uploaded_by: UUID;
  institution_id: UUID | null;
  language: Language | null;
  purpose: DocumentPurpose;
  in_repository: boolean; // currently a comparison source (the thesis library)
  category_id: UUID | null; // its thesis-library category while in_repository
  status: DocumentStatus;
  created_at: ISODateTime;
  // Ingestion details (added in Phase 1)
  page_count: number | null;
  ocr_page_count: number;
  error: string | null;
}

export interface Section {
  document_id: UUID;
  kind: SectionKind;
  start_char: number;
  end_char: number;
  excluded: boolean;
}

export interface Chunk {
  id: UUID;
  document_id: UUID;
  index: number;
  text: string;
  start_char: number;
  end_char: number;
  language: Language;
  excluded: boolean;
  exclusion_reason: string | null;
}

export interface Match {
  id: UUID;
  analysis_id: UUID;
  /** Suspect chunk where the passage starts. */
  chunk_id: UUID;
  /** Matched passage in the submitted document's extracted text. */
  start_char: number;
  end_char: number;
  source_type: SourceType;
  source_ref: string;
  source_title: string | null;
  source_text: string;
  match_type: MatchType;
  /** 0..1. Exact: share of the chunk's words in copied runs. Semantic: cosine. */
  similarity: number;
  verdict: Verdict;
  confidence: number | null;
  explanation: string | null;
  excluded_by_user: boolean;
}

export interface Analysis {
  id: UUID;
  document_id: UUID;
  status: AnalysisStatus;
  progress: number;
  stage: string | null;
  config_snapshot: Record<string, unknown>;
  error: string | null;
  created_at: ISODateTime;
  completed_at: ISODateTime | null;
}

export interface SourceSummary {
  source_type: SourceType;
  source_ref: string;
  source_title: string | null;
  matched_words: number;
  percent: number;
}

export interface Report {
  analysis_id: UUID;
  similarity_percent: number;
  total_words: number;
  matched_words: number;
  by_source: SourceSummary[];
  by_type: Partial<Record<MatchType, number>>;
  matches: Match[];
  disclaimer: string;
}

/** PATCH /analyses/{id}/matches/{match_id} (backend/app/schemas/review.py). */
export interface MatchUpdate {
  excluded_by_user: boolean;
}

/** POST /analyses/{id}/exclude-source; `excluded: false` includes the source again. */
export interface SourceExclusion {
  source_type: SourceType;
  source_ref: string;
  excluded?: boolean;
}
