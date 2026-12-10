# juice-shop-qa（C 端电商接口与安全越权自动化测试框架）

基于 **Python + Pytest + Requests + PyYAML + Allure** 从零独立搭建的 5 层接口自动化测试框架，被测对象为开源 C 端电商系统 **OWASP Juice Shop**（Docker 一键部署）。

## 核心特性
- **5 层清晰解耦**：`config/`（环境配置）· `utils/`（12-Factor 配置与 YAML 加载）· `core/`（`HttpClient` 统一发包、代理隔离、Token 注入与 Allure 报文证据链）· `data/`（YAML 参数化数据）· `testcases/`（多顾客夹具与用例）。
- **C 端购物完整主链路**：动态注册登录 → `GET` 搜索商品 → `POST` 加购 → `PUT` 改量 → `GET` 查车断言 → `DELETE` 清空闭环。
- **真实安全越权探测 + 已知缺陷追踪**：
  - 匿名未登录防越权校验（`401`）；
  - 双独立顾客夹具（`shopper` / `other_shopper`）探测 **水平越权 IDOR（`BUG-001`）**；
  - 登录接口探测 **SQL 注入万能密码（`BUG-002`）**；
  - 使用 `@pytest.mark.xfail(strict=True)` 追踪已知缺陷并在开发修复后自动提醒转正。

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
- 全量 8 条用例 **`0.28s`** 完成：**`6 passed, 2 xfailed`**（稳定捕获 2 个真实高危安全漏洞）。
