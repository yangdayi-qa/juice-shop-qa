from pathlib import Path

import allure
import pytest
from fastapi.testclient import TestClient

from platform_app import main as platform_main
from platform_app.runner import build_pytest_cmd, parse_pytest_summary

pytestmark = pytest.mark.platform


@pytest.fixture()
def platform_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    """使用独立临时 SQLite 库隔离平台接口自测，不污染生产 logs/platform.db"""
    test_db = tmp_path / "test_platform.db"
    monkeypatch.setattr(platform_main, "DB_PATH", test_db)
    # Mock 后台执行函数，避免 pytest 内递归调用 pytest
    monkeypatch.setattr(platform_main, "execute_pytest_run", lambda *args, **kwargs: None)
    return TestClient(platform_main.app)


@allure.feature("FastAPI 测试执行平台自测")
@allure.story("健康检查与合法标签异步触发落库")
def test_platform_health_and_trigger_run(platform_client: TestClient):
    assert platform_client.get("/api/health").status_code == 200

    resp = platform_client.post("/api/runs", json={"marker": "smoke"})
    assert resp.status_code == 202
    body = resp.json()
    assert body["marker"] == "smoke" and body["status"] == "running"

    detail = platform_client.get(f"/api/runs/{body['run_id']}")
    assert detail.status_code == 200
    assert detail.json()["marker"] == "smoke"


@allure.feature("FastAPI 测试执行平台自测")
@allure.story("白名单安全防御：拦截命令注入载荷返回 400")
def test_platform_blocks_command_injection_marker(platform_client: TestClient):
    resp = platform_client.post("/api/runs", json={"marker": "smoke; rm -rf /"})
    assert resp.status_code == 400
    assert "非法测试标签" in resp.json()["detail"]

    with pytest.raises(ValueError):
        build_pytest_cmd("all && cat /etc/passwd")


@allure.feature("FastAPI 测试执行平台自测")
@allure.story("Pytest 汇总结果正则解析器单元测试")
def test_parse_pytest_summary_counts():
    sample = "=== 16 passed, 8 xfailed in 4.46s ==="
    assert parse_pytest_summary(sample) == {"passed": 16, "xfailed": 8, "failed": 0}

    sample_fail = "=== 2 failed, 10 passed, 1 error in 1.23s ==="
    assert parse_pytest_summary(sample_fail) == {"passed": 10, "xfailed": 0, "failed": 3}
