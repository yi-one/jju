"""往届就业分析接口（V5）：ALM-01 ~ ALM-06 + 聚合大屏。"""
from __future__ import annotations

from collections import Counter
from datetime import datetime
from math import floor
from typing import Iterable

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_roles
from app.core.response import ok
from app.models.alumni import AlumniEmployment

router = APIRouter(tags=["往届就业分析"])

DATA_NOTE = "模拟构造，仅用于课程演示；不含真实学生身份信息"
REGION_ORDER = ["江西省内", "长三角", "珠三角", "其他地区"]
INDUSTRY_ORDER = ["IT 互联网", "制造业", "教育", "金融", "其他"]


def _ratio(part: int | float, total: int | float) -> float:
    return round(part * 100 / total, 1) if total else 0.0


def _percentile(values: Iterable[int], ratio: float) -> float:
    ordered = sorted(values)
    if not ordered:
        return 0.0
    if len(ordered) == 1:
        return float(ordered[0])
    position = (len(ordered) - 1) * ratio
    low = floor(position)
    high = min(low + 1, len(ordered) - 1)
    weight = position - low
    return round(ordered[low] * (1 - weight) + ordered[high] * weight, 1)


def _avg_salary(rows: Iterable[AlumniEmployment]) -> int:
    values = [row.salary_month for row in rows if row.salary_month]
    return round(sum(values) / len(values)) if values else 0


def _bundle(rows: list[AlumniEmployment]) -> dict:
    total = len(rows)
    counts = Counter(row.employment_status for row in rows)
    employed_rows = [row for row in rows if row.employment_status == "employed"]
    relevant = sum(1 for row in employed_rows if row.major_relevant in ("high", "partial"))
    stay = sum(1 for row in employed_rows if row.region == "江西省内")
    salaries = [row.salary_month for row in employed_rows if row.salary_month]
    return {
        "total": total,
        "employed": counts.get("employed", 0),
        "further_study": counts.get("further_study", 0),
        "flexible": counts.get("flexible", 0),
        "unemployed": counts.get("unemployed", 0),
        "placement_rate": _ratio(
            counts.get("employed", 0) + counts.get("further_study", 0) + counts.get("flexible", 0),
            total,
        ),
        "employment_rate": _ratio(counts.get("employed", 0), total),
        "study_rate": _ratio(counts.get("further_study", 0), total),
        "flexible_rate": _ratio(counts.get("flexible", 0), total),
        "unemployment_rate": _ratio(counts.get("unemployed", 0), total),
        "relevance_rate": _ratio(relevant, len(employed_rows)),
        "stay_rate": _ratio(stay, len(employed_rows)),
        "avg_salary": _avg_salary(employed_rows),
        "salary_median": round(_percentile(salaries, 0.5)),
        "sample_size": total,
    }


def _latest_grade(rows: list[AlumniEmployment]) -> int:
    return max((row.grade for row in rows), default=0)


def _label(grade: int, all_label: str = "五届合计") -> str:
    return all_label if grade == 0 else f"{grade} 届"


def _select_rows(rows: list[AlumniEmployment], grade: int | None) -> list[AlumniEmployment]:
    if grade == 0:
        return rows
    selected = _latest_grade(rows) if grade is None else grade
    return [row for row in rows if row.grade == selected]


def build_overview(rows: list[AlumniEmployment], grade: int | None = None) -> dict:
    selected = _latest_grade(rows) if grade is None else grade
    scoped = rows if selected == 0 else [row for row in rows if row.grade == selected]
    bundle = _bundle(scoped)
    bundle.update(
        {
            "grade": selected,
            "label": _label(selected, "五届合计"),
            "data_note": DATA_NOTE,
            "source_batch": scoped[0].source_batch if scoped else "",
        }
    )
    return bundle


def build_trend(rows: list[AlumniEmployment]) -> dict:
    grades = sorted({row.grade for row in rows})
    points = []
    for grade in grades:
        bundle = _bundle([row for row in rows if row.grade == grade])
        points.append({"grade": grade, "label": _label(grade), **bundle})
    return {"grades": grades, "points": points}


def build_major_compare(rows: list[AlumniEmployment], grade: int | None = None) -> dict:
    selected = _latest_grade(rows) if grade is None else grade
    scoped = _select_rows(rows, selected)
    majors = sorted({row.major for row in scoped})
    items = []
    for major in majors:
        bundle = _bundle([row for row in scoped if row.major == major])
        items.append({"major": major, **bundle})
    items.sort(key=lambda item: (-item["placement_rate"], item["major"]))
    return {"grade": selected, "label": _label(selected), "items": items}


def build_region_flow(rows: list[AlumniEmployment]) -> dict:
    grades = sorted({row.grade for row in rows})
    regional_rows = [row for row in rows if row.region in REGION_ORDER]
    series = []
    for region in REGION_ORDER:
        data = [
            sum(1 for row in regional_rows if row.grade == grade and row.region == region)
            for grade in grades
        ]
        series.append({"name": region, "data": data, "total": sum(data)})
    latest = _latest_grade(rows)
    latest_rows = [row for row in regional_rows if row.grade == latest]
    latest_total = len(latest_rows)
    latest_items = [
        {
            "region": region,
            "count": sum(1 for row in latest_rows if row.region == region),
            "ratio": _ratio(sum(1 for row in latest_rows if row.region == region), latest_total),
        }
        for region in REGION_ORDER
    ]
    return {
        "grades": grades,
        "series": series,
        "latest_grade": latest,
        "latest_total": latest_total,
        "latest_items": latest_items,
    }


