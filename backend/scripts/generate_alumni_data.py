"""生成往届就业模拟明细数据（V5 分析专区）。

数据不是任何真实毕业生记录，字段结构与分布参考学校公开就业质量报告的统计特征构造，
仅用于课程项目演示。生成结果包含刻意注入的脏数据，供 clean_alumni_data.py 清洗。

运行：
    backend/.venv/Scripts/python.exe backend/scripts/generate_alumni_data.py
"""
from __future__ import annotations

import json
import random
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[1]
OUT_DIR = BASE_DIR / "data" / "alumni"
RAW_PATH = OUT_DIR / "raw_alumni_employment.csv"
REPORT_PATH = OUT_DIR / "generation_report.json"

RANDOM_SEED = 20261201
BATCH = "ALUMNI-2026-12-01"
PER_MAJOR = 60
GRADES = [2021, 2022, 2023, 2024, 2025]
MAJORS = [
    "数据科学与大数据技术",
    "计算机科学与技术",
    "软件工程",
    "网络工程",
    "人工智能",
    "信息管理与信息系统",
]

GRADE_ANCHORS = {
    2021: {"placement": 0.84, "study": 0.18, "flexible": 0.05},
    2022: {"placement": 0.81, "study": 0.21, "flexible": 0.05},
    2023: {"placement": 0.82, "study": 0.23, "flexible": 0.05},
    2024: {"placement": 0.85, "study": 0.26, "flexible": 0.06},
    2025: {"placement": 0.86, "study": 0.29, "flexible": 0.06},
}

MAJOR_PROFILE = {
    "数据科学与大数据技术": {
        "base_salary": 6500,
        "placement_adj": 0.01,
        "study_factor": 1.10,
        "industry": [("IT 互联网", 0.60), ("制造业", 0.10), ("教育", 0.08), ("金融", 0.14), ("其他", 0.08)],
        "titles": ["数据分析师", "大数据开发工程师", "数据挖掘工程师", "数据运营专员"],
        "relevance": [("high", 0.62), ("partial", 0.22), ("low", 0.16)],
    },
    "计算机科学与技术": {
        "base_salary": 6200,
        "placement_adj": 0.00,
        "study_factor": 1.00,
        "industry": [("IT 互联网", 0.64), ("制造业", 0.12), ("教育", 0.07), ("金融", 0.09), ("其他", 0.08)],
        "titles": ["Java 开发工程师", "后端开发工程师", "全栈开发工程师", "技术支持工程师"],
        "relevance": [("high", 0.55), ("partial", 0.24), ("low", 0.21)],
    },
    "软件工程": {
        "base_salary": 6400,
        "placement_adj": 0.00,
        "study_factor": 0.95,
        "industry": [("IT 互联网", 0.68), ("制造业", 0.10), ("教育", 0.06), ("金融", 0.09), ("其他", 0.07)],
        "titles": ["软件开发工程师", "前端开发工程师", "测试开发工程师", "实施工程师"],
        "relevance": [("high", 0.58), ("partial", 0.23), ("low", 0.19)],
    },
    "网络工程": {
        "base_salary": 5600,
        "placement_adj": -0.02,
        "study_factor": 0.85,
        "industry": [("IT 互联网", 0.52), ("制造业", 0.18), ("教育", 0.08), ("金融", 0.07), ("其他", 0.15)],
        "titles": ["网络工程师", "运维工程师", "网络安全工程师", "系统集成工程师"],
        "relevance": [("high", 0.48), ("partial", 0.26), ("low", 0.26)],
    },
    "人工智能": {
        "base_salary": 6800,
        "placement_adj": 0.01,
        "study_factor": 1.15,
        "industry": [("IT 互联网", 0.62), ("制造业", 0.12), ("教育", 0.10), ("金融", 0.08), ("其他", 0.08)],
        "titles": ["算法工程师", "机器学习工程师", "NLP 算法工程师", "算法助理"],
        "relevance": [("high", 0.58), ("partial", 0.23), ("low", 0.19)],
    },
    "信息管理与信息系统": {
        "base_salary": 5400,
        "placement_adj": -0.01,
        "study_factor": 0.90,
        "industry": [("IT 互联网", 0.38), ("制造业", 0.16), ("教育", 0.12), ("金融", 0.14), ("其他", 0.20)],
        "titles": ["数据分析助理", "产品运营专员", "信息化专员", "实施顾问"],
        "relevance": [("high", 0.42), ("partial", 0.28), ("low", 0.30)],
    },
}

