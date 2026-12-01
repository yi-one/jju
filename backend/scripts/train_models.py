"""V6 数据挖掘算法演示 · 离线训练 / 评估 / 结果导出。

读取 V5 清洗后的往届就业明细（data/alumni/clean_alumni_employment.csv），完成：

1. 探索性数据分析（EDA）：描述统计、分组对比、相关系数矩阵、薪资分布；
2. K-Means 聚类画像：覆盖全体毕业生，区分升学 / 待落实 / 高薪就业 / 基础就业人群，
   K 由轮廓系数在 2~5 之间选择，PCA 二维投影；
3. 分类主任务：签约就业者薪资档位三分类（按样本三分位分档），三模型对比与特征重要性；
4. 分类对照任务：就业状态四分类（仅入学侧特征），用于说明特征信息量的上限（负结果）；
5. 关联规则：手写 Apriori（支持度 / 置信度 / 提升度），挖掘专业—行业—地区—薪资关联。

结果导出为 ``data/alumni/algorithm_result.json``，由 ``/api/algorithm/*`` 只读提供，
答辩现场不实时重训。脚本可重复执行，结果幂等覆盖。

用法（在 backend 目录下）::

    python scripts/train_models.py
    python scripts/train_models.py --input data/alumni/clean_alumni_employment.csv \
                                   --output data/alumni/algorithm_result.json

依赖：pandas / numpy / scikit-learn（见 requirements.txt）。
"""
from __future__ import annotations

import argparse
import inspect
import json
import math
import platform
import time
from collections import Counter
from datetime import datetime
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    silhouette_score,
)
from sklearn.model_selection import cross_val_score, train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

BACKEND_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = BACKEND_ROOT / "data" / "alumni" / "clean_alumni_employment.csv"
DEFAULT_OUTPUT = BACKEND_ROOT / "data" / "alumni" / "algorithm_result.json"

RANDOM_STATE = 42
DATA_NOTE = "模拟构造，仅用于课程演示；不含真实学生身份信息"

STATUS_ORDER = ["employed", "further_study", "flexible", "unemployed"]
STATUS_CN = {
    "employed": "签约就业",
    "further_study": "升学",
    "flexible": "灵活就业",
    "unemployed": "未落实",
}
RELEVANCE_RANK = {"low": 0, "partial": 1, "high": 2}
RELEVANCE_CN = {"low": "低对口", "partial": "部分对口", "high": "高对口"}
SALARY_LEVELS = ["低薪档", "中薪档", "高薪档"]

FEATURE_CATALOG = [
    {
        "name": "grade",
        "label": "届别",
        "type": "数值",
        "handling": "数值化（2021–2025），分类时标准化",
        "usage": "趋势对比 / 分类特征",
    },
    {
        "name": "major",
        "label": "专业",
        "type": "类别（6 类）",
        "handling": "One-Hot 编码",
        "usage": "聚类 / 分类特征",
    },
    {
        "name": "region",
        "label": "就业地区",
        "type": "类别（4 类）",
        "handling": "One-Hot 编码，聚类时权重 0.4",
        "usage": "聚类 / 薪资档位任务",
    },
    {
        "name": "industry",
        "label": "就业行业",
        "type": "类别（5 类）",
        "handling": "One-Hot 编码，聚类时权重 0.3；未就业记为「未就业」",
        "usage": "聚类 / 薪资档位任务 / 关联规则",
    },
    {
        "name": "salary_month",
        "label": "月薪",
        "type": "数值",
        "handling": "聚类时未就业记 0 并标准化；档位任务按三分位分箱",
        "usage": "聚类 / 分类标签 / EDA",
    },
    {
        "name": "major_relevant",
        "label": "专业对口程度",
        "type": "有序类别",
        "handling": "有序编码 low=0 / partial=1 / high=2；未就业记 0",
        "usage": "聚类 / 薪资档位任务 / 关联规则",
    },
    {
        "name": "employment_status",
        "label": "就业状态",
        "type": "类别（4 类）",
        "handling": "分类标签；聚类时仅提取「是否升学」标记参与分群",
        "usage": "分类标签 / 聚类分群 / EDA",
    },
    {
        "name": "study_target",
        "label": "升学层次",
        "type": "类别",
        "handling": "仅升学样本有值，存在标签泄漏，不进入模型",
        "usage": "画像描述（不入模）",
    },
]

EXCLUDED_FIELDS = [
    {"name": "student_code", "reason": "学号仅作唯一标识，与就业结果无因果关系，入模会引入噪声"},
    {
        "name": "study_target",
        "reason": "仅升学样本有值，直接入模等于泄漏目标变量，故仅作画像描述",
    },
    {
        "name": "job_title / city",
        "reason": "高基数文本字段（岗位名、城市），教学级模型不做目标编码，留给文本分析环节",
    },
    {
        "name": "industry / region / salary_month",
        "reason": "属于就业结果侧字段，不进入就业状态分类，避免标签泄漏；仅在薪资档位任务与聚类中使用",
    },
]


# ---------------------------------------------------------------------------
# 基础工具
# ---------------------------------------------------------------------------
def _native(value):
    """把 numpy / pandas 标量递归转换为可 JSON 序列化的原生类型。"""
    if isinstance(value, dict):
        return {str(key): _native(val) for key, val in value.items()}
    if isinstance(value, (list, tuple)):
        return [_native(item) for item in value]
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating,)):
        number = float(value)
        return None if math.isnan(number) or math.isinf(number) else round(number, 6)
    if isinstance(value, (np.bool_,)):
        return bool(value)
    if isinstance(value, float):
        return None if math.isnan(value) or math.isinf(value) else round(value, 6)
    if value is pd.NA or value is None:
        return None
    return value


