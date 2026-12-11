# 百机操演 · `juice-shop-qa`（C 端电商独立自动化测试框架）通关进度本

> **项目定位**：从零亲手搭建的独立 Python 接口与安全自动化测试框架（被测对象：`OWASP Juice Shop` 真实 C 端电商）  
> **开始日期**：2026-12-10  
> **核心锻炼点**：亲手手写框架每一层（配置加载器 → HTTP 核心客户端 → YAML 数据驱动 → 业务主链路 → 真实安全越权抓 Bug）

---

## 里程碑总览（5 大 Checkpoint）

| 关卡 | 核心目标 | 核心手写文件 | 状态 |
| :---: | :--- | :--- | :---: |
| **Checkpoint 1** | 拉起 Juice Shop 靶场 + 手写配置加载器（YAML + 环境变量覆盖） | `utils/config_loader.py` | ✅ 已通关 |
| **Checkpoint 2** | 从零手写框架心脏 `HttpClient`（Session / Token / 日志 / Allure 挂载） | `core/http_client.py` | ✅ 已通关 |
| **Checkpoint 3** | 手写 YAML 数据驱动引擎 + 登录/注册正反向参数化用例 | `utils/yaml_loader.py` / `testcases/test_auth.py` | ✅ 已通关 |
| **Checkpoint 4** | 手写动态用户夹具 + 电商购物完整主链路（搜索→加购→改量→清理） | `testcases/conftest.py` / `testcases/test_shop_flow.py` | ✅ 已通关 |
| **Checkpoint 5** | 真实安全越权自动化（水平越权偷看他人购物车 + 异常参数漏洞）与缺陷报告 | `testcases/test_security.py` | ✅ 已通关 |
| **Checkpoint 6** | 【二期】电商高危安全深挖：批量赋值提权 + 负数改量 + 水平越权篡改 | `testcases/test_security.py` | ✅ 已通关 |
| **Checkpoint 7** | 【二期】框架工业化升级：`urllib3.Retry` + 统一日志器 + `jsonschema` 契约校验 | `utils/logger.py` / `core/http_client.py` / `schemas/` | ✅ 已通关 |
| **Checkpoint 8** | 【二期】GitHub Actions 云端自动拉起 Juice Shop + 在线 Allure 报告 | `.github/workflows/ci.yml` | ✅ 已通关 |
| **Checkpoint 9** | 【二期】输出大厂标准安全缺陷报告集（模拟禅道/Jira） | `docs/bug_reports.md` | ✅ 已通关 |
| **Checkpoint 10** | 【三期·A】电商下单支付完整闭环 + `Decimal` 精准算账 + 余额/优惠券边界 | `testcases/test_checkout_flow.py` | ✅ 已通关 |
| **Checkpoint 11** | 【三期·C】点亮公网 Allure 历史趋势图/环境/分类 + `xdist` 并发 + `ruff` 门禁 | `conftest.py` / `ci.yml` | ✅ 已通关 |
| **Checkpoint 12** | 【三期·B】Playwright POM 架构 + API/UI 混合提速 + 失败自动截图 + 云端无头 UI | `pages/` / `testcases/test_ui_shop.py` | ✅ 已通关 |
| **Checkpoint 13** | 【四期·1】`apis/` 业务接口对象层 + YAML 链式 `${var}` 变量提取/替换引擎 | `apis/` / `utils/var_engine.py` | ✅ 已通关 |
| **Checkpoint 14** | 【四期·2】打穿 OWASP Top 10（`/ftp` 泄露 + 订单 IDOR + Playwright XSS 抓 8 漏洞） | `testcases/test_security.py` / `docs/bug_reports.md` | ✅ 已通关 |
| **Checkpoint 15** | 【四期·3】Locust 电商混合场景压测 + SLA 断言 + Node.js 瓶颈分析报告 | `perf/locustfile.py` / `docs/perf_report.md` | ✅ 已通关 |
| **Checkpoint 16** | 【四期·4】Docker 一键容器化跑测 + GitHub Actions Markdown 战报 + 飞书告警器 | `Dockerfile` / `utils/notifier.py` / `ci.yml` | ✅ 已通关 |
| **Checkpoint 17** | 【五期·平台化】FastAPI + SQLite 轻量测试执行平台（白名单防注入 + 异步调度 + Web 看板 + 自测） | `platform_app/` / `testcases/test_platform_api.py` | ✅ 已通关 |
| **Checkpoint 18** | 【五期·金融并发】`Barrier` 5 路同步并发下单幂等性探测（打出真 Bug `BUG-009/010`） | `testcases/test_concurrency_idempotency.py` | ✅ 已通关 |
| **Checkpoint 19** | 【五期·AI+QA】AI 失败根因自动诊断器并集成进 FastAPI Web 看板 | `utils/ai_diagnose.py` / `platform_app/` | ✅ 已通关 |
| **Checkpoint 20** | 【六期·自动化深挖】接口基准快照与递归 Diff 引擎（忽略动态字段 + 抓字段缺失/类型漂移） | `utils/snapshot_diff.py` / `testcases/test_snapshot_contract.py` | ✅ 已通关 |
| **Checkpoint 21** | 【六期·UI 深度】Playwright 真实表单登录 POM + 购物车页 + 失败 Trace 录屏回放 | `pages/login_page.py` / `testcases/test_ui_e2e.py` | ✅ 已通关 |
| **Checkpoint 22** | 【六期·质量内建】`Faker` 数据工厂 + `pytest-cov` 覆盖率门禁 + 一键导出 Postman/Apipost Collection | `utils/data_factory.py` / `tools/export_postman.py` | ✅ 已通关 |

