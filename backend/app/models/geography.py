"""M02 Administrative geography. Codes are text, so leading zeros stay (BR-GEO-01)."""
from sqlalchemy import UniqueConstraint

from app.models.base import Base, Record
from app.models.columns import Day, OptRef, OptStr, Ref, Str, day, fk, long, text


class Province(Base, Record):
    __tablename__ = "provinces"
    __table_args__ = (UniqueConstraint("tenant_id", "branch_code", name="uq_province_code"),)
    branch_code: Str = text(30, index=True)
    name_kh: Str = text()
    name_en: Str = text()
    territory_id: OptRef = fk("territories", null=True)


class District(Base, Record):
    __tablename__ = "districts"
    __table_args__ = (UniqueConstraint("tenant_id", "district_code", name="uq_district_code"),)
    province_id: Ref = fk("provinces")
    district_code: Str = text(30, index=True)
    name_kh: Str = text()
    name_en: Str = text()
    territory_id: OptRef = fk("territories", null=True)


class Commune(Base, Record):
    __tablename__ = "communes"
    __table_args__ = (UniqueConstraint("tenant_id", "commune_code", name="uq_commune_code"),)
    district_id: Ref = fk("districts")
    commune_code: Str = text(30, index=True)
    name_kh: Str = text()
    name_en: Str = text()
    territory_id: OptRef = fk("territories", null=True)


class Village(Base, Record):
    __tablename__ = "villages"
    __table_args__ = (UniqueConstraint("tenant_id", "village_code", name="uq_village_code"),)
    commune_id: Ref = fk("communes")
    village_code: Str = text(30, index=True)
    name_kh: Str = text()
    name_en: Str = text()
    territory_id: OptRef = fk("territories", null=True)


class GeoChange(Base, Record):
    __tablename__ = "geo_changes"
    village_id: Ref = fk("villages")
    effective_on: Day = day()
    reason: Str = long()
    new_name_kh: Str = text()
    new_name_en: Str = text()
    old_name_kh: OptStr = text(null=True)
    old_name_en: OptStr = text(null=True)