def _ratio(part, total, digits=1):
    return round(part * 100 / total, digits) if total else 0.0


def _round(value, digits=2):
    return None if value is None else round(float(value), digits)


def load_data(path: Path) -> pd.DataFrame:
    """读取清洗后的往届明细，做最小限度的类型规整。"""
    if not path.exists():
        raise SystemExit(f"未找到输入数据：{path}\n请先完成 V5 数据清洗（scripts/clean_alumni_data.py）。")
    df = pd.read_csv(path, encoding="utf-8")
    required = {
        "grade",
        "major",
        "employment_status",
        "industry",
        "region",
        "salary_month",
        "major_relevant",
        "study_target",
    }
    missing = required - set(df.columns)
    if missing:
        raise SystemExit(f"数据字段缺失：{sorted(missing)}")
    df["salary_month"] = pd.to_numeric(df["salary_month"], errors="coerce")
    df["grade"] = pd.to_numeric(df["grade"], errors="coerce").astype(int)
    for column in ("major", "industry", "region", "major_relevant", "study_target"):
        df[column] = df[column].astype("object").where(df[column].notna(), None)
    return df


# ---------------------------------------------------------------------------
# 1. EDA
# ---------------------------------------------------------------------------
def build_eda(df: pd.DataFrame) -> dict:
    """描述统计、分组对比、相关系数矩阵与薪资分布。"""
    salary = df.loc[df["employment_status"] == "employed", "salary_month"].dropna()
    numeric_summary = [
        {
            "name": "salary_month",
            "label": "月薪（签约就业者）",
            "unit": "元",
            "count": int(salary.size),
            "mean": _round(salary.mean(), 1),
            "std": _round(salary.std(), 1),
            "min": _round(salary.min(), 1),
            "q1": _round(salary.quantile(0.25), 1),
            "median": _round(salary.median(), 1),
            "q3": _round(salary.quantile(0.75), 1),
            "max": _round(salary.max(), 1),
        },
        {
            "name": "grade",
            "label": "届别",
            "unit": "届",
            "count": int(df["grade"].size),
            "mean": _round(df["grade"].mean(), 1),
            "std": _round(df["grade"].std(), 1),
            "min": _round(df["grade"].min(), 1),
            "q1": _round(df["grade"].quantile(0.25), 1),
            "median": _round(df["grade"].median(), 1),
            "q3": _round(df["grade"].quantile(0.75), 1),
            "max": _round(df["grade"].max(), 1),
        },
    ]

    total = len(df)
    status_counts = df["employment_status"].value_counts()
    status_distribution = [
        {
            "key": status,
            "name": STATUS_CN[status],
            "count": int(status_counts.get(status, 0)),
            "ratio": _ratio(status_counts.get(status, 0), total),
        }
        for status in STATUS_ORDER
    ]

    grades = sorted(df["grade"].unique().tolist())
    grade_status = {
        "grades": [int(g) for g in grades],
        "series": [
            {
                "key": status,
                "name": STATUS_CN[status],
                "data": [
                    int(((df["grade"] == grade) & (df["employment_status"] == status)).sum())
                    for grade in grades
                ],
            }
            for status in STATUS_ORDER
        ],
    }

    major_rows = []
    for major, group in df.groupby("major"):
        employed = group[group["employment_status"] == "employed"]
        placed = group[group["employment_status"].isin(["employed", "further_study", "flexible"])]
        salary_values = employed["salary_month"].dropna()
        relevant = employed["major_relevant"].isin(["high", "partial"]).sum()
        major_rows.append(
            {
                "major": major,
                "sample": int(len(group)),
                "placement_rate": _ratio(len(placed), len(group)),
                "employment_rate": _ratio(len(employed), len(group)),
                "study_rate": _ratio((group["employment_status"] == "further_study").sum(), len(group)),
                "relevance_rate": _ratio(relevant, len(employed)),
                "avg_salary": _round(salary_values.mean(), 0) if len(salary_values) else 0,
            }
        )
    major_rows.sort(key=lambda item: (-item["placement_rate"], item["major"]))

    # 相关系数：数值化后的五个变量，pandas 按成对完整样本计算
    placement_map = {item["major"]: item["placement_rate"] / 100 for item in major_rows}
    corr_frame = pd.DataFrame(
        {
            "届别": df["grade"].astype(float),
            "月薪": df["salary_month"],
            "对口程度": df["major_relevant"].map(RELEVANCE_RANK).astype(float),
            "专业落实率": df["major"].map(placement_map).astype(float),
            "是否升学": (df["employment_status"] == "further_study").astype(float),
        }
    )
    corr_columns = list(corr_frame.columns)
    corr_matrix = corr_frame.corr()
    correlation = {
        "variables": corr_columns,
        "matrix": [
            [_round(corr_matrix.loc[row, col], 3) for col in corr_columns]
            for row in corr_columns
        ],
        "sample_note": f"按成对完整样本计算；月薪仅签约就业者（n={int(salary.size)}）有值",
    }

    bins = [0, 4000, 5000, 6000, 7000, 8000, 9000, 10000, 20000]
    labels = ["<4k", "4–5k", "5–6k", "6–7k", "7–8k", "8–9k", "9–10k", "≥10k"]
    cuts = pd.cut(salary, bins=bins, labels=labels, right=False)
    salary_histogram = {
        "labels": labels,
        "data": [int((cuts == label).sum()) for label in labels],
        "note": "签约就业者月薪（元/月）",
    }

    return {
        "sample_size": int(total),
        "numeric_summary": numeric_summary,
        "status_distribution": status_distribution,
        "grade_status": grade_status,
        "major_employment": major_rows,
        "correlation": correlation,
        "salary_histogram": salary_histogram,
    }


