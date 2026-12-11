import re

from requests.adapters import HTTPAdapter
from urllib3.util import retry
from urllib3.util.retry import Retry
from utils.logger import get_logger
logger = get_logger(__name__)
import json
from typing import Optional
import allure
import requests
from utils.config_loader import load_config


class HttpClient:
    """框架心脏：统一封装 requests.Session、代理隔离、Bearer Token、超时与 Allure 报文证据链"""

    def __init__(
        self,
        base_url: Optional[str] = None,
        timeout: Optional[int] = None,
    ):
        cfg = load_config()
        # TODO 1: 初始化 4 个实例属性：
        #         - self.base_url = (base_url or cfg["base_url"]).rstrip("/")
        #         - self.timeout = timeout or cfg["timeout"]
        #         - self.session = requests.Session()
        #         - self.session.trust_env = False  （屏蔽宿主机代理，防访问 127.0.0.1 走偏）
        self.base_url = (base_url or cfg["base_url"]).rstrip("/")
        self.timeout = timeout or cfg["timeout"]
        self.session = requests.Session()
        self.session.trust_env = False
        retry = Retry(total=2,backoff_factor=0.3,status_forcelist=[502,503,504])
        adapter = HTTPAdapter(max_retries=retry)
        self.session.mount("http://",adapter)
        self.session.mount("https://",adapter)

    def set_token(self, token: str) -> None:
        """将 JWT Token 写入 Session 默认请求头，后续所有请求自动携带"""
        # TODO 2: 使用 self.session.headers.update({"Authorization": f"Bearer {token}"})
        self.session.headers.update({"Authorization": f"Bearer {token}"})

    def _attach_allure(self, method: str, url: str, resp: requests.Response) -> None:
        """辅助方法：自动把请求地址、状态码和响应正文挂到 Allure 报告附件（已帮你写好）"""
        detail = {
            "request": f"{method.upper()} {url}",
            "status_code": resp.status_code,
            "elapsed_ms": round(resp.elapsed.total_seconds() * 1000, 1),
            "response_preview": resp.text[:1000],
        }
        allure.attach(
            json.dumps(detail, ensure_ascii=False, indent=2),
            name=f"{method.upper()} {resp.status_code}",
            attachment_type=allure.attachment_type.JSON,
        )

    def request(self, method: str, path: str, **kwargs) -> requests.Response:
        """统一发包入口：拼 URL -> 补默认超时 -> 发请求 -> 挂 Allure 附件 -> 返回响应"""
        # TODO 3: 拼接完整 url：f"{self.base_url}/{path.lstrip('/')}"
        # TODO 4: 兜底超时时间：kwargs.setdefault("timeout", self.timeout)
        # TODO 5: 发请求拿到 resp = self.session.request(method=method.upper(), url=url, **kwargs)
        # TODO 6: 调用 self._attach_allure(method, url, resp) 并 return resp
        url = f"{self.base_url}/{path.lstrip('/')}"
        kwargs.setdefault("timeout",self.timeout)
        resp = self.session.request(method=method.upper(),url=url,**kwargs)
        logger.info(f"{method.upper()} {url} -> {resp.status_code} ({resp.elapsed.total_seconds() * 1000:.1f}ms)")
        self._attach_allure(method,url,resp)
        return resp

    def get(self, path: str, **kwargs) -> requests.Response:
        # TODO 7: 一行调用 self.request("GET", path, **kwargs) 并返回
        return self.request("GET",path,**kwargs)

    def post(self, path: str, **kwargs) -> requests.Response:
        # TODO 8: 参考 get，一行转发给 self.request("POST", path, **kwargs)
        return self.request("POST",path,**kwargs)

    def put(self, path: str, **kwargs) -> requests.Response:
        # TODO 9: 一行转发给 self.request("PUT", path, **kwargs)
        return self.request("PUT",path,**kwargs)

    def delete(self, path: str, **kwargs) -> requests.Response:
        # TODO 10: 一行转发给 self.request("DELETE", path, **kwargs)
        return self.request("DELETE",path,**kwargs)


if __name__ == "__main__":
    client = HttpClient()
    # 自测：调用真实 Juice Shop 搜索商品接口（找包含 apple 的果汁）
    r = client.get("/rest/products/search", params={"q": "apple"})
    print("状态码:", r.status_code, "耗时(ms):", round(r.elapsed.total_seconds() * 1000, 1))
    data = r.json()["data"]
    print("搜到商品数:", len(data), "第1个商品:", data[0]["name"])
    assert r.status_code == 200
    assert len(data) >= 1
    print("HttpClient 自测通过！")
