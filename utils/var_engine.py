import re
from typing import Any

# 匹配 ${var_name} 占位符（例如 "/api/BasketItems/${item_id}" 或 "${product_id}"）
VAR_PATTERN = re.compile(r"\$\{(\w+)\}")


def extract_by_path(data: Any, path: str) -> Any:
    """
    轻量级点号路径 JSON 提取器（测开高频手撕题！）：
    示例：extract_by_path({"data": [{"id": 1, "name": "Apple"}]}, "data.0.id") -> 1

    实现思路：
    1. curr = data
    2. 按 "." 切分 path：for key in path.split("."):
       - 如果 isinstance(curr, list)：curr = curr[int(key)]
       - 否则：curr = curr[key]
    3. 返回 curr
    """
    # TODO 1: 按上面 3 步实现点号路径提取（共 6 行代码）
    curr = data
    for key in path.split("."):
        if isinstance(curr,list):
            curr = curr[int(key)]
        else:
            curr = curr[key]
    return curr


def render_template(obj: Any, context: dict[str, Any]) -> Any:
    """
    递归模板变量替换引擎（支持 str / dict / list 任意嵌套）：
    - 若整个字符串正好就是一个占位符（如 "${product_id}"），直接返回原始类型（保留 int 而不是变 str！）
    - 若字符串里嵌着占位符（如 "/api/BasketItems/${item_id}"），替换占位符返回新字符串
    - 若是 dict：递归渲染每个 value
    - 若是 list：递归渲染每个元素
    - 其他类型（int/bool/None）：原样返回
    """
    if isinstance(obj, str):
        full_match = VAR_PATTERN.fullmatch(obj)
        if full_match:
            var_name = full_match.group(1)
            return context[var_name]
        return VAR_PATTERN.sub(lambda m: str(context[m.group(1)]), obj)

    if isinstance(obj, dict):
        # TODO 2: 用字典推导式递归渲染每个键值对：
        #         return {k: render_template(v, context) for k, v in obj.items()}
        return {k:render_template(v,context) for k,v in obj.items()}

    if isinstance(obj, list):
        return [render_template(item, context) for item in obj]

    return obj


if __name__ == "__main__":
    sample = {"status": "success", "data": [{"id": 7, "name": "Apple Juice"}]}
    assert extract_by_path(sample, "data.0.id") == 7
    ctx = {"product_id": 7, "item_id": 99}
    rendered = render_template(
        {"path": "/api/BasketItems/${item_id}", "json": {"ProductId": "${product_id}", "qty": 2}},
        ctx,
    )
    assert rendered == {"path": "/api/BasketItems/99", "json": {"ProductId": 7, "qty": 2}}
    print("var_engine 自测通过！rendered =", rendered)
