# OWASP Juice Shop 接口与安全缺陷报告集（模拟禅道 / Jira 标准）

> **被测系统**：`OWASP Juice Shop`（Docker `bkimminich/juice-shop:latest`）  
> **自动化追踪工程**：`https://github.com/yangdayi-qa/juice-shop-qa`  
> **测试负责人**：杨大亿｜**日期**：2026-12-11  
> **追踪方式**：全部缺陷均已纳入 `testcases/test_security.py` 并通过 `@pytest.mark.xfail(raises=AssertionError, strict=True)` 持续回归追踪；开发修复后 CI 将自动触发 `XPASS` 提醒转正为永久防御用例。

---

## 缺陷汇总表

| 缺陷编号 | 缺陷标题 | 严重等级 | OWASP 分类 | 关联自动化用例 | 状态 |
| :---: | :--- | :---: | :--- | :--- | :---: |
| **BUG-001** | 水平越权（IDOR 读）：顾客 A 可查看顾客 B 购物车 | **P0 致命** | API1:2023 BOLA | `test_horizontal_idor_view_other_basket` | Open (`XFAIL`) |
| **BUG-002** | 登录接口 SQL 注入：`' OR 1=1--` 免密直登超管 | **P0 致命** | A03:2021 Injection | `test_sql_injection_login_bypass` | Open (`XFAIL`) |
| **BUG-003** | 注册批量赋值垂直提权：传 `role=admin` 变管理员 | **P0 致命** | API3:2023 BOPLA | `test_mass_assignment_register_admin` | Open (`XFAIL`) |
| **BUG-004** | 购物车修改数量未校验非负：`quantity=-5` 放行 | **P0 致命** | 业务资金安全 | `test_negative_quantity_in_basket` | Open (`XFAIL`) |
| **BUG-005** | 水平越权（IDOR 写）：顾客 A 可篡改顾客 B 购物车数量 | **P0 致命** | API1:2023 BOLA | `test_horizontal_idor_modify_other_basket_item` | Open (`XFAIL`) |
| **BUG-006** | 敏感目录暴露：匿名访问 `/ftp` 泄露 `acquisitions.md` 等机密文件 | **P1 高危** | A05:2021 Misconfig | `test_sensitive_ftp_directory_exposed` | Open (`XFAIL`) |
| **BUG-007** | 订单水平越权（Order IDOR）：顾客 A 可偷看顾客 B 订单金额与明细 | **P0 致命** | API1:2023 BOLA | `test_order_tracking_idor_leaks_other_user_order` | Open (`XFAIL`) |
| **BUG-008** | 前端 DOM XSS 注入：搜索框参数 `<iframe src=javascript:...>` 弹窗执行 | **P0 致命** | A03:2021 XSS | `test_dom_xss_in_search_query` | Open (`XFAIL`) |
| **BUG-009** | 并发重复下单（缺失幂等锁）：5 路并发提交同购物车瞬间生成 5 个重复订单 | **P0 致命** | 金融并发安全 | `test_concurrent_checkout_idempotency_prevents_double_order` | Open (`XFAIL`) |
| **BUG-010** | 空购物车下单未拦截：0 商品购物车仍可 `checkout` 生成空订单并扣运费 | **P1 高危** | 业务资金安全 | `test_empty_basket_checkout_rejected` | Open (`XFAIL`) |

---

## 缺陷明细（证据链完整版）

### BUG-001：水平越权（IDOR 读）——顾客 A 持自己 Token 可查看顾客 B 购物车
- **严重等级**：P0（致命 · 隐私泄露）
- **前置条件**：顾客 A（Token A，`bid_a`）与顾客 B（Token B，`bid_b`）均已登录；顾客 B 购物车中已加入商品。
- **复现步骤**：
  ```bash
  curl -H "Authorization: Bearer <TOKEN_A>" http://127.0.0.1:3000/rest/basket/<BID_B>
  ```
- **预期结果**：返回 `401 Unauthorized` 或 `403 Forbidden`，禁止跨用户查看购物车。
- **实际结果**：返回 `200 OK`，完整泄露顾客 B 的购物车商品明细与价格。
- **根因与修复建议**：`GET /rest/basket/:id` 仅校验了用户是否登录，未校验路径参数 `:id` 是否归属于当前 JWT 中的 `bid`。修复：在服务端强校验 `Number(req.params.id) === authenticatedUser.bid`，不匹配直接返回 `403`。

