/** Wire types for the existing three-class API. Emotion migration is separate. */
export type Sentiment = "positive" | "negative" | "neutral";
export const MODEL_TIERS = [
  { id: "basic", name: "Basic" },
  { id: "pro", name: "Pro" },
  { id: "vip", name: "VIP" },
] as const;
export type ModelTier = (typeof MODEL_TIERS)[number]["id"];
export type BulkMode = "manual" | "auto" | "router";
export interface Project {
  id: number;
  uuid: string;
  name: string;
  description: string;
  api_key: string;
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
export interface MonthlyDatum {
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
  id: string;
  text: string;
  sentiment: Sentiment;
  sentiment_corrected?: Sentiment | null;
  confidence: number;
  timestamp: string;
  model_version: string;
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
  accuracy: number | null;
  f1: number | null;
  precision: number | null;
  latency: number | null;
}
export interface RegisteredModel {
  name: string;
  version: string;
  current_stage: string;
  creation_timestamp?: number;
  run_id?: string;
  tier_label: string;
  metrics: ModelMetrics;
}
export interface TierPrediction {
  sentiment: Sentiment | "error";
  confidence: number;
  version?: string;
}
export interface PredictionResult {
  sentiment: Sentiment;
  confidence: number;
  sentiment_source?: "derived_from_emotion";
  sentiment_projection?: "mixed" | "positive_emotion" | "negative_emotion" | "no_polar_emotion";
  emotion_labels?: string[];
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
  };
}
export interface CsvRow {
  id: number;
  text: string;
  sentiment: Sentiment;
  tier: ModelTier;
  emotion_labels?: string[];
  status?: "ok" | "degraded";
  routing?: {attempted_tiers: ModelTier[]; final_tier: ModelTier; router_version?: string};
  escalations: number;
  time: string;
}
export interface CsvAnalysisResult {
  summary: Record<Sentiment, number>;
  results: CsvRow[];
  total: number;
  processed: number;
  tier_distribution: Record<string, number>;
  escalations_total: number;
  escalation_rate: number;
  apply_mode: string;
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
  id: number;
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
  conf?: { data_source?: string };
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