REGION_WEIGHTS = {
    2021: [("江西省内", 0.62), ("长三角", 0.19), ("珠三角", 0.11), ("其他地区", 0.08)],
    2022: [("江西省内", 0.60), ("长三角", 0.20), ("珠三角", 0.12), ("其他地区", 0.08)],
    2023: [("江西省内", 0.58), ("长三角", 0.21), ("珠三角", 0.12), ("其他地区", 0.09)],
    2024: [("江西省内", 0.56), ("长三角", 0.22), ("珠三角", 0.13), ("其他地区", 0.09)],
    2025: [("江西省内", 0.55), ("长三角", 0.23), ("珠三角", 0.13), ("其他地区", 0.09)],
}

CITY_WEIGHTS = {
    "江西省内": [("九江", 0.42), ("南昌", 0.35), ("赣州", 0.10), ("上饶", 0.07), ("宜春", 0.06)],
    "长三角": [("上海", 0.35), ("杭州", 0.25), ("南京", 0.20), ("苏州", 0.12), ("宁波", 0.08)],
    "珠三角": [("深圳", 0.45), ("广州", 0.30), ("东莞", 0.15), ("佛山", 0.10)],
    "其他地区": [("北京", 0.30), ("武汉", 0.20), ("成都", 0.15), ("长沙", 0.15), ("西安", 0.10), ("其他城市", 0.10)],
}

MAJOR_DIRTY_MAP = {
    "数据科学与大数据技术": "数据科学与大数据技术 ",
    "计算机科学与技术": "计算机科学与技术（专升本）",
    "软件工程": "软件工程（嵌入式）",
    "网络工程": "网络工程  ",
    "人工智能": "人工智能 ",
    "信息管理与信息系统": "信息管理与信息系统（中外合作）",
}

COLUMNS = [
    "student_code",
    "grade",
    "college",
    "major",
    "employment_status",
    "job_title",
    "industry",
    "region",
    "city",
    "salary_month",
    "major_relevant",
    "study_target",
    "data_note",
    "source_batch",
]


def weighted(rng: random.Random, pairs: list[tuple[str, float]]) -> str:
    return rng.choices([name for name, _ in pairs], weights=[weight for _, weight in pairs], k=1)[0]


