"""Seeds a demo organization, users across all five roles, and sample assets
so the frontend has realistic data to render immediately after setup.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models.asset import Asset
from app.models.enums import AssetType, UserRole
from app.models.org import Organization
from app.models.user import User


def main():
    db = SessionLocal()
    try:
        org = db.query(Organization).filter(Organization.slug == "demo-infra-co").first()
        if org is None:
            org = Organization(name="Demo Infrastructure Co.", slug="demo-infra-co", plan="enterprise")
            db.add(org)
            db.flush()

        demo_users = [
            ("admin@sentinel.demo", "Ava Administrator", UserRole.ADMINISTRATOR),
            ("exec@sentinel.demo", "Elena Executive", UserRole.EXECUTIVE),
            ("manager@sentinel.demo", "Marcus Manager", UserRole.MANAGER),
            ("engineer@sentinel.demo", "Priya Engineer", UserRole.ENGINEER),
            ("inspector@sentinel.demo", "Sam Inspector", UserRole.INSPECTOR),
        ]
        for email, name, role in demo_users:
            if not db.query(User).filter(User.email == email).first():
                db.add(User(org_id=org.id, email=email, full_name=name, role=role, hashed_password=hash_password("Sentinel123!")))

        demo_assets = [
            ("Route 9 Overpass Bridge", AssetType.BRIDGE, 40.7128, -74.0060),
            ("Riverside Substation Tower 12", AssetType.TOWER, 40.7357, -73.9911),
            ("Sunbelt Solar Farm - Block C", AssetType.SOLAR_FARM, 33.4484, -112.0740),
            ("Distribution Warehouse 4", AssetType.WAREHOUSE, 41.8781, -87.6298),
            ("Line 7 Rail Segment 22", AssetType.RAIL, 34.0522, -118.2437),
            ("Plant 2 - Press Line Equipment", AssetType.FACTORY, 39.9612, -82.9988),
        ]
        for name, atype, lat, lng in demo_assets:
            if not db.query(Asset).filter(Asset.name == name, Asset.org_id == org.id).first():
                db.add(Asset(org_id=org.id, name=name, asset_type=atype, latitude=lat, longitude=lng))

        db.commit()
        print(f"Seeded org '{org.name}' ({org.id}). Demo users share password: Sentinel123!")
    finally:
        db.close()


if __name__ == "__main__":
    main()
