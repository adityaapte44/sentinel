export type UserRole = "inspector" | "engineer" | "manager" | "executive" | "administrator";

export type AssetType =
  | "bridge" | "road" | "rail" | "building_roof" | "solar_farm" | "wind_turbine"
  | "warehouse" | "factory" | "pipeline" | "electrical_substation" | "tower" | "other";

export type InspectionStatus = "pending" | "uploading" | "processing" | "analyzing" | "completed" | "failed";

export type MediaType = "video" | "photo" | "image_360" | "report_doc";
export type MediaStatus = "uploaded" | "processing" | "processed" | "failed";

export type DamageType =
  | "concrete_crack" | "corrosion" | "rust" | "leak" | "broken_weld" | "loose_bolt"
  | "surface_defect" | "water_intrusion" | "electrical_hotspot" | "solar_panel_defect"
  | "roof_damage" | "bridge_damage" | "road_deterioration" | "rail_defect"
  | "missing_material" | "other";

export type Severity = "low" | "medium" | "high" | "critical";
export type DefectStatus = "open" | "monitoring" | "scheduled" | "repaired" | "dismissed";

export type DocumentType =
  | "engineering_manual" | "inspection_standard" | "osha" | "astm"
  | "bridge_manual" | "building_code" | "maintenance_procedure" | "other";

export interface User {
  id: string;
  email: string;
  full_name: string;
  role: UserRole;
  org_id: string;
  is_active: boolean;
}

export interface Asset {
  id: string;
  org_id: string;
  name: string;
  asset_type: AssetType;
  code: string | null;
  description: string | null;
  latitude: number | null;
  longitude: number | null;
  address: string | null;
  metadata_json: Record<string, unknown>;
  created_at: string;
}

export interface AssetSummary extends Asset {
  open_defect_count: number;
  critical_defect_count: number;
  last_inspection_at: string | null;
  risk_score: number | null;
}

export interface Inspection {
  id: string;
  asset_id: string;
  inspector_id: string | null;
  title: string;
  status: InspectionStatus;
  scheduled_for: string | null;
  started_at: string | null;
  completed_at: string | null;
  overall_risk_score: number | null;
  summary: { executive_summary?: string; defect_count?: number; critical_count?: number };
  error_message: string | null;
  created_at: string;
}

export interface Media {
  id: string;
  inspection_id: string;
  media_type: MediaType;
  status: MediaStatus;
  original_filename: string;
  duration_seconds: number | null;
  gps_lat: number | null;
  gps_lng: number | null;
  source_device: string | null;
  created_at: string;
}

export interface Detection {
  id: string;
  frame_id: string;
  damage_type: DamageType;
  confidence: number;
  bbox: { x1: number; y1: number; x2: number; y2: number };
  mask_s3_key: string | null;
  tracking_id: string | null;
  measurements: Record<string, unknown>;
  model_source: string | null;
}

export interface Frame {
  id: string;
  media_id: string;
  frame_index: number;
  timestamp_seconds: number;
  s3_key: string;
  annotated_s3_key: string | null;
  heatmap_s3_key: string | null;
  width: number | null;
  height: number | null;
  gps_lat: number | null;
  gps_lng: number | null;
  detections: Detection[];
}

export interface Defect {
  id: string;
  inspection_id: string;
  asset_id: string;
  damage_type: DamageType;
  severity: Severity;
  status: DefectStatus;
  title: string;
  description: string | null;
  recommended_action: string | null;
  compliance_notes: string | null;
  estimated_repair_cost_usd: number | null;
  priority_rank: number | null;
  confidence: number | null;
  measurements: Record<string, unknown>;
  location: Record<string, unknown>;
  progression: unknown[];
  representative_frame_id: string | null;
  created_at: string;
}

export interface Report {
  id: string;
  inspection_id: string;
  executive_summary: string | null;
  risk_score: number | null;
  sections: { key_findings?: string[]; maintenance_schedule?: { timeframe: string; action: string }[] };
  pdf_s3_key: string | null;
  generated_by: string;
  created_at: string;
}

export interface DocumentItem {
  id: string;
  title: string;
  doc_type: DocumentType;
  page_count: number | null;
  status: string;
  created_at: string;
}

export interface RagCitation {
  document_id: string;
  document_title: string;
  chunk_index: number;
  page_number: number | null;
  excerpt: string;
  similarity: number | null;
}

export interface RagQueryResponse {
  answer: string;
  citations: RagCitation[];
}

export interface AuditLogEntry {
  id: string;
  user_id: string | null;
  action: string;
  resource_type: string;
  resource_id: string | null;
  details: Record<string, unknown>;
  ip_address: string | null;
  created_at: string;
}

export interface NotificationItem {
  id: string;
  type: string;
  title: string;
  body: string | null;
  link: string | null;
  is_read: boolean;
  created_at: string;
}

export interface ScheduledInspection {
  id: string;
  asset_id: string;
  assigned_to: string | null;
  cron_expression: string;
  next_run_at: string | null;
  is_active: boolean;
  notes: string | null;
}

export interface ApiKeyItem {
  id: string;
  name: string;
  prefix: string;
  last_used_at: string | null;
  is_active: boolean;
  created_at: string;
}

export interface WebhookItem {
  id: string;
  url: string;
  event_types: string[];
  is_active: boolean;
  created_at: string;
}

export interface DashboardSummary {
  total_assets: number;
  total_inspections: number;
  open_defects: number;
  critical_defects: number;
  avg_risk_score: number | null;
  defects_by_type: Record<string, number>;
  defects_by_severity: Record<string, number>;
}
