from typing import Any

import allure
import pytest
from playwright.sync_api import Page, expect

from apis.shop_api import ShopAPI
from pages.basket_page import BasketPage
from pages.login_page import LoginPage
from pages.shop_page import ShopPage

pytestmark = pytest.mark.ui


@allure.feature("WebUI 混合自动化 (Playwright POM)")
@allure.story("真实表单登录反向校验：错误凭证弹出错误提示")
def test_ui_login_negative_shows_error_banner(guest_page: Page):
    login_page = LoginPage(guest_page)
    login_page.open_login()
    login_page.login("not_exist_qa@test.local", "WrongPassword123")
    expect(login_page.error_banner).to_contain_text("Invalid email or password.")


@allure.feature("WebUI 混合自动化 (Playwright POM)")
@allure.story("真实表单登录正向 + API 造数 + 购物车页总价渲染校验")
def test_ui_login_positive_and_basket_total_price(guest_page: Page, shopper: dict[str, Any]):
    """
    端到端完整闭环：
    1. 用刚通过 API 注册好的真实账号走前端表单登录（密码固定为 QaPassword@123）
    2. 验证成功跳转商城页并展示购物车按钮
    3. 复用 ShopAPI 往购物车快速加购 2 瓶 Apple Juice（1.99 * 2 = 3.98）
    4. 打开购物车页 /#/basket，通过 BasketPage 校验商品名、总价 3.98 与结算按钮可点击
    """
    login_page = LoginPage(guest_page)
    login_page.open_login()
    login_page.login(shopper["email"], "QaPassword@123")

    shop_page = ShopPage(guest_page)
    expect(shop_page.basket_button).to_be_visible()

    # API 极速造数：加购 2 瓶 Apple Juice (id=1, price=1.99)
    api = ShopAPI(shopper["client"])
    assert api.add_to_basket(product_id=1, basket_id=shopper["bid"], quantity=2).status_code == 200

    basket_page = BasketPage(guest_page)
    basket_page.open_basket()

    # TODO 2: 使用 Playwright 智能等待 expect() 断言以下 3 项：
    #         1) expect(basket_page.item_row("Apple Juice (1000ml)")).to_be_visible()
    #         2) expect(basket_page.total_price).to_contain_text("3.98")
    #         3) expect(basket_page.checkout_button).to_be_enabled()
    expect(basket_page.item_row("Apple Juice (1000ml)")).to_be_visible()
    expect(basket_page.total_price).to_contain_text("3.98")
    expect(basket_page.checkout_button).to_be_enabled
