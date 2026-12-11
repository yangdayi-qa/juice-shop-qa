from typing import Any

import allure
import pytest
from playwright.sync_api import Page, Route, expect

from pages.shop_page import ShopPage

pytestmark = pytest.mark.ui


@allure.feature("WebUI 混合自动化 (Playwright POM)")
@allure.story("API 注入秒登录 → UI 搜索加购 → API 查库双断言")
def test_ui_search_and_add_to_basket_verified_by_api(authed_page: Page, shopper: dict[str, Any]):
    """
    经典 API + UI 混合架构：
    1. authed_page 夹具已注入 Token 与 Cookie，直接跳过登录与弹窗（提速 5 倍）
    2. 通过 POM 在前端搜索 Apple Juice 并点击 Add to Basket
    3. Playwright expect() 智能等待断言顶部购物车角标变为 1（零 time.sleep）
    4. 同步调用后端 API 校验购物车真实落库（前端渲染 + 后端持久化双断言）
    """
    shop = ShopPage(authed_page)
    shop.open_shop()
    expect(shop.basket_button).to_be_visible()

    # TODO 1: 调用 shop.search_product("Apple Juice")
    # TODO 2: 用 expect(shop.product_card("Apple Juice (1000ml)")).to_be_visible() 断言商品卡片渲染成功
    # TODO 3: 调用 shop.add_product_to_basket("Apple Juice (1000ml)")
    # TODO 4: 用 expect(shop.basket_button).to_contain_text("1") 智能等待断言顶部购物车角标更新为 1
    # TODO 5: 后端 API 双断言：
    #         resp = shopper["client"].get(f"/rest/basket/{shopper['bid']}")
    #         products = resp.json()["data"]["Products"]
    #         断言 len(products) == 1 且 products[0]["name"] == "Apple Juice (1000ml)"
    shop.search_product("Apple Juice")
    expect(shop.product_card("Apple Juice (1000ml)")).to_be_visible()
    shop.add_product_to_basket("Apple Juice (1000ml)")
    expect(shop.basket_button).to_contain_text("1")
    resp = shopper["client"].get(f"/rest/basket/{shopper['bid']}")
    products = resp.json()["data"]["Products"]
    assert len(products) == 1 and products[0]["name"] == "Apple Juice (1000ml)"


@allure.feature("WebUI 混合自动化 (Playwright POM)")
@allure.story("网络拦截 Mock 500 异常 → 验证前端容错不白屏")
def test_ui_handles_search_api_500_gracefully(authed_page: Page):
    """
    前端容错故障注入：
    通过 page.route() 拦截商品搜索接口强行返回 500，验证商城页面不崩溃白屏、导航栏仍可正常交互
    """

    def mock_500(route: Route) -> None:
        route.fulfill(
            status=500,
            content_type="application/json",
            body='{"status":"error","message":"Simulated 500 Internal Server Error"}',
        )

    authed_page.route("**/rest/products/search*", mock_500)

    shop = ShopPage(authed_page)
    shop.open_shop()

    # 页面顶部导航栏依然可见（没有白屏崩溃），且商品卡片数量为 0
    expect(shop.basket_button).to_be_visible()
    expect(authed_page.locator("mat-card", has_text="Apple Juice")).to_have_count(0)
