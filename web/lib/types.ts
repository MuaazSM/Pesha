// API shapes. These mirror the specification's App. D and the server's app/models.py exactly.

export type SearchState = "ok" | "low" | "degraded" | "loading" | "empty";
export type NoticeKey = "MSG_LOW" | "MSG_DEGRADED" | "MSG_LOADING" | "MSG_EMPTY";
export type BannerKey = "MSG_UNMEASURED";
export type EmbedSource = "local" | "api" | "cache" | "none";

export interface SearchRequest {
  q: string;
  compare: boolean;
}

export interface ConfirmRequest {
  q: string;
  code: string;
}

export interface QueryInfo {
  raw: string;
  normalized: string;
  script: string;
}

export interface Score {
  dense: number | null;
  rrf: number | null;
}

export interface OccupationHit {
  code: string;
  title: string;
  dense: number | null;
  has_description: boolean;
  /** Always sent by /api/search; optional here because the Browse page builds hits without it. */
  is_catchall?: boolean;
  /** The e-Shram job role and sector listed for this code (lowest S.No), or null when e-Shram lists none. */
  eshram?: { job_role: string; sector: string } | null;
}

export type EvidenceView = "title" | "desc" | "family" | "hi" | "keyword";

/** Which stored text matched (A5): the first 90 characters of the best row, or the matched occupation title. */
export interface Evidence {
  view: EvidenceView;
  text: string;
}

/**
 * The family's e-Shram-listed occupation closest to the query, among all its occupations (not only those shown):
 * highest occupation dense score; without dense scores (degraded, loading), the lowest listed code.
 * `title` is the NCO-2015 title, `job_role` and `sector` as published in e-Shram.
 */
export interface EshramBest {
  code: string;
  title: string;
  job_role: string;
  sector: string;
  dense: number | null;
}

export interface FamilyResult {
  rank: number;
  family_code: string;
  family_title: string;
  division_code: string;
  division_title: string;
  score: Score;
  dense_rank: number | null;
  bm25_rank: number | null;
  occupations: OccupationHit[];
  n_occupations: number;
  is_catchall: boolean;
  evidence: Evidence;
  /** Null when no occupation of the family is on the e-Shram list. */
  eshram_best: EshramBest | null;
}

export interface Timing {
  embed: number;
  search: number;
  total: number;
}

export interface SearchResponse {
  query: QueryInfo;
  state: SearchState;
  notice: NoticeKey | null;
  banners: BannerKey[];
  embed_source: EmbedSource;
  results: FamilyResult[];
  keyword_results: FamilyResult[] | null;
  timing_ms: Timing;
}

/** One qualification pack as published; `nsqf_level` is absent when the source left it blank. */
export interface QualificationPack {
  qp_nos_reference: string;
  qp_nos_name: string;
  nsqf_level?: string;
}

/** GET /api/occupation/{code}: the occupation record (App. A) plus its family's description. */
export interface OccupationRecord {
  code: string;
  title: string;
  nco2004: string;
  division_code: string;
  division_title: string;
  group_code: string;
  group_title: string;
  family_code: string;
  family_title: string;
  description: string;
  qp: QualificationPack[];
  is_catchall: boolean;
  family_description: string;
}

/** One related family (GET /api/related/{family_code}), nearest first. */
export interface RelatedFamily {
  family_code: string;
  family_title: string;
  division_title: string;
  n_occupations: number;
  score: number;
}

export interface RelatedResponse {
  family_code: string;
  related: RelatedFamily[];
}

export interface HealthResponse {
  status: string;
  embed_backend: string;
  api_key_present: boolean;
  version: string;
  cache_entries: number;
  index: { rows: number; occupations: number; families: number };
  calibrated: boolean;
  example_query: string;
}

export interface ApiErrorBody {
  error: { code: "bad_request" | "not_found" | "rate_limited" | "internal" | string; message: string };
}

/** GET /api/eval: reports/eval.json as written by evalkit/report.py. */
export interface Proportion {
  hits: number;
  n: number;
  rate: number;
  wilson: [number, number];
}

export interface HitMetrics {
  n: number;
  hit1: Proportion;
  hit5: Proportion;
}

export type SystemKey = "bm25" | "dense" | "full";

export interface EvalSetRun {
  status: "run";
  n: number;
  systems: Record<SystemKey, HitMetrics>;
  /** S2 only: per-language metrics, in the report's order. */
  by_language?: Record<string, Record<SystemKey, HitMetrics>>;
  note?: string;
}

export interface EvalSetNotRun {
  status: "not run";
  reason: string;
}

/** The report's own labels (evalkit/report.py), shown as written in reports/eval.md. */
export interface EvalLabels {
  systems: Record<SystemKey, string>;
  hit1: string;
  hit5: string;
  ci: string;
  /** Language code to English name (S2 report). */
  languages?: Record<string, string>;
}

export interface EvalReport {
  t_low: number;
  calibrated: boolean;
  sets: Record<string, EvalSetRun | EvalSetNotRun>;
  labels?: EvalLabels;
}
