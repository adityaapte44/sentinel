import type { AssetType, DamageType, DefectStatus, InspectionStatus, MediaType } from "@/lib/types";

export const ASSET_TYPE_LABELS: Record<AssetType, string> = {
  bridge: "Bridge",
  road: "Road",
  rail: "Rail",
  building_roof: "Building Roof",
  solar_farm: "Solar Farm",
  wind_turbine: "Wind Turbine",
  warehouse: "Warehouse",
  factory: "Factory",
  pipeline: "Pipeline",
  electrical_substation: "Electrical Substation",
  tower: "Transmission Tower",
  other: "Other",
};

export const DAMAGE_TYPE_LABELS: Record<DamageType, string> = {
  concrete_crack: "Concrete Crack",
  corrosion: "Corrosion",
  rust: "Rust",
  leak: "Leak",
  broken_weld: "Broken Weld",
  loose_bolt: "Loose Bolt",
  surface_defect: "Surface Defect",
  water_intrusion: "Water Intrusion",
  electrical_hotspot: "Electrical Hotspot",
  solar_panel_defect: "Solar Panel Defect",
  roof_damage: "Roof Damage",
  bridge_damage: "Bridge Damage",
  road_deterioration: "Road Deterioration",
  rail_defect: "Rail Defect",
  missing_material: "Missing Material",
  other: "Other",
};

export const INSPECTION_STATUS_LABELS: Record<InspectionStatus, string> = {
  pending: "Pending",
  uploading: "Uploading",
  processing: "Processing",
  analyzing: "Analyzing",
  completed: "Completed",
  failed: "Failed",
};

export const DEFECT_STATUS_LABELS: Record<DefectStatus, string> = {
  open: "Open",
  monitoring: "Monitoring",
  scheduled: "Scheduled",
  repaired: "Repaired",
  dismissed: "Dismissed",
};

export const MEDIA_TYPE_LABELS: Record<MediaType, string> = {
  video: "Video",
  photo: "Photo",
  image_360: "360° Image",
  report_doc: "Report Document",
};

export const DOCUMENT_TYPE_LABELS: Record<string, string> = {
  engineering_manual: "Engineering Manual",
  inspection_standard: "Inspection Standard",
  osha: "OSHA Documentation",
  astm: "ASTM Standard",
  bridge_manual: "Bridge Inspection Manual",
  building_code: "Building Code",
  maintenance_procedure: "Maintenance Procedure",
  other: "Other",
};

export const INSPECTION_STATUS_COLOR: Record<InspectionStatus, string> = {
  pending: "secondary",
  uploading: "secondary",
  processing: "medium",
  analyzing: "medium",
  completed: "success",
  failed: "destructive",
};
