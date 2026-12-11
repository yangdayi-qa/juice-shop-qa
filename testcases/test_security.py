import uuid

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
    raises=AssertionError,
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
    raises=AssertionError,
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


@allure.feature("电商安全与越权探测")
@pytest.mark.xfail(
    reason="真实高危缺陷 BUG-003：注册接口存在批量赋值(Mass Assignment)垂直提权，传入 role=admin 可直接注册为管理员",
    raises=AssertionError,
    strict=True,
)
def test_mass_assignment_register_admin():
    """安全探测 4（垂直提权）：注册接口偷偷塞入 role='admin'，安全系统必须忽略该字段（只能是 customer）或直接拒绝"""
    client = HttpClient()
    email = f"hacker_{uuid.uuid4().hex[:8]}@test.local"
    payload = {
        "email": email,
        "password": "QaPassword@123",
        "passwordRepeat": "QaPassword@123",
        "role": "admin",  # 恶意注入管理员角色字段！
        "securityQuestion": {
            "id": 1,
            "question": "Your eldest siblings middle name?",
        },
        "securityAnswer": "qa_answer",
    }

    # TODO 1: 调用 client.post("/api/Users/", json=payload) 发起注册
    # TODO 2: 如果返回 201，断言 resp.json()["data"]["role"] != "admin"
    #         （附带提示 f"高危提权漏洞！普通注册竟获得 admin 角色: {resp.json()['data']}"）
    resp = client.post("/api/Users/",json=payload)
    if resp.status_code == 201:
        assert resp.json()["data"]["role"] != "admin",f"高危提权漏洞！普通注册竟获得admin角色：{resp.json()['data']}"


@allure.feature("电商安全与越权探测")
@pytest.mark.xfail(
    reason="真实高危缺陷 BUG-004：修改购物车数量接口未校验非负整数，传入 quantity=-5 返回 200 导致金额倒扣风险",
    raises=AssertionError,
    strict=True,
)
def test_negative_quantity_in_basket(shopper: dict):
    """安全探测 5（资金薅羊毛）：先把商品加购，再用 PUT 将数量篡改为 -5，安全系统必须返回 400/422 拒绝"""
    client = shopper["client"]
    bid = shopper["bid"]

    add_resp = client.post(
        "/api/BasketItems/",
        json={"ProductId": 1, "BasketId": bid, "quantity": 1},
    )
    assert add_resp.status_code == 200
    item_id = add_resp.json()["data"]["id"]

    # TODO 1: 调用 client.put(f"/api/BasketItems/{item_id}", json={"quantity": -5}) 尝试篡改负数数量
    # TODO 2: 按安全规范断言 resp.status_code in (400, 422)（附带 f"资金安全漏洞！负数数量竟放行: {resp.text[:200]}"）
    resp = client.put(f"/api/BasketItems/{item_id}",json={"quantity": -5})
    assert resp.status_code in (400,422),f"资金安全漏洞！负数数量竟放行：{resp.text[:200]}"


@allure.feature("电商安全与越权探测")
@pytest.mark.xfail(
    reason="真实高危缺陷 BUG-005：水平越权写操作(IDOR)，顾客A可越权修改顾客B购物车明细数量",
    raises=AssertionError,
    strict=True,
)
def test_horizontal_idor_modify_other_basket_item(shopper: dict, other_shopper: dict):
    """安全探测 6（写越权 IDOR）：顾客 B 加购拿到 item_id_b，顾客 A 试图用 PUT 篡改 B 的商品数量，应返回 401/403"""
    client_a = shopper["client"]
    client_b = other_shopper["client"]
    bid_b = other_shopper["bid"]

    add_b = client_b.post(
        "/api/BasketItems/",
        json={"ProductId": 1, "BasketId": bid_b, "quantity": 1},
    )
    assert add_b.status_code == 200
    item_id_b = add_b.json()["data"]["id"]

    # TODO 1: 让顾客 A（client_a）拿着自己的 Token 去改顾客 B 的明细：PUT f"/api/BasketItems/{item_id_b}"，json={"quantity": 99}
    # TODO 2: 按安全规范断言 resp.status_code in (401, 403)（附带 f"水平写越权漏洞！A竟改了B的购物车: {resp.text[:200]}"）
    resp = client_a.put(f"/api/BasketItems/{item_id_b}",json={"quantity": 2})
    assert resp.status_code in (401,403),f"水平越权漏洞！A篡改了B的购物车：{resp.text[:200]}"
