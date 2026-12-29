"""M10 Monthly reporting."""
from sqlalchemy import UniqueConstraint

from app.models.base import Base, Record
from app.models.columns import Day, Int, Json, OptRef, OptStr, OptTime, Ref, Str, Time, day, fk, js, num, text, time, uid


class Period(Base, Record):
    __tablename__ = "periods"
    __table_args__ = (UniqueConstraint("tenant_id", "starts_on", name="uq_period"),)
    starts_on: Day = day()
    ends_on: Day = day()                                     # the first day that is no longer in the month
    summary: Json = js(dict)                                 # written when the month is closed


class DistrictTotal(Base, Record):
    __tablename__ = "district_totals"
    __table_args__ = (UniqueConstraint("tenant_id", "period_id", "district_id", name="uq_district_total"),)
    territory_id: OptRef = fk("territories", null=True)
    period_id: Ref = fk("periods")
    district_id: OptRef = fk("districts", null=True)         # empty: letters without a known place
    new_count: Int = num(default=0)
    renewal_count: Int = num(default=0)


class MonthlyRow(Base, Record):
    __tablename__ = "monthly_rows"
    __table_args__ = (UniqueConstraint("tenant_id", "period_id", "letter_id", name="uq_monthly_row"),)
    period_id: Ref = fk("periods")
    letter_id: Ref = fk("letters")
    ordinal: Int = num(default=0)
    kind: OptStr = text(20, null=True)                       # NEW, RENEWAL, REPLACEMENT or IMPORTED; only the first two are counted


class ReportRun(Base, Record):
    __tablename__ = "report_runs"
    policy_ref: OptRef = uid()
    zone_id: Str = text(60)
    jurisdiction_id: OptRef = fk("jurisdictions", null=True)
    period_id: Ref = fk("periods")
    district_id: OptRef = fk("districts", null=True)
    request_kind: OptStr = text(20, null=True)
    filter_json: Json = js(dict)
    as_of: Time = time()
    result: Json = js(dict)
    digest: OptStr = text(64, null=True)


class Export(Base, Record):
    __tablename__ = "exports"
    report_run_id: Ref = fk("report_runs")
    content: Str = text(30, default="DISTRICT_TOTALS")
    file_format: Str = text(10)
    purpose: Str = text(300)
    object_key: Str = text(default="")
    storage: Str = text(10, default="LOCAL")
    digest: Str = text(64, default="")
    valid_until: Time = time(index=True)
    removed_at: OptTime = time(null=True)