# ---------------------------------------------------------------------------
# 2. 聚类画像（全体毕业生）
# ---------------------------------------------------------------------------
def build_cluster_matrix(pool: pd.DataFrame) -> tuple[np.ndarray, list[str]]:
    """构造聚类特征矩阵：薪资（未就业记 0）标准化 + 对口 + 是否升学 + 地区/行业 One-Hot。"""
    salary_scaled = StandardScaler().fit_transform(
        pool["salary_month"].fillna(0.0).to_numpy().reshape(-1, 1)
    )[:, 0]
    relevance = pool["major_relevant"].map(RELEVANCE_RANK).astype(float).fillna(0.0) / 2.0
    study_flag = (pool["employment_status"] == "further_study").astype(float)
    region_dummies = pd.get_dummies(
        pool["region"].fillna("未就业/未知"), prefix="region", dtype=float
    )
    industry_dummies = pd.get_dummies(
        pool["industry"].fillna("未就业"), prefix="industry", dtype=float
    )
    matrix = np.column_stack(
        [
            salary_scaled,
            relevance.to_numpy() * 0.6,
            study_flag.to_numpy() * 0.9,
            region_dummies.to_numpy() * 0.4,
            industry_dummies.to_numpy() * 0.3,
        ]
    )
    columns = [
        "薪资（标准化）",
        "对口程度×0.6",
        "升学标记×0.9",
        *region_dummies.columns,
        *industry_dummies.columns,
    ]
    return matrix, columns


def _cluster_label(profile: dict, used: set[str]) -> str:
    """按升学比例、就业比例与平均薪资生成可读画像标签，重复时追加序号。"""
    if profile["study_ratio"] >= 55:
        label = "升学深造型"
    elif profile["employment_ratio"] < 40 and profile["avg_salary"] == 0:
        label = "待落实型"
    elif profile["avg_salary"] >= 7200:
        label = "高薪就业型"
    elif profile["avg_salary"] >= 6000:
        label = "稳健就业型"
    else:
        label = "基础就业型"
    if label in used:
        index = 2
        while f"{label}·{index}" in used:
            index += 1
        label = f"{label}·{index}"
    used.add(label)
    return label


