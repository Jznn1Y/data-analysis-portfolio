from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parent.parent
ECO_DIR = ROOT / "projects" / "01-taobao-conversion-funnel"
AB_DIR = ROOT / "projects" / "02-cookie-cats-ab-test"
DATA_JSON = ROOT / "docs" / "data.json"
ECO_CSV = ECO_DIR / "data" / "UserBehavior.csv"
AB_CSV = AB_DIR / "data" / "cookie_cats.csv"


def load_module(name: str, path: Path) -> Any:
    """按文件路径加载脚本（项目目录名含连字符，不能直接 import）。"""
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="session")
def ab_analysis():
    return load_module("cookie_cats_analysis", AB_DIR / "analysis.py")


@pytest.fixture(scope="session")
def dashboard_module():
    return load_module("build_dashboard", ROOT / "analysis" / "build_dashboard.py")


@pytest.fixture(scope="session")
def dashboard_data() -> dict:
    return json.loads(DATA_JSON.read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def ab_df():
    import pandas as pd

    return pd.read_csv(AB_CSV)


@pytest.fixture(scope="session")
def ab_by_analysis(ab_analysis, ab_df) -> dict:
    """按项目脚本口径算出的两项留存指标。"""
    return {
        "retention_1": ab_analysis.two_prop_z(ab_df, "retention_1"),
        "retention_7": ab_analysis.two_prop_z(ab_df, "retention_7"),
    }
