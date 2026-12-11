# juice-shop-qa（C 端电商全栈 API + UI + 安全自动化测试框架）

基于 **Python + Pytest + Requests + Playwright (POM) + PyYAML + jsonschema + Allure + Ruff + GitHub Actions** 从零独立搭建的工业级全栈自动化测试框架，被测对象为开源 C 端电商系统 **OWASP Juice Shop**（Docker 一键部署）。

> **在线 Allure 测试报告（含环境 / 缺陷自动分类 / 构建历史趋势图，GitHub Actions 自动发布）**：https://yangdayi-qa.github.io/juice-shop-qa/

## 核心特性
- **清晰分层解耦**：
  - `config/` & `utils/config_loader.py`：YAML 环境配置 + 12-Factor 环境变量优先覆盖（`BASE_URL` / `TIMEOUT`）；
  - `utils/logger.py` & `utils/allure_helper.py`：控制台 + `logs/test.log` 双输出结构化日志，以及 `pytest_sessionfinish` 自动生成 Allure `environment.properties` / `categories.json` / `executor.json`（兼容 `xdist` 多进程主控防撞车）；
  - `core/http_client.py`：`Session` 连接池复用、`urllib3.Retry(502/503/504)` 指数退避重试、代理隔离（`trust_env=False`）、Token 自动注入与 Allure 报文证据链挂载；
  - `pages/`（POM 分层）：`BasePage` + `ShopPage` 封装定位与动作，配合 `authed_page`（Cookie + `localStorage/sessionStorage` 注入秒跳登录与弹窗）与 `pytest_runtest_makereport` 失败自动全屏截图挂入 Allure；
  - `schemas/product_schema.py`：`jsonschema` 接口响应结构与字段类型契约校验（防字段漂移与价格异常）；
  - `data/` & `utils/yaml_loader.py`：YAML 参数化数据驱动；
  - `testcases/`：多顾客独立夹具（`shopper` / `other_shopper`）、购物/下单支付主链路、安全越权探测与 Playwright 混合 UI 用例。
- **C 端电商核心闭环与金融级金额校验**：
  - 购物车全生命周期（`GET` 搜商品 → `POST` 加购 → `PUT` 改量 → `GET` 查车 → `DELETE` 清空）；
  - 完整下单结算闭环（加购 → 收货地址 → 配送费 → 绑卡 → `checkout` → 订单回执 **`Decimal(str(...))`** 精准核账 → 购物车自动清空），覆盖零余额钱包拦截与无效优惠券 `404` 边界。
- **Playwright API + UI 混合架构与容错测试**：
  - API 注入态直达商城首页 → POM 搜索并点击加购 → `expect()` 智能等待校验角标 → 后端 API 双断言真实落库；
  - `page.route()` 拦截搜索接口 Mock `500` 异常，验证前端优雅容错不白屏。
- **真实高危安全漏洞自动化探测 + 缺陷闭环追踪（详见 [`docs/bug_reports.md`](docs/bug_reports.md)）**：
  - 匿名未登录防越权校验（`401`）；
  - **`BUG-001`（P0）**：水平读越权 IDOR（顾客 A 携带自己 Token 偷看顾客 B 购物车）；
  - **`BUG-002`（P0）**：登录 SQL 注入（`' OR 1=1--` 免密直登管理员账号）；
  - **`BUG-003`（P0）**：注册批量赋值 Mass Assignment 垂直提权（多传 `"role": "admin"` 直接变超管）；
  - **`BUG-004`（P0）**：购物车负数数量篡改（`quantity=-5` 返回 `200` 引发金额倒扣风险）；
  - **`BUG-005`（P0）**：水平写越权 IDOR（顾客 A 越权 `PUT` 篡改顾客 B 购物车明细数量）；
  - 全量缺陷用例使用 `@pytest.mark.xfail(raises=AssertionError, strict=True)`：防止靶场宕机被误吞，并在 Allure `Categories` 自动归类。
- **云端 CI/CD 无人值守流水线**：`.github/workflows/ci.yml` 自动执行 `ruff check .` 静态代码门禁、Service Container 拉起 `bkimminich/juice-shop`、安装 Chromium 无头跑全量 `pytest -n auto`、拉取历史 `history/*.json` 生成 **TREND 趋势曲线**并发布至 GitHub Pages。

## 快速运行
```bash
# 1. 启动 OWASP Juice Shop 靶场
docker run -d --name juice-shop -p 3000:3000 bkimminich/juice-shop

# 2. 创建虚拟环境并安装依赖与浏览器
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium

# 3. 静态门禁 + 4 进程并发全量测试（15 API + 2 UI）
ruff check . && pytest -n 4 -rx
```

## 实测结果
- 全量 **17 条用例**（15 API + 2 Playwright UI）4 进程并发 **`2.49s`** 完成：**`12 passed, 5 xfailed`**，代码规范门禁 `ruff check .` 零报错。
