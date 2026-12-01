"""清洗往届就业模拟明细数据（V5 分析专区）。

处理 raw_alumni_employment.csv 中的缺失值、异常薪资、城市/专业格式不统一与重复记录，
输出 clean_alumni_employment.csv 和清洗规则记录，供 seed.py 幂等灌入。

运行：
    backend/.venv/Scripts/python.exe backend/scripts/clean_alumni_data.py
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data" / "alumni"
RAW_PATH = DATA_DIR / "raw_alumni_employment.csv"
CLEAN_PATH = DATA_DIR / "clean_alumni_employment.csv"
REPORT_JSON = DATA_DIR / "cleaning_report.json"
REPORT_MD = DATA_DIR / "cleaning_report.md"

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

MAJOR_BASES = [
    "数据科学与大数据技术",
    "计算机科学与技术",
    "软件工程",
    "网络工程",
    "人工智能",
    "信息管理与信息系统",
]

CITY_BASES = [
    "九江",
    "南昌",
    "赣州",
    "上饶",
    "宜春",
    "上海",
    "杭州",
    "南京",
    "苏州",
    "宁波",
    "深圳",
    "广州",
    "东莞",
    "佛山",
    "北京",
    "武汉",
    "成都",
    "长沙",
    "西安",
]

CITY_REGION = {
    "九江": "江西省内",
    "南昌": "江西省内",
    "赣州": "江西省内",
    "上饶": "江西省内",
    "宜春": "江西省内",
    "上海": "长三角",
    "杭州": "长三角",
    "南京": "长三角",
    "苏州": "长三角",
    "宁波": "长三角",
    "深圳": "珠三角",
    "广州": "珠三角",
    "东莞": "珠三角",
    "佛山": "珠三角",
    "北京": "其他地区",
    "武汉": "其他地区",
    "成都": "其他地区",
    "长沙": "其他地区",
    "西安": "其他地区",
}

STATUS_VALUES = {"employed", "further_study", "flexible", "unemployed"}
RELEVANCE_VALUES = {"high", "partial", "low"}
STUDY_VALUES = {"双一流", "普通本科", "境外", "无"}

MISSING_CITY = "未披露"
MISSING_TITLE = "未披露"


def clean_text(value) -> str | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    text = str(value).replace("\u3000", " ").strip()
    text = re.sub(r"\s+", " ", text)
    return text or None


def normalize_major(value) -> str | None:
    text = clean_text(value)
    if not text:
        return None
    for base in MAJOR_BASES:
        if text == base or text.startswith(base):
            return base
    return text


def normalize_city(value) -> str | None:
    text = clean_text(value)
    if not text:
        return None
    if text == "其他城市":
        return text
    if text in CITY_BASES:
        return text
    if text.endswith("市") and text[:-1] in CITY_BASES:
        return text[:-1]
    return text


def main() -> None:
    raw = pd.read_csv(RAW_PATH, comment="#", encoding="utf-8-sig", dtype=str)
    raw.columns = [str(col).strip() for col in raw.columns]
    raw = raw.reindex(columns=COLUMNS)
    raw_rows = len(raw)

    # 1. 文本标准化
    for column in ("student_code", "college", "major", "employment_status", "job_title",
                   "industry", "region", "city", "major_relevant", "study_target",
                   "data_note", "source_batch"):
        raw[column] = raw[column].map(clean_text)

    # 2. 专业与城市归一化
    before_major = raw["major"].copy()
    raw["major"] = raw["major"].map(normalize_major)
    major_normalized = int((before_major.fillna("") != raw["major"].fillna("")).sum())

    before_city = raw["city"].copy()
    raw["city"] = raw["city"].map(normalize_city)
    city_normalized = int((before_city.fillna("") != raw["city"].fillna("")).sum())

    # 3. 数值字段与枚举校验
    raw["grade"] = pd.to_numeric(raw["grade"], errors="coerce")
    status_invalid = ~raw["employment_status"].isin(STATUS_VALUES)
    status_invalid |= raw["employment_status"].isna()
    invalid_status_removed = int(status_invalid.sum())
    raw = raw.loc[~status_invalid].copy()

    # 去重：同一脱敏编号保留缺失字段最少的一行
    raw["_missing"] = raw[COLUMNS].isna().sum(axis=1)
    raw = raw.sort_values(["student_code", "_missing"])
    duplicates_removed = int(raw.duplicated(subset=["student_code"]).sum())
    raw = raw.drop_duplicates(subset=["student_code"], keep="first").drop(columns=["_missing"])

    # 4. 薪资清洗：非数字 / 面议 / 异常值 -> 缺失，就业者按届别+专业中位数填补
    raw["salary_month"] = pd.to_numeric(raw["salary_month"], errors="coerce")
    salary_outlier = (raw["salary_month"] < 2000) | (raw["salary_month"] > 30000)
    salary_outlier &= raw["employment_status"] == "employed"
    raw.loc[salary_outlier, "salary_month"] = pd.NA
    salary_outliers = int(salary_outlier.sum())

    employed_mask = raw["employment_status"] == "employed"
    valid_salary = employed_mask & raw["salary_month"].notna()
    group_median = raw.loc[valid_salary].groupby(["grade", "major"])["salary_month"].median()
    global_median = raw.loc[valid_salary, "salary_month"].median()
    if pd.isna(global_median):
        global_median = 6000
    missing_before = int((employed_mask & raw["salary_month"].isna()).sum())
    for idx in raw.index[employed_mask & raw["salary_month"].isna()]:
        grade = raw.at[idx, "grade"]
        major = raw.at[idx, "major"]
        value = group_median.get((grade, major), global_median)
        raw.at[idx, "salary_month"] = int(round(float(value) / 100) * 100)

    # 非就业者不保留薪资
    raw.loc[~employed_mask, "salary_month"] = pd.NA

    # 5. 就业者字段补全
    for idx in raw.index[employed_mask]:
        city = raw.at[idx, "city"] or MISSING_CITY
        region = raw.at[idx, "region"]
        if region not in {"江西省内", "长三角", "珠三角", "其他地区"}:
            region = CITY_REGION.get(city, "其他地区")
        raw.at[idx, "city"] = city
        raw.at[idx, "region"] = region
        raw.at[idx, "job_title"] = raw.at[idx, "job_title"] or MISSING_TITLE
        raw.at[idx, "industry"] = raw.at[idx, "industry"] or "其他"
        if raw.at[idx, "major_relevant"] not in RELEVANCE_VALUES:
            raw.at[idx, "major_relevant"] = "partial"
        raw.at[idx, "study_target"] = "无"

    # 灵活就业字段补全，但不计薪资
    flexible_mask = raw["employment_status"] == "flexible"
    for idx in raw.index[flexible_mask]:
        city = raw.at[idx, "city"] or MISSING_CITY
        raw.at[idx, "city"] = city
        raw.at[idx, "region"] = CITY_REGION.get(city, raw.at[idx, "region"] or "其他地区")
        raw.at[idx, "job_title"] = raw.at[idx, "job_title"] or "灵活就业"
        raw.at[idx, "industry"] = raw.at[idx, "industry"] or "其他"
        if raw.at[idx, "major_relevant"] not in RELEVANCE_VALUES:
            raw.at[idx, "major_relevant"] = "partial"
        raw.at[idx, "study_target"] = "无"

    # 升学 / 未落实：清空就业相关字段
    study_mask = raw["employment_status"] == "further_study"
    unemployed_mask = raw["employment_status"] == "unemployed"
    for idx in raw.index[study_mask | unemployed_mask]:
        raw.at[idx, "job_title"] = None
        raw.at[idx, "industry"] = None
        raw.at[idx, "region"] = None
        raw.at[idx, "city"] = None
        raw.at[idx, "major_relevant"] = None
        raw.at[idx, "salary_month"] = pd.NA
        if raw.at[idx, "employment_status"] == "unemployed":
            raw.at[idx, "study_target"] = "无"
        elif raw.at[idx, "study_target"] not in STUDY_VALUES:
            raw.at[idx, "study_target"] = "普通本科"

    # 6. 固定说明字段
    raw["data_note"] = "模拟构造，仅用于课程演示"
    raw["source_batch"] = raw["source_batch"].fillna("ALUMNI-2026-12-01")
    raw["college"] = raw["college"].fillna("计算机与大数据科学学院")
    raw["grade"] = raw["grade"].astype(int)
    raw["salary_month"] = raw["salary_month"].round().astype("Int64")

    # 7. 输出干净 CSV
    clean = raw[COLUMNS].copy()
    clean.to_csv(CLEAN_PATH, index=False, encoding="utf-8-sig", na_rep="")

    status_counts = clean["employment_status"].value_counts().to_dict()
    grade_counts = clean["grade"].value_counts().sort_index().to_dict()
    report = {
        "raw_rows": raw_rows,
        "clean_rows": len(clean),
        "duplicates_removed": duplicates_removed,
        "invalid_status_removed": invalid_status_removed,
        "major_normalized": major_normalized,
        "city_normalized": city_normalized,
        "salary_outliers_fixed": salary_outliers,
        "salary_missing_imputed": missing_before,
        "status_counts": status_counts,
        "grade_counts": {str(k): int(v) for k, v in grade_counts.items()},
        "avg_salary": round(float(clean.loc[clean["employment_status"] == "employed", "salary_month"].mean()), 2),
        "note": "模拟构造，仅用于课程演示；不含真实学生身份信息。",
    }
    REPORT_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    rule_lines = [
        "# 往届就业模拟数据 · 清洗规则记录",
        "",
        "> 数据为模拟构造，仅用于课程演示；不含真实学生身份信息。",
        "",
        "## 处理结果",
        "",
        "| 指标 | 数值 |",
        "|---|---|",
        f"| 原始行数 | {raw_rows} |",
        f"| 清洗后行数 | {len(clean)} |",
        f"| 重复记录剔除 | {duplicates_removed} |",
        f"| 非法去向状态剔除 | {invalid_status_removed} |",
        f"| 专业名称归一化 | {major_normalized} |",
        f"| 城市名称归一化 | {city_normalized} |",
        f"| 异常薪资修正 | {salary_outliers} |",
        f"| 缺失薪资填补 | {missing_before} |",
        f"| 就业者平均月薪 | {report['avg_salary']} 元 |",
        "",
        "## 清洗规则",
        "",
        "1. **文本标准化**：去除首尾空白、全角空格与连续空格，空字符串转缺失值。",
        "2. **专业归一化**：将「计算机科学与技术（专升本）」「软件工程（嵌入式）」等写法归并到 6 个标准专业。",
        "3. **城市归一化**：去掉「九江市 / 上海市」等「市」后缀，统一到标准城市名；缺失城市填「未披露」。",
        "4. **薪资清洗**：非数字、「面议」、0、负数及 2000–30000 元之外的值视为异常；就业者按「届别 + 专业」中位数填补，非就业者不保留薪资。",
        "5. **重复处理**：按脱敏编号去重，保留缺失字段更少的一行。",
        "6. **枚举校验**：去向仅保留 employed / further_study / flexible / unemployed；对口度仅保留 high / partial / low。",
        "7. **字段补全**：就业者补全岗位、行业、地区、对口度；升学与未落实清空就业相关字段。",
        "",
        f"## 清洗后分布",
        "",
        f"- 去向：{status_counts}",
        f"- 届别：{report['grade_counts']}",
    ]
    REPORT_MD.write_text("\n".join(rule_lines) + "\n", encoding="utf-8")

    print(f"清洗完成: {CLEAN_PATH}（{len(clean)} 行）")
    print(f"规则记录: {REPORT_MD}")
    print(f"重复 {duplicates_removed} 行；异常薪资 {salary_outliers} 行；缺失薪资填补 {missing_before} 行")


if __name__ == "__main__":
    main()
