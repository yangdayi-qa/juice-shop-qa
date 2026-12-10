import allure
import pytest
from core.http_client import HttpClient

pytestmark = pytest.mark.security


@allure.feature("电商安全与越权探测")
def test_unauthenticated_cannot_access_basket(shopper: dict):
    """安全校验 1（应通过）：未登录的匿名客户端直接访问他人购物车，必须返回 401"""
    raw_client = HttpClient()  # 注意：未调用 set_token，属于匿名请求
    # TODO 1: 用 raw_client.get(f"/rest/basket/{shopper['bid']}") 尝试访问顾客购物车
    # TODO 2: 断言 resp.status_code == 401
    resp = raw_client.get(f"/rest/basket/{shopper['bid']}")
    assert resp.status_code == 401

@allure.feature("电商安全与越权探测")
@pytest.mark.xfail(
    reason="真实高危缺陷 BUG-001：Juice Shop 存在水平越权(IDOR)，顾客A携带自己Token可偷看顾客B购物车",
    strict=True,
)
def test_horizontal_idor_view_other_basket(shopper: dict, other_shopper: dict):
    """安全探测 2（抓真 Bug！）：水平越权 IDOR — 顾客 A 试图偷看顾客 B 的购物车，安全系统应返回 403"""
    client_a = shopper["client"]
    client_b = other_shopper["client"]
    bid_b = other_shopper["bid"]

    # 先让顾客 B 往自己购物车加 1 瓶商品（id=1）
    add_b = client_b.post(
        "/api/BasketItems/",
        json={"ProductId": 1, "BasketId": bid_b, "quantity": 1},
    )
    assert add_b.status_code == 200

    # TODO 1: 让顾客 A（client_a）拿着自己的 Token 去偷看顾客 B 的购物车：GET f"/rest/basket/{bid_b}"
    # TODO 2: 按安全规范断言 resp.status_code in (401, 403)（附带 f"水平越权漏洞！顾客A竟看到了B的购物车: {resp.text[:200]}"）
    #         （因为 Juice Shop 真实存在该漏洞会返回 200，所以会触发预期失败 XFAIL！）
    resp = client_a.get(f"/rest/basket/{bid_b}")
    assert resp.status_code in (401, 403), f"水平越权漏洞！顾客A竟看到了B的购物车: {resp.text[:200]}"


@allure.feature("电商安全与越权探测")
@pytest.mark.xfail(
    reason="真实高危缺陷 BUG-002：登录接口存在 SQL 注入漏洞，' OR 1=1-- 可直接免密登录 admin",
    strict=True,
)
def test_sql_injection_login_bypass():
    """安全探测 3（抓真 Bug！）：登录接口输入 SQL 注入载荷 ' OR 1=1--，安全系统必须返回 401 拒绝"""
    client = HttpClient()
    sqli_payload = {"email": "' OR 1=1--", "password": "wrong_password"}

    # TODO 1: 调用 client.post("/rest/user/login", json=sqli_payload)
    # TODO 2: 按安全规范断言 resp.status_code == 401（附带 f"高危SQL注入漏洞！居然登录成功: {resp.text[:200]}"）
    resp = client.post("/rest/user/login",json=sqli_payload)
    assert resp.status_code == 401, f"高危SQL注入漏洞！居然登录成功: {resp.text[:200]}"
