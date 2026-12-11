import uuid
from typing import Any

import pytest

from core.http_client import HttpClient
from utils.allure_helper import generate_allure_metadata


def _create_authed_shopper() -> dict[str, Any]:
    """
    复用你在 Checkpoint 3 跑通的注册 + 登录逻辑：
    为每条用例创建独立的新顾客，自动注入 Bearer Token 并返回客户端与专属购物车 ID（bid）
    """
    client = HttpClient()
    email = f"shopper_{uuid.uuid4().hex[:8]}@test.local"
    password = "QaPassword@123"

    reg = client.post(
        "/api/Users/",
        json={
            "email": email,
            "password": password,
            "passwordRepeat": password,
            "securityQuestion": {
                "id": 1,
                "question": "Your eldest siblings middle name?",
            },
            "securityAnswer": "qa_answer",
        },
    )
    assert reg.status_code == 201, f"注册测试顾客失败: {reg.text}"

    login = client.post(
        "/rest/user/login",
        json={"email": email, "password": password},
    )
    assert login.status_code == 200, f"测试顾客登录失败: {login.text}"

    auth = login.json()["authentication"]
    client.set_token(auth["token"])
    return {"client": client, "email": email, "bid": auth["bid"]}


@pytest.fixture(scope="function")
def shopper() -> dict[str, Any]:
    """独立已登录顾客 A（自带全新空购物车 bid）"""
    return _create_authed_shopper()


@pytest.fixture(scope="function")
def other_shopper() -> dict[str, Any]:
    """独立已登录顾客 B（Checkpoint 5 水平越权专用）"""
    return _create_authed_shopper()


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    """
    Pytest 全局钩子：在整轮测试结束时自动生成 Allure 的
    environment.properties / categories.json / executor.json 元数据。
    """
    # TODO 1: 防止 pytest-xdist 多进程并发时每个 Worker 重复写文件！
    #         如果 hasattr(session.config, "workerinput") 为真，直接 return
    # TODO 2: 获取命令行传入的报告目录：alluredir = session.config.getoption("--alluredir", default=None)
    # TODO 3: 如果 alluredir 有值，调用 generate_allure_metadata(alluredir)
    if hasattr(session.config,"workerinput"):
        return
    alluredir = session.config.getoption("--alluredir",default=None)
    if alluredir:
        generate_allure_metadata(alluredir)
