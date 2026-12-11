import uuid
from urllib.parse import quote

import allure
import pytest
from playwright.sync_api import Dialog, Page

from core.http_client import HttpClient
from testcases.test_checkout_flow import _prepare_checkout_prerequisites
from utils.config_loader import load_config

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


@allure.feature("电商安全与越权探测")
@pytest.mark.xfail(
    reason="真实高危缺陷 BUG-006：敏感目录暴露(A05)，匿名访问 /ftp 直接列出内部机密文件 acquisitions.md",
    raises=AssertionError,
    strict=True,
)
def test_sensitive_ftp_directory_exposed():
    """安全探测 7（OWASP A05 敏感目录暴露）：未登录匿名访问 /ftp 目录必须返回 401/403/404"""
    raw_client = HttpClient()
    # TODO 1: 调用 resp = raw_client.get("/ftp")
    # TODO 2: 按安全规范断言 resp.status_code in (401, 403, 404)
    #         附带报错信息 f"敏感目录暴露漏洞！匿名竟访问了 /ftp（含 acquisitions.md={('acquisitions.md' in resp.text)}）"
    resp = raw_client.get("/ftp")
    assert resp.status_code in (401,403,404), f"敏感目录暴露漏洞！匿名访问了 /ftp (含acquisitions.md={('acquisitions.md' in resp.text)})"


@allure.feature("电商安全与越权探测")
@pytest.mark.xfail(
    reason="真实高危缺陷 BUG-007：订单号水平越权(IDOR)，顾客A调 /rest/track-order 可偷看顾客B订单金额与明细",
    raises=AssertionError,
    strict=True,
)
def test_order_tracking_idor_leaks_other_user_order(shopper: dict, other_shopper: dict):
    """安全探测 8（订单 IDOR）：顾客 B 正常下单拿到 order_id_b，顾客 A 试图偷查该订单必须返回 401/403"""
    client_a = shopper["client"]
    client_b = other_shopper["client"]
    bid_b = other_shopper["bid"]

    # 先让顾客 B 完整下一单，拿到真实订单号 order_id_b
    prep = _prepare_checkout_prerequisites(other_shopper, quantity=1)
    co_resp = client_b.post(
        f"/rest/basket/{bid_b}/checkout",
        json={
            "couponData": "bnVsbA==",
            "orderDetails": {
                "paymentId": str(prep["card_id"]),
                "addressId": str(prep["address_id"]),
                "deliveryMethodId": str(prep["delivery_id"]),
            },
        },
    )
    assert co_resp.status_code == 200
    order_id_b = co_resp.json()["orderConfirmation"]

    # TODO 1: 让顾客 A（client_a）拿着自己的 Token 去偷查顾客 B 的订单：GET f"/rest/track-order/{order_id_b}"
    # TODO 2: 按安全规范断言 resp.status_code in (401, 403)（附带 f"订单水平越权漏洞！A竟看到B订单: {resp.text[:200]}"）
    resp = client_a.get(f"/rest/track-order/{order_id_b}")
    assert resp.status_code in (401,403), f"订单书评越权漏洞！A竟看到B订单：{resp.text[:200]}"


@allure.feature("电商安全与越权探测")
@pytest.mark.xfail(
    reason="真实高危缺陷 BUG-008：前端搜索存在 DOM XSS 跨站脚本注入，iframe javascript:alert 在浏览器真实执行",
    raises=AssertionError,
    strict=True,
)
def test_dom_xss_in_search_query(authed_page: Page):
    """安全探测 9（OWASP A03 DOM XSS）：利用 Playwright 监听浏览器 dialog 弹窗，自动化捕获前端 XSS 漏洞"""
    base_url = load_config()["base_url"]
    xss_payload = '<iframe src="javascript:alert(`xss`)">'
    alerts: list[str] = []

    def _on_dialog(dialog: Dialog) -> None:
        alerts.append(dialog.message)
        dialog.dismiss()

    # 注册 Playwright 弹窗监听器（一旦页面真的执行了 alert() 就会被抓进 alerts 列表）
    authed_page.on("dialog", _on_dialog)

    # TODO 1: 让浏览器访问带 XSS 载荷的搜索地址：
    #         authed_page.goto(f"{base_url}/#/search?q={quote(xss_payload)}", wait_until="networkidle")
    #         并短暂等待脚本执行：authed_page.wait_for_timeout(800)
    # TODO 2: 按安全规范断言 alerts == []（附带 f"高危 DOM XSS 漏洞！浏览器真实弹出了 alert: {alerts}"）
    authed_page.goto(f"{base_url}/#/search?q={quote(xss_payload)}",wait_until="networkidle")
    authed_page.wait_for_timeout(800)
    assert alerts == [], f"高危DOM XSS漏洞！浏览器真实弹出了alert: {alerts}"
