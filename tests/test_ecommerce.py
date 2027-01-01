import pytest
from conftest import ECO_CSV

requires_eco_data = pytest.mark.skipif(
    not ECO_CSV.exists(),
    reason="未找到 projects/01-taobao-conversion-funnel/data/UserBehavior.csv，跳过全量复算",
)


@requires_eco_data
def test_ecommerce_block_reproducible(dashboard_module, dashboard_data):
    rebuilt = dashboard_module.build_ecommerce()
    assert rebuilt == dashboard_data["ecommerce"], "docs/data.json 和重跑结果不一致，请重新运行 analysis/build_dashboard.py"
