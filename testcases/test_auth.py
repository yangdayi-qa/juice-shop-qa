import uuid

import allure
import pytest

from core.http_client import HttpClient
from utils.yaml_loader import load_yaml

pytestmark = pytest.mark.auth

LOGIN_CASES = load_yaml("data/login_cases.yaml")


@allure.feature("认证与登录模块")
@pytest.mark.parametrize("case", LOGIN_CASES, ids=[c["title"] for c in LOGIN_CASES])
def test_login_negative_cases(case: dict):
    """YAML 数据驱动：批量验证异常登录场景全部返回 401"""
    client = HttpClient()
    # TODO 1: 用 client.post("/rest/user/login", json={"email": case["email"], "password": case["password"]}) 发请求
    # TODO 2: 断言 resp.status_code == case["expected_status"]
    # TODO 3: 断言 case["expected_msg"] in resp.text
    resp = client.post("/rest/user/login",json={"email": case["email"], "password": case["password"]})
    assert resp.status_code == case["expected_status"]
    assert case["expected_msg"] in resp.text


@allure.feature("认证与登录模块")
@pytest.mark.smoke
def test_register_and_login_success():
    """正向主链路：动态注册新顾客 -> 登录拿 JWT Token 与购物车 ID（bid）"""
    client = HttpClient()
    unique_email = f"qa_{uuid.uuid4().hex[:8]}@test.local"
    password = "QaPassword@123"

    # 注册请求体（OWASP Juice Shop 标准注册格式）
    reg_payload = {
        "email": unique_email,
        "password": password,
        "passwordRepeat": password,
        "securityQuestion": {
            "id": 1,
            "question": "Your eldest siblings middle name?",
        },
        "securityAnswer": "qa_answer",
    }

    # TODO 1: 调用 client.post("/api/Users/", json=reg_payload) 注册账号，断言 reg_resp.status_code == 201
    # TODO 2: 用刚注册的 unique_email 和 password 调用 client.post("/rest/user/login", json={...}) 登录
    # TODO 3: 断言 login_resp.status_code == 200
    # TODO 4: 取 auth = login_resp.json()["authentication"]
    #         断言 auth["token"] 非空（len(auth["token"]) > 20）且 auth["umail"] == unique_email
    #         断言 "bid" in auth（Juice Shop 给每个用户自动分配的购物车 ID）
    reg_resp = client.post("/api/Users/",json=reg_payload)
    assert reg_resp.status_code == 201
    login_resp = client.post("/rest/user/login",json={"email": unique_email, "password": password})
    assert login_resp.status_code == 200
    auth =login_resp.json()["authentication"]
    assert len(auth["token"]) > 20 and auth["umail"] == unique_email
    assert "bid" in auth
