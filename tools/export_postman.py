"""将声明式 YAML 业务链路一键导出为 Postman Collection v2.1 JSON（可直接导入 Apipost / Apifox / Postman）"""

import json
import re
from pathlib import Path
from typing import Any

from utils.yaml_loader import load_yaml

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_YAML = PROJECT_ROOT / "data" / "shop_pipeline.yaml"
DEFAULT_OUTPUT = PROJECT_ROOT / "docs" / "juice_shop_postman_collection.json"


def to_postman_var(text: str) -> str:
    """
    将本框架的 ${var} 变量语法转换为 Postman / Apipost / Apifox 通用的 {{var}} 语法。
    示例："/api/BasketItems/${item_id}" -> "/api/BasketItems/{{item_id}}"
    """
    # TODO 2: 使用 re.sub(r"\$\{([^}]+)\}", r"{{\1}}", text) 完成替换并返回结果
    return re.sub(r"\$\{([^}]+)\}", r"{{\1}}", text)


def _convert_obj(obj: Any) -> Any:
    if isinstance(obj, str):
        return to_postman_var(obj)
    if isinstance(obj, dict):
        return {k: _convert_obj(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_convert_obj(v) for v in obj]
    return obj


def _build_test_script(step: dict[str, Any]) -> list[str]:
    lines: list[str] = []
    expected_status = step.get("expected_status")
    if expected_status is not None:
        lines.append(
            f'pm.test("Status code is {expected_status}", () => pm.response.to.have.status({expected_status}));'
        )
    extract = step.get("extract") or {}
    if extract:
        lines.append("const respJson = pm.response.json();")
        for var_name, expr in extract.items():
            # 将 "data.0.id" 转为 JS 安全访问 respJson?.data?.[0]?.id
            js_path = "respJson"
            for part in expr.split("."):
                js_path += f"?.[{part}]" if part.isdigit() else f"?.{part}"
            lines.append(f'pm.collectionVariables.set("{var_name}", {js_path});')
    return lines


def export_pipeline_to_postman(
    yaml_path: Path = DEFAULT_YAML,
    output_path: Path = DEFAULT_OUTPUT,
) -> dict[str, Any]:
    """把 YAML 链路编排文件转换为标准 Postman Collection v2.1 并落盘"""
    steps = load_yaml(yaml_path)
    items: list[dict[str, Any]] = []

    for step in steps:
        method = step["method"].upper()
        raw_path = to_postman_var(step["path"])
        query_list = [
            {"key": str(k), "value": to_postman_var(str(v))}
            for k, v in (step.get("params") or {}).items()
        ]
        url_obj: dict[str, Any] = {
            "raw": "{{base_url}}" + raw_path,
            "host": ["{{base_url}}"],
            "path": [seg for seg in raw_path.strip("/").split("/") if seg],
        }
        if query_list:
            url_obj["query"] = query_list

        request_obj: dict[str, Any] = {
            "method": method,
            "header": [
                {"key": "Authorization", "value": "Bearer {{token}}"},
                {"key": "Content-Type", "value": "application/json"},
            ],
            "url": url_obj,
        }
        if step.get("json") is not None:
            converted_body = _convert_obj(step["json"])
            request_obj["body"] = {
                "mode": "raw",
                "raw": json.dumps(converted_body, ensure_ascii=False, indent=2),
            }

        item: dict[str, Any] = {
            "name": to_postman_var(step["name"]),
            "request": request_obj,
        }
        script_lines = _build_test_script(step)
        if script_lines:
            item["event"] = [
                {
                    "listen": "test",
                    "script": {"type": "text/javascript", "exec": script_lines},
                }
            ]
        items.append(item)

    collection: dict[str, Any] = {
        "info": {
            "name": "OWASP Juice Shop QA Pipeline (Exported from YAML)",
            "description": "由 juice-shop-qa 框架自动从 data/shop_pipeline.yaml 导出，可直接导入 Apipost / Apifox / Postman 联调",
            "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json",
        },
        "variable": [
            {"key": "base_url", "value": "http://127.0.0.1:3000"},
            {"key": "token", "value": ""},
            {"key": "bid", "value": ""},
        ],
        "item": items,
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(collection, ensure_ascii=False, indent=2), encoding="utf-8")
    return collection


if __name__ == "__main__":
    col = export_pipeline_to_postman()
    print(f"成功导出 {len(col['item'])} 个接口到 {DEFAULT_OUTPUT}")
