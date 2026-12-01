"""岗位推荐（V5）：专业 + 意向城市 + 意向方向 + 薪资期望的规则打分。

规则透明、可解释，适合答辩说明；不使用黑盒模型。
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_roles
from app.core.job_view import get_student_profile, job_brief
from app.core.response import ok
from app.models.application import Application
from app.models.enterprise import Enterprise
from app.models.favorite import Favorite
from app.models.job import Job
from app.models.user import User

router = APIRouter(tags=["岗位推荐"])

# 专业 → 对口方向（与 category 字典保持同一套名称）
MAJOR_DIRECTION_HINTS = {
    "数据科学与大数据技术": {"数据分析", "算法工程师", "后端开发"},
    "计算机科学与技术": {"后端开发", "算法工程师", "测试开发", "运维与部署"},
    "软件工程": {"后端开发", "前端开发", "测试开发"},
    "网络工程": {"运维与部署", "测试开发", "后端开发"},
    "人工智能": {"算法工程师", "数据分析", "后端开发"},
    "信息管理与信息系统": {"产品经理", "数据分析", "运维与部署"},
}

REASON_DIRECTION = "方向匹配"
REASON_CITY = "城市匹配"
REASON_SALARY = "薪资匹配"
REASON_MAJOR = "专业相关"
REASON_INTERN = "实习优先"
REASON_FRESH = "最新岗位"


def _salary_overlap(job: Job, profile) -> bool:
    expect_min = profile.salary_expect_min
    expect_max = profile.salary_expect_max
    if expect_min is None and expect_max is None:
        return False
    job_min = job.salary_min if job.salary_min is not None else job.salary_max
    job_max = job.salary_max if job.salary_max is not None else job.salary_min
    if job_min is None and job_max is None:
        return False
    job_min = job_min or 0
    job_max = job_max or job_min
    low = expect_min if expect_min is not None else 0
    high = expect_max if expect_max is not None else 10**9
    return job_max >= low and job_min <= high


def score_job(job: Job, profile) -> tuple[int, list[str]]:
    score = 0
    reasons: list[str] = []

    if profile.intend_direction and job.direction == profile.intend_direction:
        score += 40
        reasons.append(REASON_DIRECTION)

    if profile.intend_city and job.city == profile.intend_city:
        score += 30
        reasons.append(REASON_CITY)

    if _salary_overlap(job, profile):
        score += 15
        reasons.append(REASON_SALARY)

    hints = MAJOR_DIRECTION_HINTS.get((profile.major or "").strip(), set())
    if job.direction in hints:
        score += 12
        reasons.append(REASON_MAJOR)

    # 在校生（入学年份近 3 年）优先推荐实习岗位
    grade = (profile.grade or "").strip()
    if grade.isdigit() and int(grade) >= 2023 and job.job_type == "internship":
        score += 8
        reasons.append(REASON_INTERN)

    return score, reasons


@router.get("/student/recommendations", summary="学生首页岗位推荐（规则匹配）")
def recommendations(
    limit: int = Query(6, ge=1, le=12),
    user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
):
    profile = get_student_profile(db, user.id)

    rows = db.execute(
        select(Job, Enterprise)
        .join(Enterprise, Job.enterprise_id == Enterprise.id)
        .where(Job.audit_status == "approved", Job.status == "on")
        .order_by(Job.published_at.desc(), Job.id.desc())
    ).all()

    applied_ids: set[int] = set()
    favorite_ids: set[int] = set()
    if profile is not None:
        applied_ids = set(
            db.scalars(
                select(Application.job_id).where(Application.student_id == profile.id)
            ).all()
        )
        favorite_ids = set(
            db.scalars(
                select(Favorite.job_id).where(Favorite.student_id == profile.id)
            ).all()
        )

    candidates: list[tuple[int, int, list[str], Job, Enterprise]] = []
    fallback: list[tuple[Job, Enterprise]] = []
    for job, ent in rows:
        if job.id in applied_ids:
            continue
        fallback.append((job, ent))
        if profile is None:
            continue
        score, reasons = score_job(job, profile)
        candidates.append((score, job.id, reasons, job, ent))

    candidates.sort(key=lambda item: (-item[0], -item[1]))
    selected: list[tuple[int, list[str], Job, Enterprise]] = [
        (score, reasons, job, ent) for score, _, reasons, job, ent in candidates[:limit]
    ]

    if len(selected) < limit:
        picked = {job.id for _, _, job, _ in selected}
        for job, ent in fallback:
            if len(selected) >= limit:
                break
            if job.id in picked:
                continue
            selected.append((0, [], job, ent))

    items = []
    for score, reasons, job, ent in selected:
        item = job_brief(
            job,
            ent,
            is_favorite=job.id in favorite_ids,
            application_status=None,
        )
        item["match_score"] = score
        item["match_reasons"] = reasons or [REASON_FRESH]
        items.append(item)

    basis = []
    if profile is not None:
        if profile.intend_direction:
            basis.append(f"意向方向：{profile.intend_direction}")
        if profile.intend_city:
            basis.append(f"意向城市：{profile.intend_city}")
        if profile.salary_expect_min or profile.salary_expect_max:
            basis.append(
                f"薪资期望：{profile.salary_expect_min or '—'}-{profile.salary_expect_max or '—'} 元"
            )
        if profile.major:
            basis.append(f"专业：{profile.major}")

    return ok(
        {
            "items": items,
            "basis": basis,
            "profile_ready": bool(profile and profile.intend_direction),
            "hint": (
                "按「意向方向 + 意向城市 + 薪资期望 + 专业对口」加权排序，已投递岗位自动排除"
                if profile
                else "完善求职意向后可获得更精准的推荐"
            ),
        }
    )
