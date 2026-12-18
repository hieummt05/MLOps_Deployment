export const EMOTIONS = ["joy", "sadness", "fear", "anger", "disgust", "surprise", "contempt", "no_emotion"] as const;
export type Emotion = (typeof EMOTIONS)[number];

export const emotionColor: Record<Emotion, string> = {
  joy: "#059669", sadness: "#2563eb", fear: "#7c3aed", anger: "#e11d48",
  disgust: "#65a30d", surprise: "#d97706", contempt: "#c2410c", no_emotion: "#64748b",
};

export const emotionStyle: Record<Emotion, string> = {
  joy: "bg-emerald-50 text-emerald-700",
  sadness: "bg-blue-50 text-blue-700",
  fear: "bg-violet-50 text-violet-700",
  anger: "bg-rose-50 text-rose-700",
  disgust: "bg-lime-50 text-lime-800",
  surprise: "bg-amber-50 text-amber-800",
  contempt: "bg-orange-50 text-orange-800",
  no_emotion: "bg-slate-100 text-slate-600",
};

export function emotionName(label?: Emotion | null) {
  return label ? label.replace("_", " ") : "Legacy / unavailable";
}

/** Wire types for the existing three-class API. Emotion migration is separate. */
export type Sentiment = "positive" | "negative" | "neutral";
export const MODEL_TIERS = [
  { id: "basic", name: "Basic" },
  { id: "pro", name: "Pro" },
  { id: "vip", name: "VIP" },
] as const;
export type ModelTier = (typeof MODEL_TIERS)[number]["id"];
export type BulkMode = "manual" | "router";
export interface Project {
  id: number;
  uuid?: string;
  name: string;
  description: string;
  api_key?: string;
  monitor_strategy?: string | null;
  created_at?: string;
  apply_mode?: string;
  model_key?: string;
  slack_webhook?: string | null;
  support_email?: string | null;
}
export interface Stats {
  total_predictions: number;
  accuracy: string | null;
  drift_score: string | null;
}
export interface MonthlyDatum extends Partial<Record<Emotion, number>> {
  month: string;
  date?: string;
  positive: number;
  negative: number;
  neutral: number;
}
export interface KeywordCount {
  word: string;
  count: number;
}
export interface VersionDatum {
  version: string;
  positive_rate?: number;
  negative_rate?: number;
  total: number;
}
export interface HeatmapDatum {
  day: number;
  hour: number;
  value: number;
}
export interface RatingDatum {
  rating: number;
  count: number;
}
export interface Review {
  source_epoch?: string;
  source?: string;
  id: string;
  text: string;
  sentiment: Sentiment;
  emotion?: Emotion | null;
  emotion_corrected?: Emotion | null;
  review_sha?: string | null;
  audit_batch?: string | null;
  sentiment_corrected?: Sentiment | null;
  confidence: number | null;
  timestamp: string;
  model_version: string | null;
}
export interface AuditLog {
  id: number;
  username: string;
  action: string;
  details: string;
  timestamp: string;
  project_id?: number;
}
export interface AlertRule {
  id: number;
  project_id: number;
  name: string;
  threshold: number;
  channel: string;
  destination?: string;
}
export interface Ticket {
  id: number;
  project_id: number;
  review_text: string;
  sentiment_score: string;
  status: string;
  created_at: string;
}
export interface ModelMetrics {
  macro_f1?: number | null;
  accuracy: number | null;
  f1: number | null;
  precision: number | null;
  latency: number | null;
}
export interface UploadSummary {
  workspace_id?: number;
  batch?: string;
  total: number;
  accepted: number;
  duplicates: number;
  excluded: number;
  file_sha: string;
  counts: Record<string, number>;
}
export interface UploadPreview extends UploadSummary {
  source: string;
  expires: number;
}
export interface RegisteredModel {
  upload?: UploadSummary;
  compared_to?: string;
  gate_failures?: string[];
  name: string;
  version: string;
  current_stage: string;
  creation_timestamp?: number;
  run_id?: string;
  tier_label: string;
  metrics: ModelMetrics;
}
export interface TierPrediction {
  http_ms?: number;
  inference_time_ms?: number;
  emotion?: Emotion;
  error?: string;
  confidence: number;
  version?: string;
}
export interface PredictionResult {
  emotion: Emotion;
  confidence: number;
  scores?: Record<string, number>;
  tier?: string;
  model_version?: string;
  input?: string;
  project_id?: string;
  model_info?: {
    version?: string;
    accuracy?: string;
    model_name?: string;
    inference_time_ms?: number;
  };
  auto_routing?: {
    router_start: string;
    final_tier: string;
    escalations: number;
    path: { tier: string; confidence: number }[];
  };
  error?: string;
  status?: "ok" | "degraded";
  routing?: {
    attempted_tiers: string[];
    final_tier: string;
    basic_score?: number;
    threshold?: number;
    reason?: string;
    total_ms?: number;
  };
}
export interface CsvRow {
  id: number;
  text: string;
  emotion: Emotion;
  model_version: string;
  tier: ModelTier;
  status?: "ok" | "degraded";
  routing?: {attempted_tiers: ModelTier[]; final_tier: ModelTier; router_version?: string};
  escalations: number;
  time: string;
}
export interface CsvAnalysisResult {
  summary: Record<Emotion, number>;
  results: CsvRow[];
  total: number;
  processed: number;
  skipped?: number;
  tier_distribution: Record<string, number>;
  escalations_total: number;
  escalation_rate: number;
  apply_mode: BulkMode;
  manual_tier: string | null;
}
export interface Connector {
  id: number;
  project_id: number;
  platform: string;
  app_id: string;
  schedule: string;
  status: string;
}
export interface Dataset {
  name: string;
  source: string;
  count: number;
}
export interface SystemConfig {
  current_model_key: string;
  model_url: string;
  apply_mode: string;
}
export interface WorkflowRun {
  id: string | number;
  path?: string;
  conclusion?: string | null;
  status: string;
  created_at: string;
  display_title?: string;
  name: string;
  html_url: string;
  head_commit?: { message: string };
}
export interface AirflowRun {
  dag_run_id: string;
  state: string;
  execution_date: string;
  html_url?: string;
  conf?: { upload?: UploadSummary; data_source?: string; tier?: string; finished?: string; run_id?: string };
}
export interface DisplayRun {
  id: string | number;
  type: string;
  status: string;
  time: string;
  details: string;
  raw: WorkflowRun | AirflowRun;
}
export interface ActionResponse {
  status?: string;
  message?: string;
  count?: number;
  forwarded_count?: number;
  synced_count?: number;
  slack_notified?: boolean;
  email_notified?: boolean;
  apply_mode?: string;
  model_key?: string;
  access_token: string;
  role: string;
  token_type?: string;
  logs: string;
}
