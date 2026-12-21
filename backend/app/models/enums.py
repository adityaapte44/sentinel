import enum


class UserRole(str, enum.Enum):
    INSPECTOR = "inspector"
    ENGINEER = "engineer"
    MANAGER = "manager"
    EXECUTIVE = "executive"
    ADMINISTRATOR = "administrator"


class AssetType(str, enum.Enum):
    BRIDGE = "bridge"
    ROAD = "road"
    RAIL = "rail"
    BUILDING_ROOF = "building_roof"
    SOLAR_FARM = "solar_farm"
    WIND_TURBINE = "wind_turbine"
    WAREHOUSE = "warehouse"
    FACTORY = "factory"
    PIPELINE = "pipeline"
    ELECTRICAL_SUBSTATION = "electrical_substation"
    TOWER = "tower"
    OTHER = "other"


class InspectionStatus(str, enum.Enum):
    PENDING = "pending"
    UPLOADING = "uploading"
    PROCESSING = "processing"
    ANALYZING = "analyzing"
    COMPLETED = "completed"
    FAILED = "failed"


class MediaType(str, enum.Enum):
    VIDEO = "video"
    PHOTO = "photo"
    IMAGE_360 = "image_360"
    REPORT_DOC = "report_doc"


class MediaStatus(str, enum.Enum):
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    PROCESSED = "processed"
    FAILED = "failed"


class DamageType(str, enum.Enum):
    CONCRETE_CRACK = "concrete_crack"
    CORROSION = "corrosion"
    RUST = "rust"
    LEAK = "leak"
    BROKEN_WELD = "broken_weld"
    LOOSE_BOLT = "loose_bolt"
    SURFACE_DEFECT = "surface_defect"
    WATER_INTRUSION = "water_intrusion"
    ELECTRICAL_HOTSPOT = "electrical_hotspot"
    SOLAR_PANEL_DEFECT = "solar_panel_defect"
    ROOF_DAMAGE = "roof_damage"
    BRIDGE_DAMAGE = "bridge_damage"
    ROAD_DETERIORATION = "road_deterioration"
    RAIL_DEFECT = "rail_defect"
    MISSING_MATERIAL = "missing_material"
    OTHER = "other"


class Severity(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class DefectStatus(str, enum.Enum):
    OPEN = "open"
    MONITORING = "monitoring"
    SCHEDULED = "scheduled"
    REPAIRED = "repaired"
    DISMISSED = "dismissed"


# Dealt with, so no longer counted as an open problem.
CLOSED_DEFECT_STATUSES = (DefectStatus.REPAIRED, DefectStatus.DISMISSED)


class DocumentType(str, enum.Enum):
    ENGINEERING_MANUAL = "engineering_manual"
    INSPECTION_STANDARD = "inspection_standard"
    OSHA = "osha"
    ASTM = "astm"
    BRIDGE_MANUAL = "bridge_manual"
    BUILDING_CODE = "building_code"
    MAINTENANCE_PROCEDURE = "maintenance_procedure"
    OTHER = "other"


class NotificationType(str, enum.Enum):
    INSPECTION_COMPLETE = "inspection_complete"
    CRITICAL_DEFECT = "critical_defect"
    SCHEDULED_INSPECTION_DUE = "scheduled_inspection_due"
    REPORT_READY = "report_ready"
    SYSTEM = "system"
