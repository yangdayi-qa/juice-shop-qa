import uuid
from collections.abc import Generator
from typing import Any

import allure
import pytest
from playwright.sync_api import Page, sync_playwright

from core.http_client import HttpClient
from utils.allure_helper import generate_allure_metadata
from utils.config_loader import PROJECT_ROOT, load_config


def _create_authed_shopper() -> dict[str, Any]:
    """
    复用你在 Checkpoint 3 跑通的注册 + 登录逻辑：
    为每条用例创建独立的新顾客，自动注入 Bearer Token 并返回客户端与专属购物车 ID（bid）
    """
    client = HttpClient()
    email = f"shopper_{uuid.uuid4().hex[:8]}@test.local"
    password = "QaPassword@123"

    reg = client.post(
        "/api/Users/",
        json={
            "email": email,
            "password": password,
            "passwordRepeat": password,
            "securityQuestion": {
                "id": 1,
                "question": "Your eldest siblings middle name?",
            },
            "securityAnswer": "qa_answer",
        },
    )
    assert reg.status_code == 201, f"注册测试顾客失败: {reg.text}"

    login = client.post(
        "/rest/user/login",
        json={"email": email, "password": password},
    )
    assert login.status_code == 200, f"测试顾客登录失败: {login.text}"

    auth = login.json()["authentication"]
    client.set_token(auth["token"])
    return {"client": client, "email": email, "bid": auth["bid"], "token": auth["token"]}


@pytest.fixture(scope="function")
def shopper() -> dict[str, Any]:
    """独立已登录顾客 A（自带全新空购物车 bid）"""
    return _create_authed_shopper()


@pytest.fixture(scope="function")
def other_shopper() -> dict[str, Any]:
    """独立已登录顾客 B（Checkpoint 5 水平越权专用）"""
    return _create_authed_shopper()


@pytest.hookimpl(tryfirst=True, hookwrapper=True)
def pytest_runtest_makereport(item: pytest.Item, call: pytest.CallInfo[Any]):
    """记录每条用例的执行阶段结果（setup/call/teardown），供失败自动截图钩子读取"""
    outcome = yield
    rep = outcome.get_result()
    setattr(item, f"rep_{rep.when}", rep)


def _attach_ui_failure_artifacts(page: Page, context: Any, request: pytest.FixtureRequest) -> None:
    """UI 用例失败时：自动截全屏 PNG + 保存 Playwright Trace 时间旅行回放包并挂入 Allure"""
    rep_call = getattr(request.node, "rep_call", None)
    if rep_call and rep_call.failed:
        screenshot = page.screenshot(full_page=True)
        allure.attach(
            screenshot,
            name=f"失败现场截图 - {request.node.name}",
            attachment_type=allure.attachment_type.PNG,
        )
        trace_dir = PROJECT_ROOT / "traces"
        trace_dir.mkdir(parents=True, exist_ok=True)
        trace_path = trace_dir / f"{request.node.name}.zip"
        context.tracing.stop(path=str(trace_path))
        allure.attach.file(
            str(trace_path),
            name=f"Playwright Trace 时间旅行回放包 - {request.node.name}",
            extension="zip",
        )
    else:
        context.tracing.stop()


@pytest.fixture(scope="function")
def guest_page(request: pytest.FixtureRequest) -> Generator[Page, None, None]:
    """未登录访客浏览器页面（跳过欢迎/Cookie 横幅，用于测试真实登录表单正反向场景；失败自动截图+Trace）"""
    base_url = load_config()["base_url"]
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1280, "height": 800})
        context.tracing.start(screenshots=True, snapshots=True, sources=True)
        context.add_cookies(
            [
                {"name": "welcomebanner_status", "value": "dismiss", "url": base_url},
                {"name": "cookieconsent_status", "value": "dismiss", "url": base_url},
            ]
        )
        page = context.new_page()
        yield page
        _attach_ui_failure_artifacts(page, context, request)
        context.close()
        browser.close()


@pytest.fixture(scope="function")
def authed_page(shopper: dict[str, Any], request: pytest.FixtureRequest) -> Generator[Page, None, None]:
    """
    Playwright API+UI 混合提速夹具：
    1. 复用 shopper 夹具通过 API 拿到的 JWT Token 与购物车 ID（bid）
    2. 预注入 Cookie（跳过欢迎弹窗/Cookie 横幅）与 localStorage/sessionStorage（秒跳过 UI 登录）
    3. yield 后置自动检测失败：若用例标红，立刻全屏截图 + Playwright Trace 录屏包挂入 Allure！
    """
    base_url = load_config()["base_url"]
    token = shopper["token"]
    bid = shopper["bid"]

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1280, "height": 800})
        context.tracing.start(screenshots=True, snapshots=True, sources=True)
        context.add_cookies(
            [
                {"name": "welcomebanner_status", "value": "dismiss", "url": base_url},
                {"name": "cookieconsent_status", "value": "dismiss", "url": base_url},
                {"name": "token", "value": token, "url": base_url},
            ]
        )
        page = context.new_page()
        page.add_init_script(
            f"window.localStorage.setItem('token', '{token}');"
            f"window.sessionStorage.setItem('bid', '{bid}');"
        )
        yield page
        _attach_ui_failure_artifacts(page, context, request)
        context.close()
        browser.close()


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    """
    Pytest 全局钩子：在整轮测试结束时自动生成 Allure 的
    environment.properties / categories.json / executor.json 元数据。
    """
    # TODO 1: 防止 pytest-xdist 多进程并发时每个 Worker 重复写文件！
    #         如果 hasattr(session.config, "workerinput") 为真，直接 return
    # TODO 2: 获取命令行传入的报告目录：alluredir = session.config.getoption("--alluredir", default=None)
    # TODO 3: 如果 alluredir 有值，调用 generate_allure_metadata(alluredir)
    if hasattr(session.config,"workerinput"):
        return
    alluredir = session.config.getoption("--alluredir",default=None)
    if alluredir:
        generate_allure_metadata(alluredir)
