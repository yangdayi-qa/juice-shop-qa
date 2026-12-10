import uuid
from typing import Any, Dict
import pytest
from core.http_client import HttpClient


def _create_authed_shopper() -> Dict[str, Any]:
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
def shopper() -> Dict[str, Any]:
    """独立已登录顾客 A（自带全新空购物车 bid）"""
    return _create_authed_shopper()


@pytest.fixture(scope="function")
def other_shopper() -> Dict[str, Any]:
    """独立已登录顾客 B（Checkpoint 5 水平越权专用）"""
    return _create_authed_shopper()
