from typing import Any

import allure
import pytest

from apis.shop_api import ShopAPI
from utils.var_engine import extract_by_path, render_template
from utils.yaml_loader import load_yaml

pytestmark = pytest.mark.pipeline


@allure.feature("接口对象层与 YAML 链路引擎")
@allure.story("ShopAPI 业务接口对象层封装验证")
def test_shop_api_object_layer(shopper: dict[str, Any]):
    """验证通过 apis/shop_api.py 集中管理路径完成加购 → 改量 → 删单，用例层零硬编码 URL"""
    api = ShopAPI(shopper["client"])
    bid = shopper["bid"]

    search_resp = api.search_products("Apple Juice")
    assert search_resp.status_code == 200
    product_id = search_resp.json()["data"][0]["id"]

    add_resp = api.add_to_basket(product_id=product_id, basket_id=bid, quantity=1)
    assert add_resp.status_code == 200
    item_id = add_resp.json()["data"]["id"]

    upd_resp = api.update_item_quantity(item_id=item_id, quantity=3)
    assert upd_resp.status_code == 200

    basket_resp = api.get_basket(bid)
    assert basket_resp.json()["data"]["Products"][0]["BasketItem"]["quantity"] == 3

    del_resp = api.delete_item(item_id)
    assert del_resp.status_code == 200
    assert api.get_basket(bid).json()["data"]["Products"] == []


@allure.feature("接口对象层与 YAML 链路引擎")
@allure.story("YAML 声明式 5 步业务流自动提取与 ${var} 变量传递")
def test_yaml_chained_pipeline_engine(shopper: dict[str, Any]):
    """
    声明式接口链路执行引擎：
    读取 data/shop_pipeline.yaml，自动完成：
    渲染 ${var} → 发请求 → 校验状态码 → extract 提取下游变量存入 context → 可选响应字段断言
    """
    client = shopper["client"]
    steps = load_yaml("data/shop_pipeline.yaml")
    context: dict[str, Any] = {"bid": shopper["bid"]}

    for step in steps:
        with allure.step(step["name"]):
            rendered_path = render_template(step["path"], context)
            rendered_params = render_template(step.get("params"), context)
            rendered_json = render_template(step.get("json"), context)

            resp = client.request(
                step["method"],
                rendered_path,
                params=rendered_params,
                json=rendered_json,
            )
            assert resp.status_code == step["expected_status"], (
                f"步骤 [{step['name']}] 失败: {resp.status_code} {resp.text[:200]}"
            )

            body = resp.json()
            for var_name, expr in step.get("extract", {}).items():
                context[var_name] = extract_by_path(body, expr)

            if "assert_path" in step:
                actual = extract_by_path(body, step["assert_path"])
                assert actual == step["assert_equals"], (
                    f"步骤 [{step['name']}] 字段断言失败: 期望 {step['assert_equals']}, 实际 {actual}"
                )
