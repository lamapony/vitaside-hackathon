export type Insight = {
  rank?: number;
  headline: string;
  detail: string;
  evidence_date?: string;
  evidence_quote?: string;
  evidence_parser_confidence?: number;
  low_quality_evidence?: boolean;
  high_confidence_insight?: boolean;
  action?: string;
  why_not_llm?: string;
};

export type Briefing = {
  one_liner?: string;
  top_insights?: Insight[];
  days_analyzed?: number;
  files_scanned?: number;
  data_footprint?: {
    days_analyzed?: number;
    files_scanned?: number;
    overlap_days?: number;
    data_mode?: string;
  };
  vs_generic_llm?: string[];
  vs_llm_note?: string;
  disclaimer?: string;
  manual_context?: UserContextSummary;
  local_narrative?: { narrative?: string; evidence_map?: unknown[] };
};

export type TimelineEntry = {
  date: string;
  signals: string[];
  sleep_quality?: string;
  snippet?: string;
  quality?: number;
  parser_confidence?: number;
  quality_warnings?: string[];
  low_quality_excerpt?: boolean;
  time_of_day?: string;
};

export type Timeline = {
  count: number;
  entries: TimelineEntry[];
  disclaimer?: string;
};

export type AuditEvent = {
  ts?: string;
  event?: string;
  tool?: string;
  scoped?: boolean;
  count?: number;
  files?: string[];
  vault?: string;
};

export type Sidecar = {
  name?: string;
  issuer?: string;
  expires_at?: string;
  expired?: boolean;
  revoked?: boolean;
  allowed_scopes?: { path: string; permissions: string[] }[];
  tools?: string[];
  audit?: { entries?: number; tools_used?: Record<string, number>; recent?: AuditEvent[] };
};

export type ConditionPack = {
  id: string;
  name: string;
  description: string;
};

export type ConditionReport = {
  condition_id: string;
  condition_name: string;
  days_analyzed: number;
  track_items: { id: string; label: string; days_with_signal: number; frequency: number }[];
  metrics: { id: string; value: number | string | null; unit?: string; note?: string }[];
  citations?: { date: string; signal: string; excerpt: string }[];
  doctor_focus?: string[];
  disclaimer?: string;
};

export type Questions = {
  count: number;
  questions: { question: string; evidence?: string; why?: string }[];
  manual_context?: UserContextSummary;
};

export type UserContextProfile = {
  display_name?: string;
  age?: string;
  timezone?: string;
  main_goal?: string;
  doctor_notes?: string;
  source?: "records" | "manual" | string;
};

export type ContextItem = {
  id?: string;
  name?: string;
  title?: string;
  status?: string;
  dose?: string;
  schedule?: string;
  target?: string;
  notes?: string;
  source?: "records" | "manual" | string;
  confidence?: number;
  evidence_date?: string;
  evidence_excerpt?: string;
  mentions?: number;
};

export type ManualLog = {
  id?: string;
  date?: string;
  type?: string;
  text: string;
  severity?: string;
  tags?: string[];
  source?: "records" | "manual" | string;
  confidence?: number;
};

export type UserContext = {
  profile: UserContextProfile;
  conditions: ContextItem[];
  medications: ContextItem[];
  goals: ContextItem[];
  manual_logs: ManualLog[];
  updated_at?: string;
};

export type UserContextSummary = {
  display_name?: string;
  main_goal?: string;
  conditions_count: number;
  medications_count: number;
  goals_count: number;
  manual_logs_count: number;
  recent_logs: ManualLog[];
  updated_at?: string;
};

export type UserContextResponse = {
  context: UserContext;
  summary: UserContextSummary;
};

export type ContextSuggestions = {
  raw: Partial<UserContext> & { profile?: UserContextProfile; stats?: Record<string, unknown> };
  pending: {
    profile?: UserContextProfile;
    conditions: ContextItem[];
    medications: ContextItem[];
    goals: ContextItem[];
    manual_logs: ManualLog[];
    stats?: Record<string, unknown>;
  };
};

export type NextStep = {
  id: string;
  priority: number;
  title: string;
  detail: string;
  action_label: string;
  tab: string;
  kind?: string;
  evidence_date?: string;
  evidence_quote?: string;
};

export type NextStepsResponse = {
  steps: NextStep[];
  context_summary: UserContextSummary;
  pending_suggestions: number;
  days_analyzed: number;
};

