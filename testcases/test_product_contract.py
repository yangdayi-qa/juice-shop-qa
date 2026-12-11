from statistics import variance

import allure
import pytest
from jsonschema import validate
from core.http_client import HttpClient
from schemas.product_schema import PRODUCT_SEARCH_SCHEMA

pytestmark = pytest.mark.smoke


@allure.feature("商品目录契约校验")
def test_product_search_contract():
    """契约校验：搜索苹果汁接口返回结构、字段类型及商品价格 > 0 完全符合 PRODUCT_SEARCH_SCHEMA"""
    client = HttpClient()
    # TODO 1: 调用 client.get("/rest/products/search", params={"q": "apple"})
    # TODO 2: 断言 resp.status_code == 200
    # TODO 3: 调用 validate(instance=resp.json(), schema=PRODUCT_SEARCH_SCHEMA) 校验整棵 JSON 契约树
    resp = client.get("/rest/products/search",params={"q": "apple"})
    assert resp.status_code == 200
    validate(instance=resp.json(),schema=PRODUCT_SEARCH_SCHEMA)
