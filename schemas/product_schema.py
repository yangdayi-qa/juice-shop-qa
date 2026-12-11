# 商品搜索接口响应契约：确保数据结构与价格字段合法（price 必须 > 0）
PRODUCT_SEARCH_SCHEMA = {
    "type": "object",
    "required": ["status", "data"],
    "properties": {
        "status": {"type": "string", "const": "success"},
        "data": {
            "type": "array",
            "minItems": 1,
            "items": {
                "type": "object",
                "required": ["id", "name", "price"],
                "properties": {
                    "id": {"type": "integer", "minimum": 1},
                    "name": {"type": "string", "minLength": 1},
                    "price": {"type": "number", "exclusiveMinimum": 0},
                },
            },
        },
    },
}
