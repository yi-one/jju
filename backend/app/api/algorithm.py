"""V6 数据挖掘算法演示接口：只读离线训练结果，不实时训练。

结果由 ``backend/scripts/train_models.py`` 生成到 ``data/alumni/algorithm_result.json``，
接口按区块切片返回；文件更新后按 mtime 自动失效缓存，无需重启服务。

权限：与数据大屏一致，student / enterprise / admin 只读。
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException

from app.core.deps import require_roles
from app.core.response import ok

router = APIRouter(tags=["数据挖掘算法演示"])

RESULT_FILE = Path(__file__).resolve().parents[2] / "data" / "alumni" / "algorithm_result.json"
READ_ROLES = ("student", "enterprise", "admin")


@lru_cache(maxsize=2)
def _load(mtime_ns: int) -> dict:
    with RESULT_FILE.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def read_result() -> dict:
    """读取训练结果；文件不存在或损坏时给出可操作的错误提示。"""
    if not RESULT_FILE.exists():
        raise HTTPException(
            status_code=503,
            detail="算法结果尚未生成，请先在 backend 目录运行 python scripts/train_models.py",
        )
    try:
        return _load(RESULT_FILE.stat().st_mtime_ns)
    except (json.JSONDecodeError, OSError) as exc:
        raise HTTPException(
            status_code=500, detail="算法结果读取失败，请重新运行训练脚本"
        ) from exc


def _section(key: str, name: str):
    data = read_result()
    if key not in data:
        raise HTTPException(status_code=404, detail=f"算法结果缺少「{name}」部分")
    return ok(data[key])


@router.get("/algorithm/overview", summary="算法演示概览（V6）")
def algorithm_overview(_user=Depends(require_roles(*READ_ROLES))):
    data = read_result()
    return ok({"meta": data.get("meta", {}), "overview": data.get("overview", {})})


@router.get("/algorithm/features", summary="EDA 与特征统计")
def algorithm_features(_user=Depends(require_roles(*READ_ROLES))):
    return _section("features", "EDA 与特征")


@router.get("/algorithm/cluster", summary="K-Means 聚类画像")
def algorithm_cluster(_user=Depends(require_roles(*READ_ROLES))):
    return _section("cluster", "聚类")


@router.get("/algorithm/classification", summary="分类模型指标与混淆矩阵")
def algorithm_classification(_user=Depends(require_roles(*READ_ROLES))):
    data = read_result()
    return ok(
        {
            "classification": data.get("classification", {}),
            "status_classification": data.get("status_classification", {}),
        }
    )


@router.get("/algorithm/association", summary="Apriori 关联规则")
def algorithm_association(_user=Depends(require_roles(*READ_ROLES))):
    return _section("association", "关联规则")


@router.get("/algorithm/method", summary="方法说明与核心代码片段")
def algorithm_method(_user=Depends(require_roles(*READ_ROLES))):
    data = read_result()
    return ok(
        {
            "method": data.get("method", {}),
            "code_snippets": data.get("code_snippets", {}),
        }
    )


@router.get("/algorithm/all", summary="算法演示全量数据（页面一次加载）")
def algorithm_all(_user=Depends(require_roles(*READ_ROLES))):
    return ok(read_result())
