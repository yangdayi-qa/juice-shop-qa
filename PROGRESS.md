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
| **Checkpoint 8** | 【二期】GitHub Actions 云端自动拉起 Juice Shop + 在线 Allure 报告 | `.github/workflows/ci.yml` | 🚀 已推送待云端验证 |
| **Checkpoint 9** | 【二期】输出大厂标准安全缺陷报告集（模拟禅道/Jira） | `docs/bug_reports.md` | ✅ 已通关 |

---

## 踩坑与复盘记录
- **Checkpoint 1（2026-12-10）**：亲手独立写完 `utils/config_loader.py`（`yaml.safe_load` + `BASE_URL`/`TIMEOUT` 环境变量优先覆盖 + `rstrip("/")`），一次跑通两条自测；注意编码拼写为 `utf-8`（非 `uft-8`）。
- **Checkpoint 2（2026-12-10）**：完成 `core/http_client.py`（Session + `trust_env=False` + `set_token` + 统一 `request()` 挂 Allure 附件 + `get/post/put/delete`），直连真实 `OWASP Juice Shop` 搜出苹果汁商品（`200`，`22.1ms`），吃透 `self` 实例隔离与 `**kwargs` 打包/拆包透传。
- **Checkpoint 3（2026-12-10）**：独立完成 `utils/yaml_loader.py` 与 `testcases/test_auth.py`（YAML 参数化 3 条异常登录 + 动态注册登录正向，`4 passed in 0.14s`），学会看 `SyntaxError` 箭头 `^` 秒定位列表 `[]` vs 字典 `{}` 写法错误，并在 `pytest.ini` 开启中文用例名防转义。
- **Checkpoint 4（2026-12-10）**：亲手写通 C 端电商 5 步购物全链路 `test_shop_flow.py`（`GET` 搜商品 → `POST` 加购 → `PUT` 改数量 → `GET` 查车 → `DELETE` 清空），彻底吃透 `assert` 可断言任意布尔条件表达式。
- **Checkpoint 5（2026-12-10 · 全线结项！）**：亲手写完 `test_security.py`，跑出 **`6 passed, 2 xfailed in 0.28s`**——验证匿名 `401` 拦截，并用 `@pytest.mark.xfail(strict=True)` 精准捕获并追踪 `OWASP Juice Shop` 2 个真实高危漏洞（`BUG-001` 水平越权 IDOR 偷看他人购物车、`BUG-002` 登录 SQL 注入 `' OR 1=1--` 免密登超管）。
- **Checkpoint 6（2026-12-11 · 二期安全深挖）**：新增 3 条高危安全用例并全部实锤捕获（`6 passed, 5 xfailed in 0.39s`）：`BUG-003` 批量赋值垂直提权（Mass Assignment 注册传 `role=admin`）、`BUG-004` 购物车负数改量（`quantity=-5`）、`BUG-005` 水平写越权篡改他人购物车明细；实战体会了 `strict=True` 当场揪出 `201 vs 200` 跳过断言导致的 `[XPASS(strict)]` 假绿，并升级全量 `xfail` 加上 `raises=AssertionError` 防止靶场宕机异常被误吞。
- **Checkpoint 7（2026-12-11 · 框架工业化升级）**：完成 `utils/logger.py` 双输出日志器、`core/http_client.py` 集成 `urllib3.Retry(502/503/504)` 与请求耗时日志、以及 `schemas/product_schema.py` 商品契约校验（`7 passed, 5 xfailed in 0.41s`）；**真实日志连立两功**：先后揪出 `BUG-005` 路径少打 `s`（`500`）与 `quantity: 99` 触发库存上限（`400`），改为 `quantity: 2` 后彻底验证真写越权！
