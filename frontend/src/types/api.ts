/** Tipos alineados al API — sin campos de paciente. */

export type UserRole = "admin" | "radiologia_manager" | "viewer";

export type UserPublic = {
  user_id: string;
  email: string;
  full_name: string;
  role: UserRole;
  is_active: boolean;
  must_change_password: boolean;
  created_at: string;
  updated_at: string;
};

export type TokenResponse = {
  access_token: string;
  token_type: string;
  expires_in: number;
  must_change_password: boolean;
};

export type FilterOption = {
  id: number | string;
  label: string;
};

export type EtlLastRunInfo = {
  run_id: string | null;
  status: string | null;
  finished_at: string | null;
};

export type FilterOptionsResponse = {
  sites: FilterOption[];
  modalities: FilterOption[];
  patient_classes: FilterOption[];
  studies: FilterOption[];
  equipment: FilterOption[];
  radiologists: FilterOption[];
  technologists: FilterOption[];
  status_groups: string[];
  last_etl_run: EtlLastRunInfo | null;
};

export type DashboardFiltersParams = {
  date_from?: string;
  date_to?: string;
  site_id?: number;
  modality_id?: number;
  patient_class_id?: number;
  study_id?: number;
  equipment_id?: number;
  radiologist_id?: number;
  technologist_id?: number;
  status_group?: string;
};

export type SiteMetric = {
  site_name: string;
  performed_count: number;
  reported_count: number;
};

export type DashboardSummary = {
  date_from: string;
  date_to: string;
  performed_count: number;
  reported_count: number;
  scheduled_count: number;
  avg_report_tat_hours: number | null;
  sla_compliance_pct: number | null;
  addendum_rate_pct: number | null;
  sites: SiteMetric[];
};

export type DailyTrendPoint = {
  metric_date: string;
  performed_count: number;
  reported_count: number;
  scheduled_count: number;
};

export type MonthlyTrendPoint = {
  year: number;
  month: number;
  performed_count: number;
  reported_count: number;
};

export type ModalityMetric = {
  modality_name: string;
  performed_count: number;
  reported_count: number;
  avg_report_tat_hours: number | null;
  sla_compliance_pct: number | null;
};

export type NamedCount = {
  name: string;
  count: number;
  weight_sum?: number | null;
  suppressed?: boolean;
};

export type TimelinessResponse = {
  avg_report_tat_hours: number | null;
  p50_report_tat_hours: number | null;
  p75_report_tat_hours: number | null;
  p90_report_tat_hours: number | null;
  avg_agenda_wait_hours: number | null;
  tat_buckets: NamedCount[];
};

export type SlaComplianceRow = {
  group_name: string;
  within_sla_count: number;
  outside_sla_count: number;
  compliance_pct: number | null;
};

export type SlaComplianceResponse = {
  overall_compliance_pct: number | null;
  by_modality: SlaComplianceRow[];
};

export type StaffProductivityRow = {
  staff_id: number;
  display_name: string;
  study_count: number;
  weight_sum: number | null;
  avg_report_tat_hours: number | null;
  suppressed: boolean;
};

export type EquipmentUtilizationRow = {
  equipment_name: string;
  modality_name: string | null;
  performed_count: number;
  site_name: string | null;
};

export type AddendumsResponse = {
  total_addendums: number;
  reported_count: number;
  addendum_rate_pct: number | null;
  by_modality: NamedCount[];
};

export type UserCreate = {
  email: string;
  full_name: string;
  password: string;
  role: UserRole;
};

export type UserUpdate = {
  full_name?: string;
  role?: UserRole;
  is_active?: boolean;
};

export type UserListResponse = {
  items: UserPublic[];
  total: number;
};

export type EtlRun = {
  run_id: string;
  job_name: string;
  status: string;
  started_at: string;
  finished_at: string | null;
  window_start: string | null;
  window_end: string | null;
  extracted_count: number | null;
  inserted_count: number | null;
  updated_count: number | null;
  skipped_count: number | null;
  error_message: string | null;
  metadata: Record<string, unknown>;
};

export type EtlRunListResponse = {
  items: EtlRun[];
  total: number;
};

export type EtlTriggerResponse = {
  run_id: string;
  status: string;
  message: string;
  extracted_count: number;
  inserted_count: number;
  skipped_count: number;
  aggregate_rows: number;
};

export type ApiError = {
  detail?: string | { msg?: string }[];
};