---

### BUG-002：登录接口 SQL 注入漏洞——万能密码免密登录管理员
- **严重等级**：P0（致命 · 认证绕过）
- **复现步骤**：
  ```bash
  curl -X POST http://127.0.0.1:3000/rest/user/login \
    -H "Content-Type: application/json" \
    -d '{"email": "'"'"' OR 1=1--", "password": "wrong_password"}'
  ```
- **预期结果**：返回 `401 Unauthorized`（`Invalid email or password.`）。
- **实际结果**：返回 `200 OK`，直接签发管理员 `admin@juice-sh.op` 的有效 JWT Token。
- **根因与修复建议**：登录查询直接拼接 `req.body.email` 到 SQL 字符串中。修复：全部改用 ORM / 参数化占位符（Prepared Statement），绝不拼接用户输入。

---

### BUG-003：注册接口批量赋值（Mass Assignment）垂直提权
- **严重等级**：P0（致命 · 垂直越权）
- **复现步骤**：
  ```bash
  curl -X POST http://127.0.0.1:3000/api/Users/ \
    -H "Content-Type: application/json" \
    -d '{"email":"hacker@test.local","password":"QaPassword@123","passwordRepeat":"QaPassword@123","role":"admin","securityQuestion":{"id":1},"securityAnswer":"a"}'
  ```
- **预期结果**：忽略客户端传入的 `role` 字段（强制落库为 `customer`）或返回 `400/403` 拒绝。
- **实际结果**：返回 `201 Created`，响应 `data.role` 为 `"admin"`，普通注册直接获取管理员权限。
- **根因与修复建议**：服务端直接将 `req.body` 整体透传给 Sequelize `UserModel.create()`。修复：后端使用严格 DTO 字段白名单，仅允许写入 `email/password/securityAnswer`，`role` 由服务端硬编码为 `customer`。

---

### BUG-004：修改购物车商品数量未校验正整数（资金倒扣风险）
- **严重等级**：P0（致命 · 资损薅羊毛）
- **复现步骤**：
  ```bash
  curl -X PUT http://127.0.0.1:3000/api/BasketItems/<ITEM_ID> \
    -H "Authorization: Bearer <TOKEN>" \
    -H "Content-Type: application/json" \
    -d '{"quantity": -5}'
  ```
- **预期结果**：返回 `400 Bad Request` 或 `422 Unprocessable Entity`，拒绝负数与 0 数量。
- **实际结果**：返回 `200 OK`，数据库成功保存 `quantity: -5`，结账时可能产生负金额订单导致资损。
- **根因与修复建议**：后端仅校验了库存上限（`quantity <= stock`），未校验下限（`quantity >= 1`）。修复：在控制器与数据库约束层强制校验 `Number.isInteger(quantity) && quantity >= 1`。

---

### BUG-005：水平越权（IDOR 写）——顾客 A 越权修改顾客 B 购物车明细
- **严重等级**：P0（致命 · 越权篡改）
- **复现步骤**：顾客 B 加购拿到 `item_id_b`，顾客 A 持自己 Token 请求：
  ```bash
  curl -X PUT http://127.0.0.1:3000/api/BasketItems/<ITEM_ID_B> \
    -H "Authorization: Bearer <TOKEN_A>" \
    -H "Content-Type: application/json" \
    -d '{"quantity": 2}'
  ```
- **预期结果**：返回 `401` 或 `403`，拒绝修改非本人购物车明细。
- **实际结果**：返回 `200 OK`，顾客 B 购物车中该商品数量被静默篡改为 `2`。
- **根因与修复建议**：`PUT /api/BasketItems/:id` 未关联校验该 `BasketItem` 所属 `BasketId` 与当前登录用户的 `bid` 是否一致。修复：更新前先查 `BasketItem.BasketId === authenticatedUser.bid`，不匹配返回 `403`。

---

### BUG-006：敏感目录暴露（`/ftp` 目录遍历泄露内部机密文档）
- **严重等级**：P1（高危 · 信息泄露）
- **复现步骤**：
  ```bash
  curl -i http://127.0.0.1:3000/ftp
  ```
