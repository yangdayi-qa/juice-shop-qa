from decimal import Decimal
from typing import Any

import allure
import pytest

pytestmark = pytest.mark.checkout


def _prepare_checkout_prerequisites(shopper: dict[str, Any], quantity: int = 2) -> dict[str, Any]:
    """
    已为你封装好的前置造数（避免重复手敲枯燥地址/银行卡表单）：
    1. 查商品 Apple Juice（拿到单价 unit_price）并加购 quantity 件
    2. 新增收货地址（注意 Juice Shop 手机号校验上限为 10 位）
    3. 查询配送方式列表（取第 1 档 One Day Delivery，拿到 delivery_id 和运费 delivery_price）
    4. 绑定一张测试支付卡（拿到 card_id）
    """
    client = shopper["client"]
    bid = shopper["bid"]

    # 1. 查询商品并加购
    prod_resp = client.get("/rest/products/search", params={"q": "Apple Juice"})
    assert prod_resp.status_code == 200
    product = prod_resp.json()["data"][0]
    add_resp = client.post(
        "/api/BasketItems/",
        json={"ProductId": product["id"], "BasketId": bid, "quantity": quantity},
    )
    assert add_resp.status_code == 200

    # 2. 新增收货地址
    addr_resp = client.post(
        "/api/Addresss/",
        json={
            "country": "China",
            "fullName": "Yang Dayi",
            "mobileNum": 1380013800,
            "zipCode": "310000",
            "streetAddress": "West Lake Road 100",
            "city": "Hangzhou",
            "state": "Zhejiang",
        },
    )
    assert addr_resp.status_code == 201, f"创建地址失败: {addr_resp.text}"
    address_id = addr_resp.json()["data"]["id"]

    # 3. 查询配送方式
    deliv_resp = client.get("/api/Deliverys/")
    assert deliv_resp.status_code == 200
    delivery = deliv_resp.json()["data"][0]

    # 4. 绑定支付银行卡
    card_resp = client.post(
        "/api/Cards/",
        json={
            "fullName": "Yang Dayi",
            "cardNum": 4111111111111111,
            "expMonth": 12,
            "expYear": 2088,
        },
    )
    assert card_resp.status_code == 201, f"绑卡失败: {card_resp.text}"
    card_id = card_resp.json()["data"]["id"]

    return {
        "unit_price": product["price"],
        "quantity": quantity,
        "address_id": address_id,
        "delivery_id": delivery["id"],
        "delivery_price": delivery["price"],
        "card_id": card_id,
    }


@allure.feature("电商下单与支付结算")
@allure.story("银行卡完整下单与 Decimal 金额核对")
def test_full_checkout_and_decimal_price_verification(shopper: dict[str, Any]):
    """
    核心闭环：加购 → 地址 → 配送 → 绑卡 → 下单结算 → 订单回执精确核账 → 购物车自动清空
    """
    client = shopper["client"]
    bid = shopper["bid"]
    prep = _prepare_checkout_prerequisites(shopper, quantity=2)

    checkout_payload = {
        "couponData": "bnVsbA==",  # "null" 的 Base64，表示不使用优惠券
        "orderDetails": {
            "paymentId": str(prep["card_id"]),
            "addressId": str(prep["address_id"]),
            "deliveryMethodId": str(prep["delivery_id"]),
        },
    }

    # TODO 1: 调用 client.post(f"/rest/basket/{bid}/checkout", json=checkout_payload)
    #         断言 checkout_resp.status_code == 200
    #         提取订单号：order_id = checkout_resp.json()["orderConfirmation"]，并断言 order_id 非空

    # TODO 2: 查订单回执：track_resp = client.get(f"/rest/track-order/{order_id}")
    #         断言 track_resp.status_code == 200
    #         取出订单详情：order = track_resp.json()["data"][0]

    # TODO 3: 金融级 Decimal 精准算账（禁止用 float 直接做金钱比对！）
    #         expected_total = Decimal(str(prep["unit_price"])) * prep["quantity"] + Decimal(str(prep["delivery_price"]))
    #         断言 Decimal(str(order["totalPrice"])) == expected_total
    #         断言 order["orderId"] == order_id

    # TODO 4: 回查购物车：basket_resp = client.get(f"/rest/basket/{bid}")
    #         断言下单成功后购物车已自动清空：basket_resp.json()["data"]["Products"] == []
    checkout_resp = client.post(f"/rest/basket/{bid}/checkout",json=checkout_payload)
    assert checkout_resp.status_code == 200
    order_id = checkout_resp.json()["orderConfirmation"]
    assert order_id is not None

    track_resp = client.get(f"/rest/track-order/{order_id}")
    assert track_resp.status_code == 200
    order = track_resp.json()["data"][0]

    expected_total = Decimal(str(prep["unit_price"])) * prep["quantity"] + Decimal(str(prep["delivery_price"]))
    assert Decimal(str(order["totalPrice"])) == expected_total
    assert order["orderId"] == order_id

    backet_resp = client.get(f"/rest/basket/{bid}")
    assert backet_resp.json()["data"]["Products"] == []


@allure.feature("电商下单与支付结算")
@allure.story("钱包余额不足拦截校验")
def test_checkout_insufficient_wallet_balance_rejected(shopper: dict[str, Any]):
    """
    金融边界 1：新用户钱包余额为 0，强行用 wallet 结算必须被拦截，严防白嫖/负余额
    """
    client = shopper["client"]
    bid = shopper["bid"]
    prep = _prepare_checkout_prerequisites(shopper, quantity=1)

    # TODO 1: 查询当前钱包余额：wallet_resp = client.get("/rest/wallet/balance")
    #         断言 wallet_resp.status_code == 200 且 wallet_resp.json()["data"] == 0

    # TODO 2: 使用 "paymentId": "wallet" 发起 POST f"/rest/basket/{bid}/checkout"
    #         （orderDetails 中 addressId 与 deliveryMethodId 同样传 str(...)）
    #         断言 resp.status_code != 200 且 "Insufficient wallet balance" in resp.text
    wallet_resp = client.get("/rest/wallet/balance")
    assert wallet_resp.status_code == 200 and wallet_resp.json()["data"] == 0

    checkout_payload = {
        "couponData": "bnVsbA==",
        "orderDetails": {
            "paymentId": "wallet",
            "addressId": str(prep["address_id"]),
            "deliveryMethodId": str(prep["delivery_id"]),
        },
    }
    resp = client.post(f"/rest/basket/{bid}/checkout", json=checkout_payload)
    assert resp.status_code != 200 and "Insufficient wallet balance" in resp.text


@allure.feature("电商下单与支付结算")
@allure.story("无效优惠券码拦截校验")
def test_invalid_coupon_rejected(shopper: dict[str, Any]):
    """
    营销边界 2：购物车提交伪造/无效优惠券码，必须返回 404 拒绝
    """
    client = shopper["client"]
    bid = shopper["bid"]

    # TODO 1: 调用 client.put(f"/rest/basket/{bid}/coupon/FAKECOUPON123")
    # TODO 2: 断言 resp.status_code == 404 且 "Invalid coupon" in resp.text
    resp = client.put(f"/rest/basket/{bid}/coupon/FAKECOUPON123")
    assert resp.status_code == 404 and "Invalid coupon" in resp.text
