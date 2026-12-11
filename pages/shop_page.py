from playwright.sync_api import Locator

from pages.base_page import BasePage


class ShopPage(BasePage):
    """OWASP Juice Shop 商城首页 Page Object（元素定位与业务动作封装）"""

    SEARCH_ICON = "#searchQuery"
    SEARCH_INPUT = "#searchQuery input"
    BASKET_BTN = "button[aria-label='Show the shopping cart']"
    ADD_TO_BASKET_BTN = "button[aria-label='Add to Basket']"

    def open_shop(self) -> None:
        """打开商城搜索首页"""
        self.goto("/#/search")

    @property
    def basket_button(self) -> Locator:
        """顶部导航栏「Your Basket」购物车按钮（包含数量角标）"""
        return self.page.locator(self.BASKET_BTN)

    def product_card(self, product_name: str) -> Locator:
        """
        按商品名定位商品卡片（使用 has_text 精准过滤，避免误抓 Juice Shop 顶部挑战弹窗 mat-card）
        """
        return self.page.locator("mat-card", has_text=product_name).first

    def search_product(self, keyword: str) -> None:
        """在顶部搜索栏输入关键词并回车搜索"""
        # TODO 1: 点击搜索图标：self.page.locator(self.SEARCH_ICON).click()
        # TODO 2: 定位输入框 search_input = self.page.locator(self.SEARCH_INPUT)
        #         调用 search_input.fill(keyword) 和 search_input.press("Enter")
        self.page.locator(self.SEARCH_ICON).click()
        search_input = self.page.locator(self.SEARCH_INPUT)
        search_input.fill(keyword)
        search_input.press("Enter")

    def add_product_to_basket(self, product_name: str) -> None:
        """在指定商品卡片内点击「Add to Basket」按钮"""
        # TODO 3: 调用 self.product_card(product_name).locator(self.ADD_TO_BASKET_BTN).click()
        self.product_card(product_name).locator(self.ADD_TO_BASKET_BTN).click()
