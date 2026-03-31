export type RuleStatus = "hit" | "not_hit" | "insufficient_data" | "error" | "skipped";

export type RuleEvidenceItem = {
  field: string;
  value: unknown;
  missing: boolean;
};

export type RuleResult = {
  rule_id: string;
  rule_name: string;
  rule_version: string;
  status: RuleStatus;
  severity: "high" | "medium" | "low" | string;
  confidence: number;
  category: string;
  title: string;
  summary: string;
  rationale: string;
  evidence: RuleEvidenceItem[];
  advice_ids: string[];
  report_slots: string[];
  missing_fields: string[];
};

export type InputSummary = {
  document_count: number;
  document_types: string[];
  material_completeness_score: number | null;
  material_flags: string[];
  detected_product_types: string[];
};

export type RuleExecutionSummary = {
  total_rules_loaded: number;
  total_rules_executed: number;
  hit_count: number;
  not_hit_count: number;
  insufficient_data_count: number;
  error_count: number;
  high_risk_hit_count: number;
  medium_risk_hit_count: number;
  low_risk_hit_count: number;
};

export type RecommendedAction = {
  advice_id: string;
  title: string;
  description: string;
  urgency: "high" | "medium" | "low" | string;
  source_rule_ids: string[];
};

export type EvidenceIndexItem = {
  rule_id: string;
  evidence_field: string;
  value: unknown;
  doc_name: string | null;
  page: number | null;
  snippet: string | null;
  formula: string | null;
  inputs: string[];
  derived_explanation: string | null;
};

export type ReportViews = {
  executive_summary: Record<string, unknown>;
  risk_summary: Record<string, number>;
  top_3_risks: Array<{
    rule_id: string;
    title: string;
    severity: string;
    confidence: number;
    summary: string;
    category: string;
  }>;
  universal_review: Record<string, unknown>;
  product_special_review: Record<string, unknown>;
  mis_selling_review: Record<string, unknown>;
  action_suggestions: RecommendedAction[];
  evidence_index: EvidenceIndexItem[];
};

export type ReportOutput = {
  meta: {
    case_id: string;
    generated_at: string;
    schema_version: string;
  };
  input_summary: InputSummary;
  rule_execution_summary: RuleExecutionSummary;
  rule_results: RuleResult[];
  aggregations: {
    risk_dimensions: Record<string, number>;
    by_product_module: Record<string, { rule_count: number; rule_ids: string[] }>;
    top_risks: Array<{
      rule_id: string;
      title: string;
      severity: string;
      confidence: number;
      summary: string;
      category: string;
    }>;
    mis_selling_findings: RuleResult[];
    recommended_actions: RecommendedAction[];
  };
  report_views: ReportViews;
  debug: {
    trace?: string[];
    derived_features_meta?: {
      missing_fields?: string[];
    };
    pipeline_status?: string;
    execution_id?: string;
  };
};

export type InputDocument = {
  document_id: string;
  filename: string;
  mime_type: string;
  content_text?: string;
  local_path?: string;
  source_kind?: "upload" | "ocr" | "chat" | "manual";
};

export type RunFullGraphPayload = {
  case_id: string;
  user_id?: string;
  documents: InputDocument[];
};

export type RunFullGraphResponse = {
  case_id: string;
  status: string;
  report: ReportOutput;
  execution_id?: string | null;
  thread_id?: string | null;
  extraction_mode?: string | null;
  debug_trace: string[];
};

export type CaseSnapshotResponse = {
  case_id: string;
  status: string;
  data: Record<string, unknown>;
};

export type ExecutionSnapshotResponse = {
  execution_id: string;
  thread_id: string;
  case_id: string;
  mode: string;
  status: string;
  state: Record<string, unknown>;
  created_at: string;
  updated_at: string;
};

export type GenerateReportPayload = {
  case_id: string;
  normalized_input?: Record<string, unknown>;
  derived_features?: Record<string, unknown>;
  rule_results?: RuleResult[];
  classified_documents?: Array<Record<string, unknown>>;
};

export type GenerateReportResponse = {
  case_id: string;
  report: ReportOutput;
};

export type UploadDocumentsPayload = {
  case_id: string;
  user_id?: string;
  documents: InputDocument[];
};

export type UploadDocumentsResponse = {
  case_id: string;
  documents_count: number;
  document_catalog: Array<{
    document_id: string;
    filename: string;
    mime_type: string;
    text_preview: string;
    source_kind: string;
  }>;
};

export type DemoCaseMeta = {
  case_key: string;
  title: string;
  insurance_line: string;
  description: string;
  fixture_file: string;
  expected_rule_ids: string[];
};

export type ListDemoCasesResponse = {
  items: DemoCaseMeta[];
};

export type RunDemoCasePayload = {
  case_key: string;
};

export type RunDemoCaseResponse = {
  case_key: string;
  case_id: string;
  status: string;
  report: ReportOutput;
  expected_rule_ids: string[];
};