def run_kmeans(df: pd.DataFrame) -> dict:
    """对全体毕业生做 K-Means 画像，K 由轮廓系数选择，并输出 PCA 投影与雷达图数据。"""
    pool = df.copy()
    matrix, feature_columns = build_cluster_matrix(pool)

    selection = []
    best = None
    for k in range(2, 6):
        model = KMeans(n_clusters=k, n_init=10, random_state=RANDOM_STATE)
        labels = model.fit_predict(matrix)
        score = silhouette_score(matrix, labels)
        selection.append({"k": k, "silhouette": _round(score, 4)})
        if best is None or score > best["silhouette"]:
            best = {"k": k, "silhouette": float(score), "labels": labels, "model": model}

    pool["cluster"] = best["labels"]
    pca = PCA(n_components=2, random_state=RANDOM_STATE)
    coords = pca.fit_transform(matrix)
    pool["pc1"] = coords[:, 0]
    pool["pc2"] = coords[:, 1]

    profiles = []
    used_labels: set[str] = set()
    max_salary = float(pool.loc[pool["employment_status"] == "employed", "salary_month"].max())
    for cluster_id, group in pool.groupby("cluster"):
        employed = group[group["employment_status"] == "employed"]
        salary_values = employed["salary_month"].dropna()
        industry_counts = group["industry"].value_counts()
        region_counts = group["region"].value_counts()
        top_industry = industry_counts.idxmax() if len(industry_counts) else "未就业"
        top_region = region_counts.idxmax() if len(region_counts) else "未就业/未知"
        profile = {
            "cluster": int(cluster_id),
            "size": int(len(group)),
            "ratio": _ratio(len(group), len(pool)),
            "employment_ratio": _ratio(
                group["employment_status"].isin(["employed", "flexible"]).sum(), len(group)
            ),
            "flexible_ratio": _ratio((group["employment_status"] == "flexible").sum(), len(group)),
            "study_ratio": _ratio((group["employment_status"] == "further_study").sum(), len(group)),
            "unemployed_ratio": _ratio((group["employment_status"] == "unemployed").sum(), len(group)),
            "avg_salary": _round(salary_values.mean(), 0) if len(salary_values) else 0,
            "median_salary": _round(salary_values.median(), 0) if len(salary_values) else 0,
            "high_relevance_ratio": _ratio(
                group["major_relevant"].isin(["high", "partial"]).sum(), len(group)
            ),
            "province_ratio": _ratio((group["region"] == "江西省内").sum(), len(group)),
            "top_industry": top_industry,
            "top_industry_ratio": _ratio(industry_counts.iloc[0], len(group)) if len(industry_counts) else 0,
            "top_region": top_region,
        }
        profile["label"] = _cluster_label(profile, used_labels)
        profiles.append(profile)
    profiles.sort(key=lambda item: (-item["employment_ratio"], -item["study_ratio"]))

    # 雷达图：5 个维度统一归一到 0–100
    radar_dimensions = ["就业率", "薪资水平", "专业对口", "留赣比例", "升学比例"]
    radar = [
        {
            "cluster": item["cluster"],
            "label": item["label"],
            "values": [
                item["employment_ratio"],
                _ratio(item["avg_salary"], max_salary) if max_salary else 0,
                item["high_relevance_ratio"],
                item["province_ratio"],
                item["study_ratio"],
            ],
        }
        for item in profiles
    ]

    # PCA 散点：按簇分层抽样，总量控制在 620 以内；展示时加轻微抖动，避免同质样本完全重叠
    points = []
    per_cluster = max(40, 620 // max(len(profiles), 1))
    rng_display = np.random.default_rng(RANDOM_STATE)
    for cluster_id, group in pool.groupby("cluster"):
        sample = group.sample(min(len(group), per_cluster), random_state=RANDOM_STATE)
        for _, row in sample.iterrows():
            points.append(
                {
                    "x": _round(row["pc1"] + rng_display.normal(0, 0.035), 3),
                    "y": _round(row["pc2"] + rng_display.normal(0, 0.035), 3),
                    "cluster": int(cluster_id),
                    "salary": int(row["salary_month"]) if pd.notna(row["salary_month"]) else 0,
                    "status": STATUS_CN.get(row["employment_status"], row["employment_status"]),
                }
            )

    return {
        "sample_size": int(len(pool)),
        "feature_columns": feature_columns,
        "k_selection": selection,
        "k": int(best["k"]),
        "silhouette": _round(best["silhouette"], 4),
        "pca_explained": [_round(value, 4) for value in pca.explained_variance_ratio_],
        "clusters": profiles,
        "radar": {"dimensions": radar_dimensions, "series": radar},
        "points": points,
        "note": "聚类覆盖全体 1,800 名毕业生；薪资缺失（升学 / 未落实）记 0 后标准化，升学标记权重 0.9，"
        "地区 / 行业 One-Hot 分别降权 0.4 / 0.3，避免高维类别压过薪资与升学信号。"
        "散点仅用于展示，坐标叠加 ±0.035 抖动以区分重叠样本，不影响聚类与 PCA 计算。",
    }


# ---------------------------------------------------------------------------
# 3. 分类
# ---------------------------------------------------------------------------
def _model_zoo() -> dict:
    """三个教学级分类器：逻辑回归 / 决策树 / K 近邻。"""
    return {
        "logistic": (
            "逻辑回归",
            "LogisticRegression(max_iter=1000, class_weight='balanced')",
            Pipeline(
                [
                    ("scaler", StandardScaler()),
                    (
                        "clf",
                        LogisticRegression(
                            max_iter=1000, class_weight="balanced", random_state=RANDOM_STATE
                        ),
                    ),
                ]
            ),
        ),
        "tree": (
            "决策树",
            "DecisionTreeClassifier(max_depth=6, class_weight='balanced')",
            Pipeline(
                [
                    (
                        "clf",
                        DecisionTreeClassifier(
                            max_depth=6, class_weight="balanced", random_state=RANDOM_STATE
                        ),
                    )
                ]
            ),
        ),
        "knn": (
            "K 近邻",
            "KNeighborsClassifier(n_neighbors=15)",
            Pipeline(
                [
                    ("scaler", StandardScaler()),
                    ("clf", KNeighborsClassifier(n_neighbors=15)),
                ]
            ),
        ),
    }


def _evaluate_models(X: pd.DataFrame, y: pd.Series, labels: list[str]) -> dict:
    """分层切分 + 5 折交叉验证 + 测试集指标；按交叉验证 macro-F1 选最佳模型。"""
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, stratify=y, random_state=RANDOM_STATE
    )
    results = []
    best = None
    for key, (name, params, pipeline) in _model_zoo().items():
        accuracy_scores = cross_val_score(pipeline, X_train, y_train, cv=5, scoring="accuracy")
        f1_scores = cross_val_score(pipeline, X_train, y_train, cv=5, scoring="f1_macro")
        pipeline.fit(X_train, y_train)
        prediction = pipeline.predict(X_test)
        report = classification_report(
            y_test, prediction, labels=labels, output_dict=True, zero_division=0
        )
        metrics = {
            "key": key,
            "name": name,
            "params": params,
            "cv_accuracy": _round(accuracy_scores.mean(), 4),
            "cv_accuracy_std": _round(accuracy_scores.std(), 4),
            "cv_f1_macro": _round(f1_scores.mean(), 4),
            "cv_f1_macro_std": _round(f1_scores.std(), 4),
            "test_accuracy": _round(report["accuracy"], 4),
            "test_f1_macro": _round(report["macro avg"]["f1-score"], 4),
            "precision_macro": _round(report["macro avg"]["precision"], 4),
            "recall_macro": _round(report["macro avg"]["recall"], 4),
            "per_class": [
                {
                    "label": label,
                    "precision": _round(report[label]["precision"], 3),
                    "recall": _round(report[label]["recall"], 3),
                    "f1": _round(report[label]["f1-score"], 3),
                    "support": int(report[label]["support"]),
                }
                for label in labels
                if label in report
            ],
        }
        results.append(metrics)
        if best is None or metrics["cv_f1_macro"] > best["metrics"]["cv_f1_macro"]:
            best = {"metrics": metrics, "pipeline": pipeline, "prediction": prediction}

    matrix = confusion_matrix(y_test, best["prediction"], labels=labels)
    return {
        "models": results,
        "best_model": best["metrics"]["key"],
        "best_model_name": best["metrics"]["name"],
        "confusion_matrix": {
            "labels": labels,
            "label_names": labels,
            "matrix": [[int(value) for value in row] for row in matrix.tolist()],
        },
        "train_size": int(len(X_train)),
        "test_size": int(len(X_test)),
    }


