# juice-shop-qa（C 端电商接口与安全越权自动化测试框架）

基于 **Python + Pytest + Requests + PyYAML + jsonschema + Allure + GitHub Actions** 从零独立搭建的工业级接口与安全自动化测试框架，被测对象为开源 C 端电商系统 **OWASP Juice Shop**（Docker 一键部署）。

> **在线 Allure 测试报告（GitHub Actions 自动构建发布）**：https://yangdayi-qa.github.io/juice-shop-qa/

## 核心特性
- **清晰分层解耦**：
  - `config/` & `utils/config_loader.py`：YAML 环境配置 + 12-Factor 环境变量优先覆盖（`BASE_URL` / `TIMEOUT`）；
  - `utils/logger.py`：控制台 + `logs/test.log` 双输出结构化日志（记录每条请求的方法、URL、状态码与毫秒耗时）；
  - `core/http_client.py`：`Session` 连接池复用、`urllib3.Retry(502/503/504)` 指数退避重试、代理隔离（`trust_env=False`）、Token 自动注入与 Allure 报文证据链挂载；
  - `schemas/product_schema.py`：`jsonschema` 接口响应结构与字段类型契约校验（防字段漂移与价格异常）；
  - `data/` & `utils/yaml_loader.py`：YAML 参数化数据驱动；
  - `testcases/`：多顾客独立夹具（`shopper` / `other_shopper`）、业务主链路与安全越权探测用例。
- **C 端购物完整主链路**：动态注册登录 → `GET` 搜索商品 → `POST` 加购 → `PUT` 改量 → `GET` 查车断言 → `DELETE` 清空闭环。
- **真实高危安全漏洞自动化探测 + 缺陷闭环追踪（详见 [`docs/bug_reports.md`](docs/bug_reports.md)）**：
  - 匿名未登录防越权校验（`401`）；
  - **`BUG-001`（P0）**：水平读越权 IDOR（顾客 A 携带自己 Token 偷看顾客 B 购物车）；
  - **`BUG-002`（P0）**：登录 SQL 注入（`' OR 1=1--` 免密直登管理员账号）；
  - **`BUG-003`（P0）**：注册批量赋值 Mass Assignment 垂直提权（多传 `"role": "admin"` 直接变超管）；
  - **`BUG-004`（P0）**：购物车负数数量篡改（`quantity=-5` 返回 `200` 引发金额倒扣风险）；
  - **`BUG-005`（P0）**：水平写越权 IDOR（顾客 A 越权 `PUT` 篡改顾客 B 购物车明细数量）；
  - 全量缺陷用例使用 `@pytest.mark.xfail(raises=AssertionError, strict=True)`：防止靶场宕机被误吞，且开发修复后自动 `[XPASS(strict)]` 提醒转正为永久回归用例。
- **云端 CI/CD 无人值守流水线**：`.github/workflows/ci.yml` 通过 GitHub Actions Service Container 自动拉起 `bkimminich/juice-shop`，就绪探测后执行全量测试并自动发布 Allure 报告到 GitHub Pages。

## 快速运行
```bash
# 1. 启动 OWASP Juice Shop 靶场
docker run -d --name juice-shop -p 3000:3000 bkimminich/juice-shop

# 2. 创建虚拟环境并安装依赖
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 3. 运行全量测试（含 XFAIL 缺陷说明）
pytest -rx
```

## 实测结果
- 全量 12 条用例 **`0.44s`** 完成：**`7 passed, 5 xfailed`**（稳定拦截 1 项未登录越权并精准捕获 5 个真实 P0 安全缺陷）。
