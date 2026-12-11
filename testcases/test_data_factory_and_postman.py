from pathlib import Path
from typing import Any

import allure

from tools.export_postman import export_pipeline_to_postman, to_postman_var
from utils.data_factory import make_address, make_card, make_user


@allure.feature("质量内建：数据工厂与工具互通")
@allure.story("Faker 动态数据工厂生成真实可用的地址与支付卡")
def test_faker_factory_creates_valid_live_address_and_card(shopper: dict[str, Any]):
    """验证 Faker 数据工厂生成的随机用户、地址、银行卡 100% 满足真实后端接口校验"""
    user = make_user()
    assert "@test.local" in user["email"] and user["password"] == user["passwordRepeat"]

    client = shopper["client"]
    addr_payload = make_address()
    assert 1000000000 <= addr_payload["mobileNum"] <= 9999999999
    addr_resp = client.post("/api/Addresss/", json=addr_payload)
    assert addr_resp.status_code == 201, f"Faker 地址未通过后端校验: {addr_resp.text}"

    card_payload = make_card()
    card_resp = client.post("/api/Cards/", json=card_payload)
    assert card_resp.status_code == 201, f"Faker 银行卡未通过后端校验: {card_resp.text}"


@allure.feature("质量内建：数据工厂与工具互通")
@allure.story("YAML 链路一键导出 Postman/Apipost Collection v2.1")
def test_export_yaml_pipeline_to_postman_collection(tmp_path: Path):
    """验证 ${var} -> {{var}} 语法转换与标准 Postman v2.1 JSON 导出完整无误"""
    assert to_postman_var("/api/BasketItems/${item_id}") == "/api/BasketItems/{{item_id}}"

    out_file = tmp_path / "exported_collection.json"
    col = export_pipeline_to_postman(output_path=out_file)

    assert out_file.exists()
    assert "v2.1.0" in col["info"]["schema"]
    assert len(col["item"]) == 5
    # 第 2 步请求体中应把 ${product_id} 和 ${bid} 转为 Postman/Apipost 变量格式
    step2_body = col["item"][1]["request"]["body"]["raw"]
    assert "{{product_id}}" in step2_body and "{{bid}}" in step2_body
    # 第 1 步应自动生成变量提取脚本
    step1_script = "\n".join(col["item"][0]["event"][0]["script"]["exec"])
    assert 'pm.collectionVariables.set("product_id"' in step1_script