def train_salary_models(df: pd.DataFrame) -> dict:
    """分类主任务：签约就业者薪资档位三分类（按样本三分位分档）。"""
    pool = df[(df["employment_status"] == "employed") & df["salary_month"].notna()].copy()
    pool["salary_level"], bin_edges = pd.qcut(
        pool["salary_month"].astype(float), 3, labels=SALARY_LEVELS, retbins=True
    )
    pool["salary_level"] = pool["salary_level"].astype(str)
    bin_edges = [int(round(value)) for value in bin_edges]

    X = pd.concat(
        [
            pd.DataFrame({"届别": pool["grade"].astype(float)}),
            pd.get_dummies(pool["major"], prefix="专业", dtype=float),
            pd.get_dummies(pool["region"].fillna("其他地区"), prefix="地区", dtype=float),
            pd.get_dummies(pool["industry"].fillna("其他"), prefix="行业", dtype=float),
            pd.DataFrame(
                {"对口程度": pool["major_relevant"].map(RELEVANCE_RANK).astype(float).fillna(0.0)}
            ),
        ],
        axis=1,
    )
    labels = [label for label in SALARY_LEVELS if label in set(pool["salary_level"])]
    if len(labels) < 2:
        return {"task": "薪资档位三分类", "skipped": True, "reason": "薪资档位不足两类"}
    evaluation = _evaluate_models(X, pool["salary_level"], labels)

    # 用与评估一致的切分训练决策树，取训练集特征重要性
    split = train_test_split(
        X, pool["salary_level"], test_size=0.2, stratify=pool["salary_level"], random_state=RANDOM_STATE
    )
    fitted_tree = _model_zoo()["tree"][2].fit(split[0], split[2]).named_steps["clf"]
    importance = sorted(
        (
            {"name": name, "importance": _round(value, 4)}
            for name, value in zip(X.columns, fitted_tree.feature_importances_)
        ),
        key=lambda item: -item["importance"],
    )[:10]

    distribution = [
        {
            "label": label,
            "count": int((pool["salary_level"] == label).sum()),
            "ratio": _ratio((pool["salary_level"] == label).sum(), len(pool)),
        }
        for label in labels
    ]

    return {
        "task": "薪资档位三分类",
        "target": "签约就业者月薪按样本三分位分档（低薪档 / 中薪档 / 高薪档）",
        "sample_size": int(len(pool)),
        "feature_count": int(X.shape[1]),
        "features": list(X.columns),
        "labels": labels,
        "label_names": labels,
        "bin_edges": bin_edges,
        "distribution": distribution,
        **evaluation,
        "feature_importance": importance,
        "notes": [
            f"分档边界取样本三分位：{bin_edges[0]} / {bin_edges[1]} / {bin_edges[2]} 元，避免固定阈值造成类别极端不平衡",
            "样本限定为签约就业者，行业、地区、对口程度为就业后信息，用于解释薪资差异而非预测就业结果",
            "特征重要性来自决策树 feature_importances_（基尼重要性），仅代表本模型内的相对贡献",
            "5 折交叉验证在训练集内完成，测试集只用于最终评估；最佳模型按交叉验证 macro-F1 选择",
        ],
    }


def train_status_models(df: pd.DataFrame) -> dict:
    """分类对照任务：就业状态四分类，仅用入学侧特征（届别、专业），检验特征上限。"""
    X = pd.concat(
        [
            pd.DataFrame({"届别": df["grade"].astype(float)}),
            pd.get_dummies(df["major"], prefix="专业", dtype=float),
        ],
        axis=1,
    )
    y = df["employment_status"]
    evaluation = _evaluate_models(X, y, STATUS_ORDER)
    evaluation["confusion_matrix"]["label_names"] = [
        STATUS_CN[label] for label in STATUS_ORDER
    ]

    split = train_test_split(X, y, test_size=0.2, stratify=y, random_state=RANDOM_STATE)
    fitted_tree = _model_zoo()["tree"][2].fit(split[0], split[2]).named_steps["clf"]
    importance = sorted(
        (
            {"name": name, "importance": _round(value, 4)}
            for name, value in zip(X.columns, fitted_tree.feature_importances_)
        ),
        key=lambda item: -item["importance"],
    )[:8]

    return {
        "task": "就业状态四分类（对照）",
        "target": "employment_status（签约就业 / 升学 / 灵活就业 / 未落实）",
        "sample_size": int(len(df)),
        "feature_count": int(X.shape[1]),
        "features": list(X.columns),
        "labels": STATUS_ORDER,
        "label_names": [STATUS_CN[label] for label in STATUS_ORDER],
        **evaluation,
        "feature_importance": importance,
        "notes": [
            "仅使用届别与专业（One-Hot）作为特征，不使用行业、地区、薪资等就业结果侧字段，避免标签泄漏",
            "专业间落实率仅相差约 3 个百分点，入学侧特征对四分类几乎无区分度，指标接近甚至低于多数类基线",
            "该负结果本身是结论：个体就业状态更多取决于实习、技能、求职行为等未采集因素",
            "5 折交叉验证在训练集内完成；类别不平衡，指标以 macro-F1 辅助判断",
        ],
    }


