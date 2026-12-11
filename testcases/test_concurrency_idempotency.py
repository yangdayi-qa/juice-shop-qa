import threading
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import allure
import pytest

from core.http_client import HttpClient
from testcases.test_checkout_flow import _prepare_checkout_prerequisites

pytestmark = pytest.mark.concurrency


@allure.feature("金融级并发与下单幂等性")
@allure.story("5 路 Barrier 同一毫秒并发重复下单探测（防重复扣款）")
@pytest.mark.xfail(
    reason="真实高危缺陷 BUG-009：下单结算接口缺失幂等性与并发锁，5 路并发提交同一购物车竟瞬间生成多个重复订单",
    raises=AssertionError,
    strict=True,
)
def test_concurrent_checkout_idempotency_prevents_double_order(shopper: dict[str, Any]):
    """
    金融/电商核心并发幂等测试：
    1. 顾客正常加购 1 件商品并配好地址/配送/银行卡
    2. 用 threading.Barrier(5) 作为「起跑线栅栏」，让 5 条线程在同一毫秒并发调用 POST /rest/basket/{bid}/checkout
    3. 每条线程独立实例化 HttpClient（面试考点：requests.Session 跨线程不安全！）
    4. 严苛断言：5 路并发请求最多只能成功生成 1 个订单（len(order_ids) == 1）
    """
    prep = _prepare_checkout_prerequisites(shopper, quantity=1)
    bid = shopper["bid"]
    token = shopper["token"]
    payload = {
        "couponData": "bnVsbA==",
        "orderDetails": {
            "paymentId": str(prep["card_id"]),
            "addressId": str(prep["address_id"]),
            "deliveryMethodId": str(prep["delivery_id"]),
        },
    }

    concurrency = 5
    barrier = threading.Barrier(concurrency)

    def _fire_checkout(_idx: int) -> tuple[int, str | None]:
        # 每条线程独立创建 HttpClient，避免多线程共用同一个 requests.Session 发生连接池竞争
        client = HttpClient()
        client.set_token(token)
        # TODO 1: 调用 barrier.wait() 等待 5 条线程全部就位后同毫秒发枪！
        #         然后发起 resp = client.post(f"/rest/basket/{bid}/checkout", json=payload)
        #         若 resp.status_code == 200，返回 (200, resp.json().get("orderConfirmation"))
        #         否则返回 (resp.status_code, None)
        barrier.wait()
        resp = client.post(f"/rest/basket/{bid}/checkout", json=payload)
        if resp.status_code == 200:
            return (200,resp.json().get("orderConfirmation"))
        else:
            return (resp.status_code,None)

    with ThreadPoolExecutor(max_workers=concurrency) as pool:
        results = list(pool.map(_fire_checkout, range(concurrency)))

    order_ids = [oid for code, oid in results if code == 200 and oid]
    # TODO 2: 按金融防重复扣款规范断言：assert len(order_ids) == 1
    #         附带报错信息 f"金融并发重复下单漏洞！1份购物车5路并发竟生出 {len(order_ids)} 个订单: {order_ids}"
    assert len(order_ids) == 1, f"金融并发重复下单漏洞！1份购物车5路并发竟生成{len(order_ids)}个订单：{order_ids}"


@allure.feature("金融级并发与下单幂等性")
@allure.story("空购物车下单拦截校验")
@pytest.mark.xfail(
    reason="真实业务缺陷 BUG-010：空购物车仍允许调用 checkout 生成 0 商品空订单并收取配送费",
    raises=AssertionError,
    strict=True,
)
def test_empty_basket_checkout_rejected(shopper: dict[str, Any]):
    """
    金融边界校验：购物车内无任何商品时直接调用 checkout，必须返回 400/422 拒绝，严禁生成空订单扣运费
    """
    client = shopper["client"]
    bid = shopper["bid"]

    # 先正常造好地址、配送和卡，但清空购物车（确保 0 商品）
    prep = _prepare_checkout_prerequisites(shopper, quantity=1)
    basket = client.get(f"/rest/basket/{bid}").json()["data"]["Products"]
    for item in basket:
        client.delete(f"/api/BasketItems/{item['BasketItem']['id']}")
    assert client.get(f"/rest/basket/{bid}").json()["data"]["Products"] == []

    payload = {
        "couponData": "bnVsbA==",
        "orderDetails": {
            "paymentId": str(prep["card_id"]),
            "addressId": str(prep["address_id"]),
            "deliveryMethodId": str(prep["delivery_id"]),
        },
    }
    # TODO 1: 调用 resp = client.post(f"/rest/basket/{bid}/checkout", json=payload)
    # TODO 2: 按业务规范断言 resp.status_code in (400, 422)（附带 f"空购物车竟下单成功: {resp.text[:200]}"）
    resp = client.post(f"/rest/basket/{bid}/checkout", json=payload)
    assert resp.status_code in (400,422),f"空购物车竟下单成功：{resp.text[:200]}"