export type ActionEvidence = {
  date: string;
  quote: string;
  parser_confidence?: number | null;
  grade: string;
  causal_interpretation: false;
};

export type ActionRecommendation = {
  id: string;
  eligible: boolean;
  headline: string;
  action: string;
  detail: string;
  duration_days: number;
  evidence: ActionEvidence;
  reason: string;
  disclaimer: string;
};

export type ActionCheckIn = {
  date: string;
  status: "done" | "not_today";
  note?: string;
};

export type ActiveActionObservation = {
  id: string;
  source_id: string;
  headline: string;
  action: string;
  detail: string;
  evidence: ActionEvidence;
  started_on: string;
  review_on: string;
  checkins: ActionCheckIn[];
  status: "active" | "review_due";
  day_number: number;
  completed_days: number;
  recorded_days: number;
  today_checkin?: ActionCheckIn | null;
  prompt: string;
};

export type ActionLoopResponse = {
  active?: ActiveActionObservation | null;
  recommendation?: ActionRecommendation | null;
  history_count: number;
  cadence: { check_in: "daily"; review_after_days: number };
  privacy: { storage: "local_only"; cloud_sync: false; path_exposed: false };
  disclaimer: string;
};

export type PilotProof = {
  schema: "vitaside-pilot-proof/1.0";
  participant_id: string;
  pilot: {
    enrolled_on: string;
    ends_on: string;
    completed_within_14_day_window: boolean;
  };
  data: {
    real_local_data: boolean;
    participant_attested_real_data: boolean;
    real_sources: string[];
    raw_health_data_included: false;
  };
  observation: {
    selected: boolean;
    seven_day_elapsed: boolean;
    checkins_recorded: number;
    completed: boolean;
    helpfulness_rating?: number | null;
    completed_within_14_day_window: boolean;
  };
  privacy: {
    local_processing: true;
    cloud_transfer: false;
    raw_health_data_exported: false;
    paths_exported: false;
  };
  safety: {
    evidence_gated: boolean;
    causal_interpretation: false;
    diagnostic_recommendation: false;
    medication_change: false;
  };
  qualification: {
    participant_complete: boolean;
    helpful: boolean;
    reasons: string[];
  };
  generated_at: string;
};

export type PilotResponse = {
  phase:
    | "not_enrolled"
    | "needs_real_data"
    | "needs_observation"
    | "observing"
    | "review_due"
    | "completed"
    | "withdrawn";
  participant?: {
    id: string;
    enrolled_on: string;
    ends_on: string;
    days_remaining: number;
    withdrawn_on?: string | null;
  } | null;
  progress: {
    consent: boolean;
    real_local_data: boolean;
    observation_selected: boolean;
    seven_day_elapsed: boolean;
    checkins_recorded: number;
    helpfulness_recorded: boolean;
  };
  proof_ready: boolean;
  proof?: PilotProof | null;
  target: { participants: number; minimum_helpful: number };
  privacy: {
    storage: "local_only";
    identity_collected: false;
    raw_data_exported: false;
  };
};

export type DataSourceStatus =
  | "connected"
  | "active"
  | "enabled"
  | "available"
  | "demo_fallback"
  | "demo"
  | "sparse"
  | "disabled"
  | "missing"
  | "empty"
  | "default"
  | "explicit_empty"
  | "scope_blocked"
  | "unknown";

export type DataSource = {
  id: string;
  label: string;
  label_ru?: string;
  description?: string;
  privacy?: string;
  status: DataSourceStatus | string;
  provides?: string[];
  consumed_by?: string[];
  setup_steps?: string[];
  setup_steps_ru?: string[];
  stats?: Record<string, unknown>;
  resolved_path?: string | null;
  env?: Record<string, string>;
};

export type DataSourcesSummary = {
  connected_sources: string[];
  needs_setup: string[];
  primary_source?: string;
  optional_enrichment?: string[];
};

export type DataSourcesQuickSetup = {
  demo?: string[];
  real_omi?: string[];
  real_apple?: string[];
};

export type DataSourcesResponse = {
  data_mode?: string;
  summary: DataSourcesSummary;
  sources: DataSource[];
  quick_setup?: DataSourcesQuickSetup;
  supported_signals?: string[];
  sidecar?: string;
  parser_features?: string[];
};

export type AttentionItem = {
  priority?: number;
  headline: string;
  detail: string;
  evidence_date?: string;
  evidence_quote?: string;
  action?: string;
};