def allocate_statuses(rng: random.Random, grade: int, major: str) -> list[str]:
    anchor = GRADE_ANCHORS[grade]
    profile = MAJOR_PROFILE[major]
    placement = min(0.90, max(0.74, anchor["placement"] + profile["placement_adj"]))
    study_rate = min(0.36, max(0.10, anchor["study"] * profile["study_factor"]))
    flexible_rate = anchor["flexible"]

    study_n = round(PER_MAJOR * study_rate)
    flexible_n = max(2, round(PER_MAJOR * flexible_rate))
    unemployed_n = max(4, PER_MAJOR - round(PER_MAJOR * placement))
    employed_n = PER_MAJOR - study_n - flexible_n - unemployed_n
    if employed_n < 12:
        deficit = 12 - employed_n
        study_n = max(4, study_n - deficit // 2)
        flexible_n = max(2, flexible_n - (deficit - deficit // 2))
        employed_n = PER_MAJOR - study_n - flexible_n - unemployed_n

    statuses = (
        ["employed"] * employed_n
        + ["further_study"] * study_n
        + ["flexible"] * flexible_n
        + ["unemployed"] * unemployed_n
    )
    # 极端情况下补齐或截断，保证每个专业每届恰好 PER_MAJOR 条
    while len(statuses) < PER_MAJOR:
        statuses.append("employed")
    statuses = statuses[:PER_MAJOR]
    rng.shuffle(statuses)
    return statuses


def make_row(rng: random.Random, grade: int, major: str, seq: int, status: str) -> dict:
    profile = MAJOR_PROFILE[major]
    row = {
        "student_code": f"A{grade}{seq:04d}",
        "grade": grade,
        "college": "计算机与大数据科学学院",
        "major": major,
        "employment_status": status,
        "job_title": None,
        "industry": None,
        "region": None,
        "city": None,
        "salary_month": None,
        "major_relevant": None,
        "study_target": "无",
        "data_note": "模拟构造，仅用于课程演示",
        "source_batch": BATCH,
    }

    if status == "employed":
        uplift = {2021: 0, 2022: 200, 2023: 450, 2024: 650, 2025: 850}[grade]
        salary = int(rng.gauss(profile["base_salary"] + uplift, 1100) // 100 * 100)
        row["salary_month"] = max(4500, min(12000, salary))
        row["industry"] = weighted(rng, profile["industry"])
        row["region"] = weighted(rng, REGION_WEIGHTS[grade])
        row["city"] = weighted(rng, CITY_WEIGHTS[row["region"]])
        row["job_title"] = rng.choice(profile["titles"])
        row["major_relevant"] = weighted(rng, profile["relevance"])
    elif status == "flexible":
        row["industry"] = "其他"
        row["region"] = weighted(rng, REGION_WEIGHTS[grade])
        row["city"] = weighted(rng, CITY_WEIGHTS[row["region"]])
        row["job_title"] = rng.choice(["自由职业", "灵活就业", "自媒体运营", "兼职开发"])
        row["major_relevant"] = rng.choice(["partial", "low"])
    elif status == "further_study":
        row["study_target"] = weighted(
            rng, [("双一流", 0.25), ("普通本科", 0.55), ("境外", 0.20)]
        )

    return row


def inject_dirty(raw: pd.DataFrame, rng: random.Random) -> tuple[pd.DataFrame, dict]:
    raw = raw.copy()
    raw["salary_month"] = raw["salary_month"].astype(object)
    employed_idx = raw.index[raw["employment_status"] == "employed"].tolist()
    all_idx = raw.index.tolist()
    dirty_total = max(1, round(len(raw) * 0.06))
    selected = rng.sample(all_idx, dirty_total)
    counts = {
        "salary": 0,
        "city": 0,
        "job_title": 0,
        "major": 0,
        "whitespace": 0,
        "duplicated": 0,
    }

    for order, idx in enumerate(selected):
        kind = order % 5
        if kind == 0 and idx in employed_idx:
            raw.at[idx, "salary_month"] = rng.choice([99999, -100, "", "面议", 0])
            counts["salary"] += 1
        elif kind == 1:
            city = raw.at[idx, "city"]
            if isinstance(city, str) and city:
                raw.at[idx, "city"] = city + ("市" if not city.endswith("市") else "")
            counts["city"] += 1
        elif kind == 2:
            raw.at[idx, "job_title"] = rng.choice(["", "  ", None])
            counts["job_title"] += 1
        elif kind == 3:
            base_major = raw.at[idx, "major"]
            raw.at[idx, "major"] = MAJOR_DIRTY_MAP.get(base_major, base_major)
            counts["major"] += 1
        else:
            city = raw.at[idx, "city"]
            if isinstance(city, str) and city:
                raw.at[idx, "city"] = "\u3000" + city + " "
            counts["whitespace"] += 1

    # 额外生成少量完全重复行（编号重复），供清洗脚本去重
    duplicate_n = max(1, round(len(raw) * 0.02))
    duplicates = raw.sample(n=duplicate_n, random_state=RANDOM_SEED + 1)
    raw = pd.concat([raw, duplicates], ignore_index=True)
    counts["duplicated"] = duplicate_n
    raw = raw.sample(frac=1, random_state=RANDOM_SEED + 2).reset_index(drop=True)
    return raw, counts


def main() -> None:
    rng = random.Random(RANDOM_SEED)
    rows: list[dict] = []
    for grade in GRADES:
        seq = 0
        for major in MAJORS:
            statuses = allocate_statuses(rng, grade, major)
            for status in statuses:
                seq += 1
                rows.append(make_row(rng, grade, major, seq, status))

    clean = pd.DataFrame(rows, columns=COLUMNS)
    raw, dirty_counts = inject_dirty(clean, rng)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    # 原始文件首行加数据说明，清洗脚本读取时按 comment="#" 跳过
    with RAW_PATH.open("w", encoding="utf-8-sig", newline="") as handle:
        handle.write("# 模拟构造数据，仅用于课程演示；不含真实学生身份信息。\n")
        raw.to_csv(handle, index=False)

    status_counts = clean["employment_status"].value_counts().to_dict()
    report = {
        "batch": BATCH,
        "random_seed": RANDOM_SEED,
        "grades": GRADES,
        "majors": MAJORS,
        "per_major_per_grade": PER_MAJOR,
        "clean_rows": len(clean),
        "raw_rows": len(raw),
        "status_counts": status_counts,
        "dirty_counts": dirty_counts,
        "note": "模拟构造，仅用于课程演示；不含真实学生身份信息。",
    }
    REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"已生成原始数据: {RAW_PATH}（{len(raw)} 行，含脏数据）")
    print(f"已生成生成报告: {REPORT_PATH}")
    print(f"原始干净记录: {len(clean)} 行；去向分布: {status_counts}")


if __name__ == "__main__":
    main()