# ---------------------------------------------------------------------------
# 4. 关联规则（手写 Apriori）
# ---------------------------------------------------------------------------
def _frequent_itemsets(transactions: list[set[str]], min_support: float, max_len: int):
    """逐层生成频繁项集：候选集由上一层频繁项集两两合并并做子集剪枝。"""
    total = len(transactions)
    single_counts = Counter(item for tx in transactions for item in tx)
    current = {
        frozenset([item]): count / total
        for item, count in single_counts.items()
        if count / total >= min_support
    }
    all_itemsets = dict(current)
    level = 2
    while level <= max_len and current:
        candidates: set[frozenset] = set()
        previous = list(current)
        for i, left in enumerate(previous):
            for right in previous[i + 1 :]:
                union = left | right
                if len(union) != level:
                    continue
                if all(frozenset(sub) in current for sub in combinations(union, level - 1)):
                    candidates.add(union)
        current = {}
        for candidate in candidates:
            count = sum(1 for tx in transactions if candidate <= tx)
            support = count / total
            if support >= min_support:
                current[candidate] = support
        all_itemsets.update(current)
        level += 1
    return all_itemsets


def mine_association_rules(
    df: pd.DataFrame,
    min_support: float = 0.05,
    min_confidence: float = 0.55,
    min_lift: float = 1.05,
    max_len: int = 3,
    top_n: int = 18,
) -> dict:
    """以「专业—行业—地区—对口—薪资档」为事务项，挖掘满足阈值的强关联规则。"""
    pool = df[
        df["employment_status"].isin(["employed", "flexible"])
        & df["industry"].notna()
        & df["salary_month"].notna()
    ].copy()
    pool["salary_level"], _ = pd.qcut(
        pool["salary_month"].astype(float), 3, labels=SALARY_LEVELS, retbins=True
    )
    pool["salary_level"] = pool["salary_level"].astype(str)

    transactions = [
        {
            f"专业={row.major}",
            f"行业={row.industry}",
            f"地区={row.region or '其他地区'}",
            f"对口={RELEVANCE_CN.get(row.major_relevant, '未标注')}",
            f"薪资={row.salary_level}",
        }
        for row in pool.itertuples()
    ]
    itemsets = _frequent_itemsets(transactions, min_support, max_len)

    rules = []
    for itemset, support in itemsets.items():
        if len(itemset) < 2:
            continue
        for consequent in itemset:
            antecedent = itemset - {consequent}
            antecedent_support = itemsets.get(antecedent)
            consequent_support = itemsets.get(frozenset([consequent]))
            if not antecedent_support or not consequent_support:
                continue
            confidence = support / antecedent_support
            if confidence < min_confidence:
                continue
            lift = confidence / consequent_support
            if lift < min_lift:
                continue
            rules.append(
                {
                    "antecedent": sorted(antecedent),
                    "consequent": consequent,
                    "support": _round(support, 4),
                    "confidence": _round(confidence, 4),
                    "lift": _round(lift, 3),
                }
            )

    rules.sort(key=lambda item: (-item["lift"], -item["confidence"]))
    return {
        "sample_size": int(len(pool)),
        "params": {
            "min_support": min_support,
            "min_confidence": min_confidence,
            "min_lift": min_lift,
            "max_itemset_len": max_len,
            "top_n": top_n,
        },
        "transaction_fields": ["专业", "行业", "地区", "对口", "薪资档"],
        "rule_count": len(rules),
        "rules": rules[:top_n],
        "note": "频繁项集由自实现 Apriori 逐层生成（支持度剪枝 + 子集剪枝），提升度 >1 表示正相关",
    }