export type WeekdayEffect = {
  signal: string;
  weekday: number;
  weekday_name: string;
  weekday_name_ru?: string;
  weekday_freq: number;
  overall_freq: number;
  lift: number;
  occurrences?: number;
  example_dates?: string[];
};

export type PersonalBaselineSignal = {
  mean_freq: number;
  std_freq?: number;
  band_low: number;
  band_high: number;
  p25?: number;
  p75?: number;
  trend?: string;
  sample_windows?: number;
};

export type PersonalBaselines = {
  days_analyzed?: number;
  signals: Record<string, PersonalBaselineSignal>;
};

export type SmartAnalysis = {
  attention_now?: AttentionItem[];
  weekday_effects?: WeekdayEffect[];
  personal_baselines?: PersonalBaselines;
  summary?: {
    baseline_signals?: number;
    weekday_patterns?: number;
    recent_anomalies?: number;
    attention_items?: number;
    wearable_bands_available?: boolean;
  };
};

export type NarrativeEvidence = {
  claim: string;
  source: string;
  date?: string;
  excerpt?: string;
};

export type Narrative = {
  source?: string;
  narrative: string;
  evidence_map?: NarrativeEvidence[];
  locale?: string;
  disclaimer?: string;
};

export type ClinicalTrend = {
  signal?: string;
  label?: string;
  direction?: "up" | "down" | "stable" | string;
  delta_14d?: number;
  delta_90d?: number;
  recent_freq?: number;
  prior_freq?: number;
  period?: string;
  detail?: string;
  recent_14d?: number;
  prior_14d?: number;
  delta?: number;
  unit?: string;
};

export type ClinicalSummary = {
  headline?: string;
  trends?: ClinicalTrend[];
  days_analyzed?: number;
  disclaimer?: string;
};

export type N1Compare = {
  method?: string;
  exposure_signal?: string;
  outcome_signal?: string;
  window_days?: number;
  headline?: string;
  summary?: string;
  interpretation?: string;
  exposure_weeks?: number;
  control_weeks?: number;
  exposure_days?: number;
  control_days?: number;
  exposure_outcome_rate?: number;
  control_outcome_rate?: number;
  lift?: number;
  lift_ratio?: number;
  risk_difference?: number;
  ci_low?: number;
  ci_high?: number;
  ci_95?: { low?: number | null; high?: number | null };
  p_value?: number | null;
  q_value?: number | null;
  confidence?: string;
  example?: { date?: string; excerpt?: string };
  note?: string;
  disclaimer?: string;
};

export const DEMO_SIGNALS = ["stress", "mood_low", "sleep", "symptom_pain"] as const;

export type DemoSignal = (typeof DEMO_SIGNALS)[number];

export function signalLabel(signal: string): string {
  const labels: Record<string, string> = {
    stress: "Stress",
    mood_low: "Low mood",
    sleep: "Sleep signal",
    symptom_pain: "Pain / symptom"
  };
  return labels[signal] ?? signal.replace(/_/g, " ");
}

export type MultiSourceItem = {
  id: string;
  label: string;
  status: string;
  events: number;
  proactive?: boolean;
};

export type MultiSourceResponse = {
  sources: MultiSourceItem[];
  total_events?: number;
  doctor_device_active?: boolean;
  local?: boolean;
  disclaimer?: string;
};

export type FrameGlassesResponse = {
  connected?: boolean;
  captures?: number;
  top_tags?: [string, number][];
  activity_distribution?: Record<string, number>;
  location_distribution?: Record<string, number>;
  recommendation?: string;
  goals_alignment?: string;
  recent?: { timestamp?: string; tags?: string[]; activity?: string; location?: string }[];
  doctor_summary?: Record<string, unknown>;
  local?: boolean;
  disclaimer?: string;
};

export async function getJson<T>(url: string): Promise<T> {
  const response = await fetch(url);
  if (!response.ok) {
    throw new Error(`${response.status} ${response.statusText}`);
  }
  const data = await response.json();
  if (data?.error) {
    throw new Error(data.message || data.error);
  }
  return data as T;
}

export async function postJson<T>(url: string, body: unknown): Promise<T> {
  const response = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body)
  });
  if (!response.ok) {
    throw new Error(`${response.status} ${response.statusText}`);
  }
  const data = await response.json();
  if (data?.error) {
    throw new Error(data.message || data.error);
  }
  return data as T;
}
