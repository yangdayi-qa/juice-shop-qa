# juice-shop-qa（C 端电商全栈 API + UI + 安全 + 性能自动化测试框架）

基于 **Python + Pytest + Requests + Playwright (POM & Trace) + Locust + Faker + PyYAML + jsonschema + FastAPI + Allure + pytest-cov + Ruff + Docker + GitHub Actions** 从零独立搭建的工业级全栈测开（SDET）旗舰框架与测试平台，被测对象为开源 C 端电商系统 **OWASP Juice Shop**。

> **在线 Allure 测试报告（含环境 / 10 漏洞自动分类 / 构建历史趋势图，GitHub Actions 自动发布）**：https://yangdayi-qa.github.io/juice-shop-qa/

## 核心架构与特性（8 层解耦）
- **配置与可观测基础设施**：
  - `config/` & `utils/config_loader.py`：YAML 环境配置 + 12-Factor 环境变量优先覆盖（`BASE_URL` / `TIMEOUT`）；
  - `utils/logger.py` & `utils/allure_helper.py`：控制台 + `logs/test.log` 双输出结构化日志，以及 `pytest_sessionfinish` 自动生成 Allure `environment.properties` / `categories.json` / `executor.json`（兼容 `xdist` 多进程主控防撞车）；
  - `utils/var_engine.py`：自研轻量级点号路径 JSON 提取器 + 递归 `${var}` 模板渲染引擎，驱动 `data/shop_pipeline.yaml` 5 步声明式业务链路；
  - `utils/snapshot_diff.py` & `data/snapshots/`：自研递归接口基准快照与结构 Diff 引擎（忽略动态时间戳字段，自动检出后端字段缺失、类型漂移与 `bool/int` 错位）；
  - `utils/data_factory.py` & `tools/export_postman.py`：基于 `Faker` 的动态测试数据工厂 + YAML 链路一键导出标准 **Postman / Apipost / Apifox Collection v2.1**（[`docs/juice_shop_postman_collection.json`](docs/juice_shop_postman_collection.json)）；
  - `utils/notifier.py`：飞书 Webhook 告警封装（配套 `unittest.mock.patch` 离线单元测试）。
- **核心发包与业务对象层**：
  - `core/http_client.py`：`Session` 连接池复用、`urllib3.Retry(502/503/504)` 指数退避重试、代理隔离（`trust_env=False`）、Token 自动注入与 Allure 报文证据链挂载；
  - `apis/shop_api.py`（API Object Model）：集中收口业务路径，实现用例层零硬编码 URL；
  - `pages/`（POM 分层）：`BasePage` + `LoginPage` + `ShopPage` + `BasketPage` 完整封装定位与动作，配合 `authed_page`（Cookie + `localStorage/sessionStorage` 注入秒跳登录）与 `guest_page`（真实表单登录 E2E），并接入 **`context.tracing` Playwright Trace Viewer**（失败自动附全屏截图 + `.zip` 交互式录屏回放包至 Allure）；
  - `schemas/product_schema.py`：`jsonschema` 接口响应结构与字段类型契约校验。
- **C 端电商核心闭环与金融级金额校验**：
  - 购物车全生命周期 + 完整下单结算闭环（加购 → 收货地址 → 配送费 → 绑卡 → `checkout` → 订单回执 **`Decimal(str(...))`** 精准核账 → 自动清车），覆盖零余额钱包拦截与无效优惠券 `404` 边界。
- **Playwright API + UI 混合与真实 E2E 闭环（4 条 UI 用例）**：
  - 真实登录表单正/反向 E2E（错误凭证报错校验、真实表单登录 → API 极速加购 2 瓶商品 → 购物车页校验商品名、`3.98` 总价与结算按钮状态）；
  - API 注入态直达商城首页 → POM 搜索并点击加购 → `expect()` 智能等待校验角标 → 后端 API 双断言真实落库；
  - `page.route()` 拦截搜索接口 Mock `500` 异常，验证前端优雅容错不白屏。
