from playwright.sync_api import Page

from utils.config_loader import load_config


class BasePage:
    """POM 基类：统一管理 base_url、页面导航与通用定位能力"""

    def __init__(self, page: Page):
        self.page = page
        self.base_url = load_config()["base_url"]

    def goto(self, hash_path: str = "/#/search") -> None:
        url = f"{self.base_url}/{hash_path.lstrip('/')}"
        self.page.goto(url, wait_until="networkidle")
