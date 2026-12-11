import uuid

from locust import HttpUser, between, events, task


class JuiceShopUser(HttpUser):
    """
    C 端电商真实流量配比压测模型（70% 浏览搜索 : 20% 查购物车 : 10% 加购写操作）
    """

    wait_time = between(0.2, 0.8)

    def on_start(self) -> None:
        """每个虚拟用户上线时动态注册并登录，避免多并发共用账号冲突"""
        # 屏蔽本机代理（Clash）干扰压测真实耗时
        self.client.trust_env = False

        email = f"perf_{uuid.uuid4().hex[:10]}@test.local"
        password = "QaPassword@123"
        self.client.post(
            "/api/Users/",
            json={
                "email": email,
                "password": password,
                "passwordRepeat": password,
                "securityQuestion": {
                    "id": 1,
                    "question": "Your eldest siblings middle name?",
                },
                "securityAnswer": "perf",
            },
            name="SETUP /api/Users/",
        )
        login_resp = self.client.post(
            "/rest/user/login",
            json={"email": email, "password": password},
            name="SETUP /rest/user/login",
        )
        auth = login_resp.json()["authentication"]
        self.token = auth["token"]
        self.bid = auth["bid"]
        self.headers = {"Authorization": f"Bearer {self.token}"}

    @task(7)
    def search_products(self) -> None:
        """70% 读流量：高频商品搜索（带业务数据非空断言，防假 0% 失败率）"""
        with self.client.get(
            "/rest/products/search",
            params={"q": "Apple"},
            name="GET /rest/products/search",
            catch_response=True,
        ) as resp:
            if resp.status_code != 200 or not resp.json().get("data"):
                resp.failure(f"搜索异常: status={resp.status_code}")

    @task(2)
    def view_basket_and_wallet(self) -> None:
        """20% 状态查询流量：查询个人购物车与钱包余额"""
        with self.client.get(
            f"/rest/basket/{self.bid}",
            headers=self.headers,
            name="GET /rest/basket/{bid}",
            catch_response=True,
        ) as resp:
            if resp.status_code != 200:
                resp.failure(f"查购物车失败: status={resp.status_code}")

    @task(1)
    def add_and_remove_basket_item(self) -> None:
        """10% 写流量：加购商品后立即删除清理（验证写锁竞争并防脏数据膨胀）"""
        # TODO 1: 使用 with self.client.post("/api/BasketItems/", json={"ProductId": 1, "BasketId": self.bid, "quantity": 1},
        #         headers=self.headers, name="POST /api/BasketItems/", catch_response=True) as resp:
        #         - 如果 resp.status_code != 200：调用 resp.failure(f"加购失败: {resp.status_code}") 并 return
        #         - 否则提取 item_id = resp.json()["data"]["id"]，再调 self.client.delete(
        #           f"/api/BasketItems/{item_id}", headers=self.headers, name="DELETE /api/BasketItems/{id}")
        with self.client.post("/api/BasketItems/",json={"ProductId": 1, "BasketId": self.bid, "quantity": 1},headers=self.headers,name="POST /api/BasketItems", catch_response=True) as resp:
                if resp.status_code != 200 :
                    resp.failure(f"加购失败： {resp.status_code}")
                    return
                else:
                    item_id = resp.json()["data"]["id"]
                    self.client.delete(f"/api/BasketItems/{item_id}", headers=self.headers, name="DELETE /api/BasketItems/{id}")

@events.quitting.add_listener
def enforce_sla_gate(environment, **kwargs) -> None:
    """
    企业级 CI 性能门禁（退出码自动拦截性能退化）：
    1. 全局失败率 > 1% -> 置 environment.process_exit_code = 1
    2. 全局 P95 响应时间 > 500ms -> 置 environment.process_exit_code = 1
    """
    stats = environment.stats.total
    p95 = stats.get_response_time_percentile(0.95) or 0
    # TODO 2: 判断若 stats.fail_ratio > 0.01 或 p95 > 500，打印告警并设置 environment.process_exit_code = 1
    #         否则打印 "✅ 性能 SLA 门禁通过！"
    if stats.fail_ratio > 0.01 or p95 > 500:
        environment.process_exit_code = 1
    else:
        print("✅ 性能 SLA 门禁通过")