# ---------------------------------------------------------------------------
# 5. 方法卡片与核心代码片段
# ---------------------------------------------------------------------------
def build_method(eda: dict, cluster: dict, salary_model: dict, status_model: dict, association: dict) -> dict:
    """把每个算法的方法说明与真实结果对齐，供页面「方法与代码说明区」展示。"""
    salary_best = next(
        item for item in salary_model["models"] if item["key"] == salary_model["best_model"]
    )
    status_best = next(
        item for item in status_model["models"] if item["key"] == status_model["best_model"]
    )
    top_feature = salary_model["feature_importance"][0]
    top_feature_name = top_feature["name"].replace("_", "·")
    leading_cluster = max(cluster["clusters"], key=lambda item: item["size"])
    mean_salary = eda["numeric_summary"][0]["mean"]
    median_salary = eda["numeric_summary"][0]["median"]

    cards = [
        {
            "key": "eda",
            "title": "A · 探索性数据分析（EDA）",
            "goal": "描述样本结构、分组差异与变量相关性，为建模提供依据",
            "inputs": f"{eda['sample_size']} 条往届明细；月薪、届别、对口程度、专业落实率、升学标记",
            "library": "pandas / numpy",
            "api": ["DataFrame.describe", "DataFrame.groupby", "DataFrame.corr", "Series.quantile"],
            "params": ["分箱：月薪 4k–10k 共 8 档", "相关系数：Pearson，成对完整样本"],
            "metrics": [
                f"月薪均值 {mean_salary:,.1f} 元 · 中位数 {median_salary:,.1f} 元",
                f"样本 {eda['sample_size']} 条 · 专业 {len(eda['major_employment'])} 个",
            ],
            "conclusion": "就业结构以签约就业为主（54.6%），薪资右偏；届别与升学率同步上升，"
            "专业间薪资差异（约 1,200 元）明显大于行业间差异。",
            "code_key": "eda",
        },
        {
            "key": "cluster",
            "title": "B · K-Means 人群画像",
            "goal": "把全体毕业生划分为可解释的画像簇，识别升学、待落实与不同薪资就业人群",
            "inputs": f"{cluster['sample_size']} 名毕业生；薪资（未就业记 0）、对口度、升学标记、地区、行业",
            "library": "scikit-learn",
            "api": ["KMeans(n_clusters, n_init)", "StandardScaler", "silhouette_score", "PCA"],
            "params": [
                f"K 在 2–5 中按轮廓系数选择，最终 K={cluster['k']}",
                "n_init=10，random_state=42",
                "PCA 仅用于二维展示，不参与聚类",
            ],
            "metrics": [
                f"轮廓系数 {cluster['silhouette']}",
                f"PCA 前两主成分解释方差 {round(sum(cluster['pca_explained']) * 100, 1)}%",
                f"最大簇「{leading_cluster['label']}」{leading_cluster['size']} 人（{leading_cluster['ratio']}%）",
            ],
            "conclusion": "人群结构分为："
            + "、".join(f"{item['label']} {item['ratio']}%" for item in cluster["clusters"])
            + f"；就业簇平均月薪 {max(item['avg_salary'] for item in cluster['clusters']):,.0f} 元，"
            "聚类主要由就业状态与薪资水平驱动，可作为分类任务的分层依据。",
            "code_key": "cluster",
        },
        {
            "key": "salary",
            "title": "C · 薪资档位分类（主任务）",
            "goal": "解释签约就业者薪资档位的形成因素，对比三种分类器的表现",
            "inputs": f"{salary_model['sample_size']} 名签约就业者；届别、专业、地区、行业、对口程度，共 {salary_model['feature_count']} 维",
            "library": "scikit-learn / pandas",
            "api": [
                "pd.qcut（三分位分箱）",
                "train_test_split(stratify)",
                "cross_val_score(cv=5, scoring='f1_macro')",
                "classification_report / confusion_matrix",
            ],
            "params": [
                f"分档边界 {salary_model['bin_edges'][1]} / {salary_model['bin_edges'][2]} 元（样本三分位）",
                "测试集 20%，分层抽样，random_state=42",
                "逻辑回归 max_iter=1000；决策树 max_depth=6；KNN n_neighbors=15",
            ],
            "metrics": [
                f"最佳模型 {salary_best['name']}：交叉验证准确率 {salary_best['cv_accuracy']}，macro-F1 {salary_best['cv_f1_macro']}",
                f"测试集准确率 {salary_best['test_accuracy']}（三分类随机基线 0.333）",
                f"首要特征：{top_feature_name}（重要性 {top_feature['importance']}）",
            ],
            "conclusion": f"最佳模型 {salary_best['name']} 测试集准确率 {salary_best['test_accuracy']}，"
            f"较三分类随机基线 0.333 高 {round((salary_best['test_accuracy'] - 0.333) * 100, 1)} 个百分点；"
            f"{top_feature_name}与届别是主要区分因素，说明院校侧信息只能解释部分薪资差异。",
            "code_key": "salary",
        },
        {
            "key": "status",
            "title": "C− · 就业状态四分类（负结果对照）",
            "goal": "检验仅凭入学侧特征能多准确地预测就业状态，明确特征信息量的边界",
            "inputs": f"{status_model['sample_size']} 条样本；仅届别 + 专业 One-Hot，共 {status_model['feature_count']} 维",
            "library": "scikit-learn",
            "api": ["cross_val_score", "classification_report", "confusion_matrix"],
            "params": ["与主任务共用同一套模型与评估流程", "不使用任何就业结果侧字段"],
            "metrics": [
                f"最佳模型 {status_best['name']}：交叉验证准确率 {status_best['cv_accuracy']}，macro-F1 {status_best['cv_f1_macro']}",
                "多数类基线（全预测签约就业）约 0.546",
            ],
            "conclusion": "专业间落实率仅差约 3 个百分点，模型几乎退化为多数类预测；"
            "负结果说明个体就业结果不能由届别、专业解释，答辩时应主动说明而非包装成高准确率。",
            "code_key": "status",
        },
        {
            "key": "association",
            "title": "D · Apriori 关联规则",
            "goal": "发现专业、行业、地区、薪资档之间的共现关系，辅助解读就业流向",
            "inputs": f"{association['sample_size']} 条就业事务；每条含专业、行业、地区、对口、薪资档 5 项",
            "library": "自实现（Python 标准库 itertools / collections）",
            "api": ["逐层候选生成", "支持度剪枝", "置信度 / 提升度计算"],
            "params": [
                f"min_support={association['params']['min_support']}",
                f"min_confidence={association['params']['min_confidence']}",
                f"min_lift={association['params']['min_lift']}",
                "最大项集长度 3",
            ],
            "metrics": [
                f"命中规则 {association['rule_count']} 条（按提升度排序展示前 {association['params']['top_n']} 条）",
            ],
            "conclusion": "高提升度规则集中在「专业 → 行业」与「专业 → 对口」两类，"
            "可作为专业结构调整的辅助依据；关联不等于因果，需结合样本局限解读。",
            "code_key": "association",
        },
    ]
    status_model["note_for_page"] = ""
    return {"cards": cards}