- **OWASP Top 10 与金融并发安全矩阵（捕获 10 个真实高危漏洞，详见 [`docs/bug_reports.md`](docs/bug_reports.md)）**：
  - 匿名未登录防越权校验（`401`）；
  - **`BUG-001`（P0）**：购物车水平读越权 IDOR；**`BUG-002`（P0）**：登录 SQL 注入免密登超管；
  - **`BUG-003`（P0）**：注册批量赋值 Mass Assignment 垂直提权；**`BUG-004`（P0）**：购物车负数数量篡改；
  - **`BUG-005`（P0）**：购物车水平写越权 IDOR；**`BUG-006`（P1）**：`/ftp` 敏感目录泄露机密文档；
  - **`BUG-007`（P0）**：订单号水平越权（`/rest/track-order/{id}`）；**`BUG-008`（P0）**：Playwright `page.on("dialog")` 自动化捕获前端 DOM XSS 弹窗；
  - **`BUG-009`（P0）**：`threading.Barrier(5)` 同毫秒 5 路并发重复下单竞态漏洞（1 份购物车生成 5 个重复订单）；**`BUG-010`（P1）**：空购物车仍允许 `checkout` 生成空订单；
  - 全量缺陷用例使用 `@pytest.mark.xfail(raises=AssertionError, strict=True)` 精准追踪并在 Allure `Categories` 自动归类。
- **Locust 混合场景性能压测与 SLA 自动门禁（详见 [`docs/perf_report.md`](docs/perf_report.md)）**：
  - `perf/locustfile.py` 按 **70% 读 : 20% 查 : 10% 写清理** 模型压测，集成 `@events.quitting` 自动 SLA 门禁（失败率 `<= 1%` 且 P95 `<= 500ms`）；
  - 30 并发 20s 实测 **`1,266 reqs / 0.00% 失败 / 63.46 RPS / P95 76ms`**，精准定界 SQLite 写锁导致的长尾抖动。
- **轻量级 Web 测试执行与 AI 根因诊断平台（`platform_app/` + `utils/ai_diagnose.py`）**：
  - 基于 **FastAPI + BackgroundTasks + SQLite + 单页暗黑控制台** 实现「框架 + 平台」双形态：网页端选标签一键触发 Pytest、实时轮询执行状态、SQLite 持久化构建历史与在线查看完整终端日志；
  - 内置 **`🤖 AI 一键诊断`**（`POST /api/runs/{id}/diagnose`）：采用「确定性规则引擎保底防幻觉 + 可选 `LLM_API_KEY` 大模型深度分析」双引擎架构，自动区分环境宕机 / 脚本拼写 / 业务缺陷 / 健康通过；
  - 严守安全红线：`ALLOWED_MARKERS` 白名单 + `subprocess.run(list, shell=False)` 杜绝命令注入，配套 FastAPI `TestClient` + `tmp_path` 隔离库自测。
- **容器化与云端 CI/CD 流水线**：
  - `Dockerfile` + `docker-compose.yml`（带 `healthcheck`）支持一条命令零环境依赖容器化跑测；
  - `.github/workflows/ci.yml` 自动执行 `ruff check .` 静态门禁 → 拉起 Juice Shop → 无头 Chromium 并发跑全量 **38 条用例** + **`pytest-cov` >= 75% 代码覆盖率门禁** → 生成 **Actions Markdown 战报** → 拉取历史 `history/*.json` 发布公网 Allure 报告。

## 快速运行
```bash
# 方式 1：本地虚拟环境运行全量测试 + 覆盖率门禁
docker run -d --name juice-shop -p 3000:3000 bkimminich/juice-shop
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt && playwright install chromium
ruff check . && pytest -n 4 -rx --cov=core --cov=utils --cov=apis --cov=platform_app --cov=tools --cov-report=term-missing --cov-fail-under=75

# 方式 2：一键导出 YAML 链路为 Postman / Apipost Collection JSON
python -m tools.export_postman

# 方式 3：启动 Web 测试执行与 AI 诊断平台（浏览器访问 http://127.0.0.1:8008）
uvicorn platform_app.main:app --port 8008

# 方式 4：Docker Compose 一键全容器化跑测（零本机 Python 环境依赖）
docker compose up --build --abort-on-container-exit
```

## 实测结果
- 全量 **38 条用例**（API + 契约与黄金快照 Diff + 支付闭环 + YAML 链路 + OWASP Top 10 & 金融并发安全 + Playwright E2E/混合 UI + Faker/Postman 导出 + Mock 单测 + FastAPI 平台 & AI 诊断自测）4 进程并发 **`4.57s`** 完成：**`28 passed, 10 xfailed`**，`ruff check .` 零报错，框架核心代码覆盖率 **`78.63%`**（达标 `>= 75%` 门禁）。
