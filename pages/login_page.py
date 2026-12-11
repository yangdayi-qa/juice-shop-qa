from playwright.sync_api import Locator

from pages.base_page import BasePage


class LoginPage(BasePage):
    """OWASP Juice Shop 登录页 Page Object"""

    EMAIL_INPUT = "#email"
    PASSWORD_INPUT = "#password"
    LOGIN_BTN = "#loginButton"
    ERROR_MSG = ".error"

    def open_login(self) -> None:
        self.goto("/#/login")

    @property
    def error_banner(self) -> Locator:
        return self.page.locator(self.ERROR_MSG)

    def login(self, email: str, password: str) -> None:
        """在登录表单输入邮箱、密码并点击登录按钮"""
        # TODO 1: 使用 self.page.locator(self.EMAIL_INPUT).fill(email)
        #         self.page.locator(self.PASSWORD_INPUT).fill(password)
        #         self.page.locator(self.LOGIN_BTN).click()
        self.page.locator(self.EMAIL_INPUT).fill(email)
        self.page.locator(self.PASSWORD_INPUT).fill(password)
        self.page.locator(self.LOGIN_BTN).click()
