from playwright.sync_api import Locator

from pages.base_page import BasePage


class BasketPage(BasePage):
    """OWASP Juice Shop 购物车结算页 Page Object"""

    TOTAL_PRICE = "#price"
    CHECKOUT_BTN = "#checkoutButton"

    def open_basket(self) -> None:
        self.goto("/#/basket")

    def item_row(self, product_name: str) -> Locator:
        return self.page.locator("mat-row", has_text=product_name).first

    @property
    def total_price(self) -> Locator:
        return self.page.locator(self.TOTAL_PRICE)

    @property
    def checkout_button(self) -> Locator:
        return self.page.locator(self.CHECKOUT_BTN)