---

## 踩坑与复盘记录
- **Checkpoint 1（2026-12-10）**：亲手独立写完 `utils/config_loader.py`（`yaml.safe_load` + `BASE_URL`/`TIMEOUT` 环境变量优先覆盖 + `rstrip("/")`），一次跑通两条自测；注意编码拼写为 `utf-8`（非 `uft-8`）。
- **Checkpoint 2（2026-12-10）**：完成 `core/http_client.py`（Session + `trust_env=False` + `set_token` + 统一 `request()` 挂 Allure 附件 + `get/post/put/delete`），直连真实 `OWASP Juice Shop` 搜出苹果汁商品（`200`，`22.1ms`），吃透 `self` 实例隔离与 `**kwargs` 打包/拆包透传。
- **Checkpoint 3（2026-12-10）**：独立完成 `utils/yaml_loader.py` 与 `testcases/test_auth.py`（YAML 参数化 3 条异常登录 + 动态注册登录正向，`4 passed in 0.14s`），学会看 `SyntaxError` 箭头 `^` 秒定位列表 `[]` vs 字典 `{}` 写法错误，并在 `pytest.ini` 开启中文用例名防转义。
- **Checkpoint 4（2026-12-10）**：亲手写通 C 端电商 5 步购物全链路 `test_shop_flow.py`（`GET` 搜商品 → `POST` 加购 → `PUT` 改数量 → `GET` 查车 → `DELETE` 清空），彻底吃透 `assert` 可断言任意布尔条件表达式。
- **Checkpoint 5（2026-12-10 · 全线结项！）**：亲手写完 `test_security.py`，跑出 **`6 passed, 2 xfailed in 0.28s`**——验证匿名 `401` 拦截，并用 `@pytest.mark.xfail(strict=True)` 精准捕获并追踪 `OWASP Juice Shop` 2 个真实高危漏洞（`BUG-001` 水平越权 IDOR 偷看他人购物车、`BUG-002` 登录 SQL 注入 `' OR 1=1--` 免密登超管）。
- **Checkpoint 6（2026-12-11 · 二期安全深挖）**：新增 3 条高危安全用例并全部实锤捕获（`6 passed, 5 xfailed in 0.39s`）：`BUG-003` 批量赋值垂直提权（Mass Assignment 注册传 `role=admin`）、`BUG-004` 购物车负数改量（`quantity=-5`）、`BUG-005` 水平写越权篡改他人购物车明细；实战体会了 `strict=True` 当场揪出 `201 vs 200` 跳过断言导致的 `[XPASS(strict)]` 假绿，并升级全量 `xfail` 加上 `raises=AssertionError` 防止靶场宕机异常被误吞。
- **Checkpoint 7（2026-12-11 · 框架工业化升级）**：完成 `utils/logger.py` 双输出日志器、`core/http_client.py` 集成 `urllib3.Retry(502/503/504)` 与请求耗时日志、以及 `schemas/product_schema.py` 商品契约校验（`7 passed, 5 xfailed in 0.41s`）；**真实日志连立两功**：先后揪出 `BUG-005` 路径少打 `s`（`500`）与 `quantity: 99` 触发库存上限（`400`），改为 `quantity: 2` 后彻底验证真写越权！
- **Checkpoint 8 & 9（2026-12-11 · 二期全线收官！）**：云端 GitHub Actions Service Container 自动拉起 `bkimminich/juice-shop` 并跑通全量 12 条用例（`536ms`，`7 passed / 5 xfailed`，4 大 Feature 模块清晰展示），在线 Allure 报告成功部署至 https://yangdayi-qa.github.io/juice-shop-qa/ ；同步沉淀 5 份大厂标准 P0 安全缺陷单至 `docs/bug_reports.md`。
- **Checkpoint 10（2026-12-11 · 三期路线 A 通关！）**：手写 `testcases/test_checkout_flow.py`（`3 passed in 0.35s`），打通银行卡完整下单结算 + `Decimal(str(...))` 金融级精准算账（`1.99*2 + 0.99 = 4.97`）+ 下单后购物车自动清空校验，并覆盖零余额钱包拦截与伪造优惠券 `404` 拦截边界。
- **Checkpoint 11（2026-12-11 · 三期路线 C 通关！）**：手写 `utils/allure_helper.py` 与 `conftest.py` `pytest_sessionfinish` 主控防并发撞车钩子，生成 `environment.properties` / `categories.json` / `executor.json`；升级 `ci.yml` 集成 `ruff check .` 静态代码门禁（首次即抓出 30 处误导入与风格问题并一键清理）、`pytest -n auto` 并发执行（`10 passed, 5 xfailed in 0.95s`）以及拉取 GitHub Pages `history/*.json` 点亮公网 **TREND 趋势曲线**！
- **Checkpoint 12（2026-12-11 · 12 关全线大满贯🏆！）**：零提示独立手写 Playwright POM（`pages/shop_page.py`）与 API/UI 混合用例（`testcases/test_ui_shop.py`），实现 Token+Cookie 注入秒跳登录与弹窗、UI 加购→后端 API 双断言、`page.route()` Mock 500 容错验证与 `pytest_runtest_makereport` 失败自动截图；全仓 **`ruff check .` 一次零报错** + 4 进程并发 **`12 passed, 5 xfailed in 2.49s`**（15 API + 2 UI）！
- **Checkpoint 13（2026-12-11 · 四期第 1 关一次过！）**：零提示独立手写 `apis/shop_api.py`（业务接口对象层收口 URL）和 `utils/var_engine.py`（点号路径 JSON 提取器 + 递归 `${var}` 模板渲染引擎），驱动 5 步 `data/shop_pipeline.yaml` 声明式链路一次全绿（`2 passed in 0.29s`，`ruff` 零报错）。
- **Checkpoint 14（2026-12-11 · 四期第 2 关一次过！）**：零提示独立手写 3 条 OWASP Top 10 高危漏洞用例（`BUG-006` `/ftp` 敏感目录暴露、`BUG-007` 订单号水平越权、`BUG-008` Playwright `page.on("dialog")` 自动捕获 DOM XSS 弹窗），安全专项达 **`1 passed, 8 xfailed in 2.32s`**，全部 8 个缺陷单已同步归档至 `docs/bug_reports.md`。
- **Checkpoint 15（2026-12-11 · 四期第 3 关通关！）**：手写 `perf/locustfile.py`（70% 读 / 20% 查 / 10% 写清理 + `@events.quitting` 自动 SLA 性能门禁），30 并发 20s 实测 **`1,266 reqs / 0.00% 失败 / 63.46 RPS / P95 76ms`**，SLA 门禁一次通过（exit code 0），精准定界 SQLite 写锁导致的 `POST /api/BasketItems` P50 16ms → P95 120ms 长尾抖动，输出专业报告 `docs/perf_report.md`。
- **Checkpoint 16（2026-12-11 · 16 关全线大满贯🏆！）**：零提示手写 `utils/notifier.py` 飞书告警模块（配套 `unittest.mock.patch` 离线单测）、落地 `Dockerfile` + `docker-compose.yml`（带 `healthcheck` 容器化一键跑测）以及 GitHub Actions `$GITHUB_STEP_SUMMARY` Markdown 战报；全仓 **`ruff check .` 零报错** + 4 进程并发跑满全部 **24 条全栈用例（`16 passed, 8 xfailed in 4.46s`）**！
- **Checkpoint 17（2026-12-11 · 五期测开平台化上线🚀！）**：完成 `platform_app/` 轻量级 **FastAPI + SQLite 测试执行与质量看板平台**，手写 `build_pytest_cmd`（`ALLOWED_MARKERS` 白名单 + `subprocess` 列表防命令注入）与 `parse_pytest_summary` 正则汇总解析器；实机在 `http://127.0.0.1:8008` 页面一键触发 `#1 smoke`（`5/0/0，1.1s`）与 `#2 all`（**`19 passed, 8 xfailed, 4.06s`**）全量回归并实时查看日志与 SQLite 历史落库！全仓总用例达 **27 条**。
- **Checkpoint 18（2026-12-11 · 金融并发幂等十连击！）**：零提示独立手写 `testcases/test_concurrency_idempotency.py`，用 `threading.Barrier(5)` + `ThreadPoolExecutor(5)` + 每线程独立 `HttpClient` 同毫秒并发冲击下单接口，一举打出 **P0 金融并发重复下单漏洞 `BUG-009`**（1 份购物车瞬间生成 5 笔重复订单）与 **空车下单漏洞 `BUG-010`**（`2 xfailed in 0.50s`，`ruff` 零报错），缺陷库扩充至 **10 个真实缺陷**！
- **Checkpoint 19（2026-12-11 · 19 关五期大圆满🏆！）**：完成 `utils/ai_diagnose.py`（确定性规则引擎 + 可选 `LLM_API_KEY` 大模型双引擎失败根因诊断器）并接入 FastAPI `/api/runs/{id}/diagnose` 与 Web 看板「🤖 AI 一键诊断」按钮；全仓 **`ruff check .` 零报错** + 4 进程并发跑满 **31 条全栈用例（`21 passed, 10 xfailed in 3.69s`）**！
- **Checkpoint 20（2026-12-11 · 六期第 1 关通关！）**：手写递归基准快照引擎 `utils/snapshot_diff.py`（`DEFAULT_IGNORE_KEYS` 忽略动态时间戳 + 递归检出字段缺失与类型漂移），驱动商品搜索与配送方式接口快照回归一次通过（`3 passed in 0.17s`，总用例达 **34 条**）。
- **Checkpoint 21（2026-12-11 · 六期第 2 关通关！）**：手写 `pages/login_page.py` + `testcases/test_ui_e2e.py`（真实登录表单反向报错 + 正向登录+API 造数+购物车页总价 `3.98` 渲染校验，4 条 UI 全绿 `4.96s`），并实战触发验证了 `conftest.py` 的 **Playwright Trace Viewer (`context.tracing`)** 失败自动录制 `1.1 MB` 回放包钩子！
- **Checkpoint 22（2026-12-11 · 22 关六期全线大满贯🏆！）**：完成 `utils/data_factory.py`（`Faker` 随机用户/10 位手机号地址/16 位支付卡工厂，100% 自测覆盖并通过真实 Juice Shop 校验）、`tools/export_postman.py`（正则 `${var}` → `{{var}}` 一键导出 5 步标准 Postman/Apipost v2.1 Collection 至 `docs/juice_shop_postman_collection.json`）以及 `pytest-cov` 覆盖率门禁（`--cov-fail-under=75` 实测 **`78.63%`** 达标并接入 CI）；全仓 **`ruff check .` 零报错** + 4 进程并发跑满 **38 条全栈用例（`28 passed, 10 xfailed in 4.57s`）**！
