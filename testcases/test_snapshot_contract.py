import allure
import pytest

from core.http_client import HttpClient
from utils.snapshot_diff import diff_structure, load_snapshot

pytestmark = pytest.mark.contract


@allure.feature("接口契约与基准快照 Diff")
@allure.story("递归 Diff 引擎单元测试（缺失字段 / 类型漂移 / 忽略动态字段）")
def test_snapshot_diff_engine_detects_breaking_changes():
    baseline = {"id": 1, "price": 1.99, "updatedAt": "2026-01-01"}

    # 1. 仅动态时间戳不同 -> 自动忽略，零差异
    ok_actual = {"id": 1, "price": 1.99, "updatedAt": 1700000000}
    assert diff_structure(baseline, ok_actual) == []

    # 2. 后端偷偷删除 id、把 price 改成字符串 -> 精准揪出 2 处破坏性变更
    broken_actual = {"price": "1.99", "updatedAt": "2026-12-11"}
    diffs = diff_structure(baseline, broken_actual)
    assert len(diffs) == 2
    assert any("$.id: 缺失必需字段" in d for d in diffs)
    assert any("$.price: 类型漂移" in d for d in diffs)


@allure.feature("接口契约与基准快照 Diff")
@allure.story("商品目录与配送方式实时响应基准快照回归")
@pytest.mark.parametrize(
    ("api_path", "params", "snapshot_file"),
    [
        ("/rest/products/search", {"q": "Apple Juice"}, "data/snapshots/product_baseline.json"),
        ("/api/Deliverys/", None, "data/snapshots/delivery_baseline.json"),
    ],
    ids=["商品搜索接口快照回归", "配送方式接口快照回归"],
)
def test_live_api_matches_golden_snapshot(api_path: str, params: dict | None, snapshot_file: str):
    client = HttpClient()
    resp = client.get(api_path, params=params)
    assert resp.status_code == 200

    baseline = load_snapshot(snapshot_file)
    diffs = diff_structure(baseline, resp.json())
    assert diffs == [], f"接口 {api_path} 发生结构破坏性变更: {diffs}"