- **预期结果**：禁止列出服务器静态目录，返回 `403 Forbidden` 或 `404 Not Found`。
- **实际结果**：返回 `200 OK`，直接暴露目录索引列表及 `acquisitions.md` 等公司并购机密文档。
- **根因与修复建议**：Express 静态中间件开启了 `serve-index` 目录列表且未加鉴权。修复：关闭目录浏览，仅通过鉴权下载接口白名单分发公开文件。

---

### BUG-007：订单号水平越权（Order IDOR）——跨用户窃取订单消费明细
- **严重等级**：P0（致命 · 交易隐私泄露）
- **复现步骤**：顾客 B 下单拿到 `order_id_b`，顾客 A 持自己 Token（甚至匿名）请求：
  ```bash
  curl -H "Authorization: Bearer <TOKEN_A>" http://127.0.0.1:3000/rest/track-order/<ORDER_ID_B>
  ```
- **预期结果**：返回 `401` 或 `403`，仅允许订单归属人或管理员查询。
- **实际结果**：返回 `200 OK`，泄露他人订单金额（`totalPrice`）、购买商品明细与用户邮箱。
- **根因与修复建议**：`/rest/track-order/:id` 未绑定当前会话用户归属校验。修复：服务端校验订单所属 `UserId === req.user.id`，否则返回 `403`。

---

### BUG-008：前端搜索栏 DOM XSS 跨站脚本注入漏洞
- **严重等级**：P0（致命 · 账号劫持风险）
- **复现步骤**：访问 `http://127.0.0.1:3000/#/search?q=%3Ciframe%20src%3D%22javascript%3Aalert(%60xss%60)%22%3E`（已由 Playwright `page.on("dialog")` 自动化复现并捕获弹窗 `xss`）。
- **预期结果**：搜索关键词以纯文本转义渲染，浏览器不执行任何注入脚本（`alerts == []`）。
- **实际结果**：浏览器直接执行了注入的 `javascript:alert(...)` 弹出警告框，攻击者可借此窃取 `localStorage` 中的用户 JWT Token。
- **根因与修复建议**：前端使用 `bypassSecurityTrustHtml` 绕过了 Angular 默认的 XSS 消毒机制。修复：移除 `bypassSecurityTrustHtml`，统一使用模板插值纯文本绑定，并配合 `HttpOnly` Cookie 存放登录态与严格 CSP 策略。

---

### BUG-009：下单结算接口缺失并发锁与幂等性校验（5 路并发瞬间生成 5 笔重复订单）
- **严重等级**：P0（致命 · 重复扣款 / 库存超卖）
- **复现步骤**：使用 `ThreadPoolExecutor(5)` + `threading.Barrier(5)` 在同一毫秒对同一购物车 `bid` 并发发起 5 次 `POST /rest/basket/<BID>/checkout`。
- **预期结果**：仅 1 个请求成功返回 `200` 生成唯一订单号，其余 4 个并发请求被幂等拦截（返回 `409 Conflict` / `400` 或复用同一订单结果）。
- **实际结果**：5 条线程全部返回 `200 OK`，瞬时生成 5 个完全不同的订单号（如 `f52b-f188...`、`f52b-bc58...` 等），存在严重重复扣款与超卖资损风险。
- **根因与修复建议**：结算流程未校验 `Idempotency-Key` 幂等令牌，也未对购物车加分布式锁/数据库行级事务锁（`SELECT ... FOR UPDATE`）。修复：要求客户端携带唯一 `Idempotency-Key` 并通过 Redis `SETNX` 分布式锁 + 订单表唯一幂等键约束保证“同一提交最多成交 1 单”。

---

### BUG-010：空购物车仍允许调用 `checkout` 生成 0 商品订单
- **严重等级**：P1（高危 · 资金与订单脏数据）
- **复现步骤**：清空购物车确认 `Products == []` 后，直接调用 `POST /rest/basket/<BID>/checkout`。
- **预期结果**：返回 `400 Bad Request` 或 `422 Unprocessable Entity`，拒绝空购物车下单。
- **实际结果**：返回 `200 OK` 并签发新订单号，产生空商品订单且可能误扣配送费。
- **根因与修复建议**：`checkout` 控制器未在事务起始处校验 `basket.Products.length > 0`。修复：结账前先强校验商品明细非空，空车直接返回 `400`。
