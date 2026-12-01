"""统计大屏（V4）：STT-01 ~ STT-08。

口径说明：
- 全局统计只使用「审核通过」的岗位，历史下架岗位仍计入趋势 / 分布（它们确实曾发布过）；
- 投递数据来自 application 表真实记录；
- 企业角色只统计本企业数据，学生角色只读全平台公开岗位数据；
- 所有聚合在服务层完成，SQLite / MySQL 均可运行，不依赖数据库方言函数。
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime
from typing import Iterable

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_roles
from app.core.response import ok
from app.core.skill_cloud import extract_skill_cloud
from app.models.application import Application
from app.models.enterprise import Enterprise
from app.models.favorite import Favorite
from app.models.invitation_code import InvitationCode
from app.models.job import Job
from app.models.notice import Notice
from app.models.student_profile import StudentProfile
from app.models.user import User

router = APIRouter(tags=["统计大屏"])

APPLICATION_STATUS = [
    ("screening", "待筛选"),
    ("interviewing", "面试中"),
    ("hired", "已录用"),
    ("rejected", "未通过"),
]

SALARY_BUCKETS = [
    ("3K 以下", None, 3000),
    ("3-5K", 3000, 5000),
    ("5-8K", 5000, 8000),
    ("8-12K", 8000, 12000),
    ("12-20K", 12000, 20000),
    ("20K 以上", 20000, None),
]


# ---------------------------------------------------------------------------
# 通用工具
# ---------------------------------------------------------------------------
def _ratio(part: int | float, total: int | float) -> float:
    return round(part * 100 / total, 1) if total else 0.0


def _job_date(job: Job) -> datetime | None:
    return job.published_at or job.created_at


def _salary_mid(job: Job) -> int | None:
    low, high = job.salary_min, job.salary_max
    if low and high:
        return int((low + high) / 2)
    return low or high


def _salary_text(job: Job) -> str:
    low, high = job.salary_min, job.salary_max
    if low and high:
        return f"{low // 1000}-{high // 1000}K"
    if low or high:
        return f"{ (low or high) // 1000 }K"
    return "面议"


def _avg_salary(jobs: Iterable[Job]) -> int:
    values = [mid for job in jobs if (mid := _salary_mid(job)) is not None]
    return round(sum(values) / len(values)) if values else 0


def _count(db: Session, model, *conditions) -> int:
    return db.scalar(select(func.count()).select_from(model).where(*conditions)) or 0


def _period_key(moment: datetime, granularity: str) -> str:
    if granularity == "quarter":
        return f"{moment.year}-Q{(moment.month - 1) // 3 + 1}"
    return f"{moment.year}-{moment.month:02d}"


def _period_keys(granularity: str, periods: int, end: datetime | None = None) -> list[str]:
    end = end or datetime.now()
    keys: list[str] = []
    if granularity == "quarter":
        index = end.year * 4 + (end.month - 1) // 3
        for offset in range(periods - 1, -1, -1):
            year, quarter = divmod(index - offset, 4)
            keys.append(f"{year}-Q{quarter + 1}")
    else:
        index = end.year * 12 + (end.month - 1)
        for offset in range(periods - 1, -1, -1):
            year, month = divmod(index - offset, 12)
            keys.append(f"{year}-{month + 1:02d}")
    return keys


def _period_label(key: str) -> str:
    if "Q" in key:
        year, quarter = key.split("-")
        return f"{year[2:]}年{quarter}"
    year, month = key.split("-")
    return f"{int(month)}月"


# ---------------------------------------------------------------------------
# 数据范围
# ---------------------------------------------------------------------------
def _scope_data(db: Session, user: User) -> dict:
    """按角色取出岗位与投递数据，并统一企业名称映射。

    - 管理员：全平台岗位（含待审核）用于趋势，审核通过岗位用于分布；
    - 学生：全平台审核通过岗位 + 本人投递记录；
    - 企业：本企业岗位与收到的投递。
    """
    if user.role == "enterprise":
        ent = db.scalar(select(Enterprise).where(Enterprise.user_id == user.id))
        if ent is None:
            own_jobs = []
            apps = []
            ent_names: dict[int, str] = {}
        else:
            own_jobs = list(db.scalars(select(Job).where(Job.enterprise_id == ent.id)).all())
            apps = list(
                db.scalars(
                    select(Application)
                    .join(Job, Application.job_id == Job.id)
                    .where(Job.enterprise_id == ent.id)
                ).all()
            )
            ent_names = {ent.id: ent.name}
        chart_jobs = [job for job in own_jobs if job.audit_status == "approved"]
        trend_jobs = [job for job in own_jobs if job.audit_status in ("approved", "pending")]
        return {
            "scope": "enterprise",
            "enterprise": ent,
            "all_jobs": own_jobs,
            "jobs": chart_jobs,
            "trend_jobs": trend_jobs,
            "applications": apps,
            "enterprise_names": ent_names,
        }

    if user.role == "student":
        jobs = list(db.scalars(select(Job).where(Job.audit_status == "approved")).all())
        profile = db.scalar(select(StudentProfile).where(StudentProfile.user_id == user.id))
        apps = (
            list(db.scalars(select(Application).where(Application.student_id == profile.id)).all())
            if profile is not None
            else []
        )
        ent_names = {ent.id: ent.name for ent in db.scalars(select(Enterprise)).all()}
        return {
            "scope": "personal",
            "enterprise": None,
            "all_jobs": jobs,
            "jobs": jobs,
            "trend_jobs": jobs,
            "applications": apps,
            "enterprise_names": ent_names,
        }

    all_jobs = list(db.scalars(select(Job)).all())
    chart_jobs = [job for job in all_jobs if job.audit_status == "approved"]
    trend_jobs = [job for job in all_jobs if job.audit_status in ("approved", "pending")]
    apps = list(db.scalars(select(Application)).all())
    ent_names = {ent.id: ent.name for ent in db.scalars(select(Enterprise)).all()}
    return {
        "scope": "global",
        "enterprise": None,
        "all_jobs": all_jobs,
        "jobs": chart_jobs,
        "trend_jobs": trend_jobs,
        "applications": apps,
        "enterprise_names": ent_names,
    }


# ---------------------------------------------------------------------------
# 各统计块
# ---------------------------------------------------------------------------
def build_overview(db: Session, user: User, scoped: dict) -> dict:
    jobs: list[Job] = scoped["all_jobs"]
    chart_jobs: list[Job] = scoped["jobs"]
    apps: list[Application] = scoped["applications"]

    status_counts = Counter(app.status for app in apps)
    base = {
        "job_total": len(jobs),
        "job_submit_total": len(jobs),
        "online_job_total": _count(db, Job, Job.audit_status == "approved", Job.status == "on")
        if user.role == "admin"
        else sum(1 for job in jobs if job.audit_status == "approved" and job.status == "on"),
        "pending_job_total": sum(1 for job in jobs if job.audit_status == "pending"),
        "off_job_total": sum(1 for job in jobs if job.audit_status == "approved" and job.status == "off"),
        "application_total": len(apps),
        "screening_total": status_counts.get("screening", 0),
        "interviewing_total": status_counts.get("interviewing", 0),
        "hired_total": status_counts.get("hired", 0),
        "rejected_total": status_counts.get("rejected", 0),
        "view_total": sum(job.view_count or 0 for job in jobs),
        "avg_salary": _avg_salary(chart_jobs),
        "favorite_total": 0,
        "user_total": 0,
        "student_total": 0,
        "enterprise_total": 0,
        "enterprise_approved_total": 0,
        "invitation_used_total": 0,
        "notice_published_total": 0,
    }

    if user.role == "admin":
        base.update(
            {
                "job_total": _count(db, Job, Job.audit_status == "approved"),
                "job_submit_total": _count(db, Job),
                "online_job_total": _count(
                    db, Job, Job.audit_status == "approved", Job.status == "on"
                ),
                "pending_job_total": _count(db, Job, Job.audit_status == "pending"),
                "off_job_total": _count(
                    db, Job, Job.audit_status == "approved", Job.status == "off"
                ),
                "application_total": _count(db, Application),
                "view_total": db.scalar(select(func.coalesce(func.sum(Job.view_count), 0))) or 0,
                "user_total": _count(db, User),
                "student_total": _count(db, User, User.role == "student"),
                "enterprise_total": _count(db, User, User.role == "enterprise"),
                "enterprise_approved_total": _count(
                    db, Enterprise, Enterprise.audit_status == "approved"
                ),
                "favorite_total": _count(db, Favorite),
                "invitation_used_total": db.scalar(
                    select(func.coalesce(func.sum(InvitationCode.used_count), 0))
                )
                or 0,
                "notice_published_total": _count(db, Notice, Notice.status == "published"),
            }
        )
        all_status = Counter(
            status for (status,) in db.execute(select(Application.status)).all()
        )
        base.update(
            {
                "screening_total": all_status.get("screening", 0),
                "interviewing_total": all_status.get("interviewing", 0),
                "hired_total": all_status.get("hired", 0),
                "rejected_total": all_status.get("rejected", 0),
            }
        )
    elif user.role == "student":
        profile = db.scalar(select(StudentProfile).where(StudentProfile.user_id == user.id))
        if profile is not None:
            base["favorite_total"] = _count(db, Favorite, Favorite.student_id == profile.id)
        visible_jobs = [job for job in jobs if job.audit_status == "approved" and job.status == "on"]
        base.update(
            {
                "job_total": len(visible_jobs),
                "online_job_total": len(visible_jobs),
                "pending_job_total": 0,
                "off_job_total": 0,
                "application_total": len(apps),
                "view_total": sum(job.view_count or 0 for job in visible_jobs),
                "avg_salary": _avg_salary(jobs),
                "enterprise_total": _count(db, User, User.role == "enterprise"),
                "enterprise_approved_total": _count(
                    db, Enterprise, Enterprise.audit_status == "approved"
                ),
            }
        )
        status_counts = Counter(app.status for app in apps)
        base.update(
            {
                "screening_total": status_counts.get("screening", 0),
                "interviewing_total": status_counts.get("interviewing", 0),
                "hired_total": status_counts.get("hired", 0),
                "rejected_total": status_counts.get("rejected", 0),
            }
        )
    else:  # enterprise
        ent = scoped["enterprise"]
        if ent is not None:
            base["enterprise_total"] = 1
            base["enterprise_approved_total"] = 1 if ent.audit_status == "approved" else 0
        base["job_total"] = len([job for job in jobs if job.audit_status == "approved"])

    return base


def build_job_trend(jobs: Iterable[Job], apps: Iterable[Application], granularity: str, periods: int) -> dict:
    keys = _period_keys(granularity, periods)
    key_set = set(keys)
    job_counter: Counter[str] = Counter()
    app_counter: Counter[str] = Counter()

    for job in jobs:
        moment = _job_date(job)
        if moment is None:
            continue
        key = _period_key(moment, granularity)
        if key in key_set:
            job_counter[key] += 1
    for app in apps:
        moment = app.created_at
        if moment is None:
            continue
        key = _period_key(moment, granularity)
        if key in key_set:
            app_counter[key] += 1

    points = [
        {
            "period": key,
            "label": _period_label(key),
            "job_count": job_counter.get(key, 0),
            "application_count": app_counter.get(key, 0),
        }
        for key in keys
    ]
    return {
        "granularity": granularity,
        "points": points,
        "total_jobs": sum(point["job_count"] for point in points),
        "total_applications": sum(point["application_count"] for point in points),
    }


def build_salary(jobs: Iterable[Job]) -> dict:
    mids = [mid for job in jobs if (mid := _salary_mid(job)) is not None]
    total = len(mids)
    buckets = []
    for label, low, high in SALARY_BUCKETS:
        count = sum(
            1
            for mid in mids
            if (low is None or mid >= low) and (high is None or mid < high)
        )
        buckets.append(
            {"label": label, "min": low, "max": high, "count": count, "ratio": _ratio(count, total)}
        )
    return {
        "buckets": buckets,
        "sample_size": total,
        "avg_salary": round(sum(mids) / total) if total else 0,
        "min_salary": min(mids) if mids else 0,
        "max_salary": max(mids) if mids else 0,
    }


def build_cities(jobs: list[Job], apps: Iterable[Application]) -> dict:
    job_counter: Counter[str] = Counter()
    job_map = {}
    for job in jobs:
        city = job.city or "未填写"
        job_counter[city] += 1
        job_map[job.id] = city
    app_counter: Counter[str] = Counter()
    for app in apps:
        city = job_map.get(app.job_id)
        if city:
            app_counter[city] += 1
    total_jobs = sum(job_counter.values())
    items = [
        {
            "city": city,
            "job_count": count,
            "application_count": app_counter.get(city, 0),
            "ratio": _ratio(count, total_jobs),
        }
        for city, count in job_counter.items()
    ]
    items.sort(key=lambda item: (-item["job_count"], -item["application_count"], item["city"]))
    return {"items": items[:12], "total_jobs": total_jobs, "total_applications": sum(app_counter.values())}


def build_directions(jobs: list[Job]) -> dict:
    counter: Counter[str] = Counter()
    salary_map: dict[str, list[int]] = {}
    for job in jobs:
        direction = job.direction or "其他"
        counter[direction] += 1
        mid = _salary_mid(job)
        if mid:
            salary_map.setdefault(direction, []).append(mid)
    total = sum(counter.values())
    items = [
        {
            "direction": direction,
            "count": count,
            "ratio": _ratio(count, total),
            "avg_salary": round(sum(salary_map[direction]) / len(salary_map[direction]))
            if salary_map.get(direction)
            else 0,
        }
        for direction, count in counter.items()
    ]
    items.sort(key=lambda item: (-item["count"], item["direction"]))
    return {"items": items, "total": total}


def build_funnel(apps: Iterable[Application]) -> dict:
    counter = Counter(app.status for app in apps)
    total = sum(counter.values())
    items = [
        {"status": status, "label": label, "count": counter.get(status, 0), "ratio": _ratio(counter.get(status, 0), total)}
        for status, label in APPLICATION_STATUS
    ]
    return {
        "items": items,
        "total": total,
        "conversion_rate": _ratio(counter.get("hired", 0), total),
    }


def build_top_jobs(jobs: list[Job], apps: Iterable[Application], ent_names: dict[int, str], limit: int = 5) -> list[dict]:
    app_counter = Counter(app.job_id for app in apps)

    def rank_key(job: Job):
        return (-(job.view_count or 0), -app_counter.get(job.id, 0), job.id)

    on_shelf = [job for job in jobs if job.status == "on"]
    pool = on_shelf if len(on_shelf) >= limit else jobs
    ranked = sorted(pool, key=rank_key)

    items: list[dict] = []
    seen: set[tuple[str, int]] = set()
    for job in ranked:
        key = (job.title, job.enterprise_id)
        if key in seen:
            continue
        seen.add(key)
        items.append(
            {
                "id": job.id,
                "title": job.title,
                "enterprise": ent_names.get(job.enterprise_id, "企业"),
                "direction": job.direction,
                "city": job.city,
                "salary": _salary_text(job),
                "view_count": job.view_count or 0,
                "application_count": app_counter.get(job.id, 0),
            }
        )
        if len(items) >= limit:
            break
    return items


def build_skill_cloud_block(jobs: list[Job], top: int) -> dict:
    items, total = extract_skill_cloud(jobs, top=top)
    categories = Counter(item["category"] for item in items)
    return {
        "items": items,
        "total_jobs": total,
        "category_count": dict(categories),
    }


def build_dashboard(db: Session, user: User, granularity: str, periods: int, top: int) -> dict:
    scoped = _scope_data(db, user)
    ent: Enterprise | None = scoped["enterprise"]
    return {
        "role": user.role,
        "scope": scoped["scope"],
        "enterprise": (
            {
                "id": ent.id,
                "name": ent.name,
                "audit_status": ent.audit_status,
                "audit_status_name": {
                    "pending": "待审核",
                    "approved": "已通过",
                    "rejected": "已驳回",
                }.get(ent.audit_status, ent.audit_status),
            }
            if ent is not None
            else None
        ),
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "basis": {
            "jobs": "审核通过岗位（含历史下架的已发布岗位）" if user.role != "enterprise" else "本企业审核通过岗位",
            "applications": "真实投递记录",
            "salary": "岗位薪资区间中值",
        },
        "overview": build_overview(db, user, scoped),
        "job_trend": build_job_trend(scoped["trend_jobs"], scoped["applications"], granularity, periods),
        "salary": build_salary(scoped["jobs"]),
        "cities": build_cities(scoped["jobs"], scoped["applications"]),
        "directions": build_directions(scoped["jobs"]),
        "funnel": build_funnel(scoped["applications"]),
        "top_jobs": build_top_jobs(scoped["jobs"], scoped["applications"], scoped["enterprise_names"]),
        "skill_cloud": build_skill_cloud_block(scoped["jobs"], top),
    }


# ---------------------------------------------------------------------------
# 接口
# ---------------------------------------------------------------------------
@router.get("/stats/dashboard", summary="数据大屏聚合数据（按角色返回）")
def stats_dashboard(
    granularity: str = Query("month", pattern="^(month|quarter)$"),
    periods: int = Query(12, ge=4, le=24),
    top: int = Query(60, ge=10, le=120),
    user: User = Depends(require_roles("student", "enterprise", "admin")),
    db: Session = Depends(get_db),
):
    return ok(build_dashboard(db, user, granularity, periods, top))


@router.get("/stats/overview", summary="核心指标汇总（STT-01）")
def stats_overview(
    user: User = Depends(require_roles("student", "enterprise", "admin")),
    db: Session = Depends(get_db),
):
    scoped = _scope_data(db, user)
    return ok(build_overview(db, user, scoped))


@router.get("/stats/job-trend", summary="岗位数量趋势：按月 / 季度聚合（STT-02）")
def stats_job_trend(
    granularity: str = Query("month", pattern="^(month|quarter)$"),
    periods: int = Query(12, ge=4, le=24),
    user: User = Depends(require_roles("student", "admin")),
    db: Session = Depends(get_db),
):
    scoped = _scope_data(db, user)
    return ok(build_job_trend(scoped["trend_jobs"], scoped["applications"], granularity, periods))


@router.get("/stats/salary-distribution", summary="薪资分布（STT-03）")
def stats_salary(
    user: User = Depends(require_roles("student", "admin")),
    db: Session = Depends(get_db),
):
    scoped = _scope_data(db, user)
    return ok(build_salary(scoped["jobs"]))


@router.get("/stats/city-flow", summary="城市流向（STT-04）")
def stats_cities(
    user: User = Depends(require_roles("student", "admin")),
    db: Session = Depends(get_db),
):
    scoped = _scope_data(db, user)
    return ok(build_cities(scoped["jobs"], scoped["applications"]))


@router.get("/stats/direction-ratio", summary="岗位方向占比（STT-05）")
def stats_directions(
    user: User = Depends(require_roles("student", "admin")),
    db: Session = Depends(get_db),
):
    scoped = _scope_data(db, user)
    return ok(build_directions(scoped["jobs"]))


@router.get("/stats/skill-cloud", summary="JD 技能词云（STT-06）")
def stats_skill_cloud(
    top: int = Query(60, ge=10, le=120),
    user: User = Depends(require_roles("student", "admin")),
    db: Session = Depends(get_db),
):
    scoped = _scope_data(db, user)
    return ok(build_skill_cloud_block(scoped["jobs"], top))


@router.get("/stats/enterprise", summary="本企业相关统计（STT-07）")
def stats_enterprise(
    granularity: str = Query("month", pattern="^(month|quarter)$"),
    periods: int = Query(12, ge=4, le=24),
    top: int = Query(40, ge=10, le=120),
    user: User = Depends(require_roles("enterprise")),
    db: Session = Depends(get_db),
):
    return ok(build_dashboard(db, user, granularity, periods, top))
