from pathlib import Path

import allure
import pytest
from fastapi.testclient import TestClient

from platform_app import main as platform_main
from platform_app.db import create_run, finish_run
from utils.ai_diagnose import diagnose_test_log

pytestmark = pytest.mark.platform


@allure.feature("AI 失败根因智能诊断器")
@allure.story("离线规则引擎精准区分 4 类测试日志")
def test_ai_diagnose_rule_classification(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("LLM_API_KEY", raising=False)

    infra = diagnose_test_log("E ConnectionRefusedError: [Errno 61] Connection refused\n1 failed in 0.1s")
    assert "环境/网络故障" in infra["category"]
    assert infra["mode"] == "rule_engine"

    script_bug = diagnose_test_log("E KeyError: 'orderConfirmatioin'\n1 failed in 0.2s")
    assert "测试脚本缺陷" in script_bug["category"]

    prod_bug = diagnose_test_log("E AssertionError: assert 500 == 200\n1 failed, 5 passed in 0.3s")
    assert "业务断言/契约失败" in prod_bug["category"]

    healthy = diagnose_test_log("=== 19 passed, 10 xfailed in 3.80s ===")
    assert "健康通过" in healthy["category"]


@allure.feature("AI 失败根因智能诊断器")
@allure.story("FastAPI 平台 /api/runs/{id}/diagnose 接口集成校验")
def test_platform_diagnose_endpoint(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    test_db = tmp_path / "diag_platform.db"
    monkeypatch.setattr(platform_main, "DB_PATH", test_db)
    monkeypatch.delenv("LLM_API_KEY", raising=False)

    run_id = create_run("security", db_path=test_db)
    finish_run(
        run_id=run_id,
        status="failed",
        passed=0,
        xfailed=0,
        failed=1,
        duration_sec=0.12,
        log_output="E ConnectionRefusedError: [Errno 61]\n1 failed in 0.12s",
        db_path=test_db,
    )

    client = TestClient(platform_main.app)
    resp = client.post(f"/api/runs/{run_id}/diagnose")
    assert resp.status_code == 200
    body = resp.json()
    assert body["run_id"] == run_id
    assert "环境/网络故障" in body["diagnosis"]["category"]