def build_industry(rows: list[AlumniEmployment], grade: int | None = None) -> dict:
    selected = _latest_grade(rows) if grade is None else grade
    scoped = _select_rows(rows, selected)
    industry_rows = [row for row in scoped if row.industry]
    names = [name for name in INDUSTRY_ORDER if any(row.industry == name for row in industry_rows)]
    names += sorted({row.industry for row in industry_rows} - set(names))
    total = len(industry_rows)
    items = [
        {
            "industry": name,
            "count": sum(1 for row in industry_rows if row.industry == name),
            "ratio": _ratio(sum(1 for row in industry_rows if row.industry == name), total),
        }
        for name in names
    ]
    items.sort(key=lambda item: (-item["count"], item["industry"]))
    return {"grade": selected, "label": _label(selected), "total": total, "items": items}


def build_salary(rows: list[AlumniEmployment]) -> dict:
    grades = sorted({row.grade for row in rows})
    points = []
    for grade in grades:
        values = [
            row.salary_month
            for row in rows
            if row.grade == grade and row.employment_status == "employed" and row.salary_month
        ]
        points.append(
            {
                "grade": grade,
                "label": _label(grade),
                "count": len(values),
                "min": min(values) if values else 0,
                "q1": _percentile(values, 0.25),
                "median": _percentile(values, 0.5),
                "q3": _percentile(values, 0.75),
                "max": max(values) if values else 0,
                "avg": round(sum(values) / len(values)) if values else 0,
            }
        )
    return {"points": points}


def build_dashboard(rows: list[AlumniEmployment], grade: int | None = None) -> dict:
    return {
        "meta": {
            "data_note": DATA_NOTE,
            "source_batch": rows[0].source_batch if rows else "",
            "total_records": len(rows),
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        },
        "overview": build_overview(rows, grade),
        "trend": build_trend(rows),
        "major_compare": build_major_compare(rows, grade),
        "region_flow": build_region_flow(rows),
        "industry": build_industry(rows, grade),
        "salary": build_salary(rows),
    }


# ---------------------------------------------------------------------------
# 接口
# ---------------------------------------------------------------------------
@router.get("/alumni/overview", summary="最新一届就业指标（ALM-01）")
def alumni_overview(
    grade: int | None = Query(None, ge=0, le=2025),
    _user=Depends(require_roles("student", "enterprise", "admin")),
    db: Session = Depends(get_db),
):
    rows = list(db.scalars(select(AlumniEmployment)).all())
    return ok(build_overview(rows, grade))


@router.get("/alumni/trend", summary="五届就业趋势（ALM-02）")
def alumni_trend(
    _user=Depends(require_roles("student", "enterprise", "admin")),
    db: Session = Depends(get_db),
):
    rows = list(db.scalars(select(AlumniEmployment)).all())
    return ok(build_trend(rows))


@router.get("/alumni/major-compare", summary="分专业就业对比（ALM-03）")
def alumni_major_compare(
    grade: int | None = Query(None, ge=0, le=2025),
    _user=Depends(require_roles("student", "enterprise", "admin")),
    db: Session = Depends(get_db),
):
    rows = list(db.scalars(select(AlumniEmployment)).all())
    return ok(build_major_compare(rows, grade))


@router.get("/alumni/region-flow", summary="地区流向（ALM-04）")
def alumni_region_flow(
    _user=Depends(require_roles("student", "enterprise", "admin")),
    db: Session = Depends(get_db),
):
    rows = list(db.scalars(select(AlumniEmployment)).all())
    return ok(build_region_flow(rows))


@router.get("/alumni/industry", summary="行业分布（ALM-05）")
def alumni_industry(
    grade: int | None = Query(None, ge=0, le=2025),
    _user=Depends(require_roles("student", "enterprise", "admin")),
    db: Session = Depends(get_db),
):
    rows = list(db.scalars(select(AlumniEmployment)).all())
    return ok(build_industry(rows, grade))


@router.get("/alumni/salary", summary="分届薪资分布（ALM-06）")
def alumni_salary(
    _user=Depends(require_roles("student", "enterprise", "admin")),
    db: Session = Depends(get_db),
):
    rows = list(db.scalars(select(AlumniEmployment)).all())
    return ok(build_salary(rows))


@router.get("/alumni/dashboard", summary="往届就业分析聚合数据")
def alumni_dashboard(
    grade: int | None = Query(None, ge=0, le=2025),
    _user=Depends(require_roles("student", "enterprise", "admin")),
    db: Session = Depends(get_db),
):
    rows = list(db.scalars(select(AlumniEmployment)).all())
    return ok(build_dashboard(rows, grade))