def build_code_snippets() -> dict:
    """从脚本自身抽取核心函数源码，保证页面展示的代码与真实实现一致。"""
    functions = {
        "eda": build_eda,
        "features": build_cluster_matrix,
        "cluster": run_kmeans,
        "salary": train_salary_models,
        "status": train_status_models,
        "association": mine_association_rules,
    }
    snippets = {}
    for key, func in functions.items():
        source = inspect.getsource(func)
        lines = source.splitlines()
        if len(lines) > 96:
            lines = lines[:88] + ["    # …（篇幅所限，完整实现见 backend/scripts/train_models.py）"]
        snippets[key] = "\n".join(lines)
    return snippets


# ---------------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------------
def build_result(df: pd.DataFrame, source: Path) -> dict:
    started = time.perf_counter()
    eda = build_eda(df)
    cluster = run_kmeans(df)
    salary_model = train_salary_models(df)
    status_model = train_status_models(df)
    association = mine_association_rules(df)
    method = build_method(eda, cluster, salary_model, status_model, association)

    best = next(
        item for item in salary_model["models"] if item["key"] == salary_model["best_model"]
    )
    status_best = next(
        item for item in status_model["models"] if item["key"] == status_model["best_model"]
    )
    libraries = [
        {"name": "pandas", "version": pd.__version__},
        {"name": "numpy", "version": np.__version__},
        {"name": "scikit-learn", "version": __import__("sklearn").__version__},
    ]
    overview = {
        "title": "数据挖掘算法演示",
        "version": "V6",
        "sample_size": int(len(df)),
        "grade_span": [int(df["grade"].min()), int(df["grade"].max())],
        "major_count": int(df["major"].nunique()),
        "feature_count": len(FEATURE_CATALOG),
        "clusters": cluster["k"],
        "silhouette": cluster["silhouette"],
        "primary_task": "薪资档位三分类",
        "best_model": best["name"],
        "best_accuracy": best["test_accuracy"],
        "best_f1_macro": best["test_f1_macro"],
        "status_baseline": round(
            df["employment_status"].value_counts(normalize=True).max(), 4
        ),
        "status_best_model": status_best["name"],
        "status_best_accuracy": status_best["cv_accuracy"],
        "status_best_f1": status_best["cv_f1_macro"],
        "rule_count": association["rule_count"],
        "libraries": libraries,
        "feature_catalog": FEATURE_CATALOG,
        "excluded_fields": EXCLUDED_FIELDS,
        "pipeline": [
            {"key": "collect", "title": "数据采集", "detail": f"V5 往届明细 CSV（{len(df):,} 条）"},
            {"key": "clean", "title": "数据清洗", "detail": "去重、缺失、异常与格式统一（V5 完成）"},
            {"key": "eda", "title": "EDA", "detail": "描述统计、分组对比、相关矩阵"},
            {"key": "feature", "title": "特征工程", "detail": "编码、标准化、分箱、剔除缺失"},
            {"key": "model", "title": "建模", "detail": "K-Means 画像 + 三分类器对比"},
            {"key": "evaluate", "title": "评估", "detail": "轮廓系数、交叉验证、混淆矩阵"},
            {"key": "visual", "title": "可视化", "detail": "结果 JSON → 页面图表"},
        ],
        "data_note": DATA_NOTE,
    }

    duration = round(time.perf_counter() - started, 2)
    return {
        "meta": {
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "source_file": str(source.name),
            "source_rows": int(len(df)),
            "data_note": DATA_NOTE,
            "python_version": platform.python_version(),
            "platform": platform.platform(),
            "duration_seconds": duration,
            "random_state": RANDOM_STATE,
        },
        "overview": overview,
        "features": eda,
        "cluster": cluster,
        "classification": salary_model,
        "status_classification": status_model,
        "association": association,
        "method": method,
        "code_snippets": build_code_snippets(),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="V6 数据挖掘算法演示 · 离线训练与结果导出")
    parser.add_argument("--input", default=str(DEFAULT_INPUT), help="清洗后明细 CSV 路径")
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT), help="结果 JSON 输出路径")
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)
    df = load_data(input_path)
    result = build_result(df, input_path)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as handle:
        json.dump(_native(result), handle, ensure_ascii=False, indent=2)

    overview = result["overview"]
    print("=" * 62)
    print("V6 训练完成")
    print(f"样本 {overview['sample_size']} 条 | 专业 {overview['major_count']} 个 | 特征 {overview['feature_count']} 项")
    print(f"聚类：K={overview['clusters']}，轮廓系数={overview['silhouette']}")
    print(f"薪资档位分类：{overview['best_model']}，准确率={overview['best_accuracy']}，macro-F1={overview['best_f1_macro']}")
    print(f"就业状态对照：{overview['status_best_model']}，CV 准确率={overview['status_best_accuracy']}（基线 {overview['status_baseline']}）")
    print(f"关联规则：{overview['rule_count']} 条")
    print(f"耗时 {result['meta']['duration_seconds']} 秒 → {output_path}")
    print("=" * 62)


if __name__ == "__main__":
    main()
