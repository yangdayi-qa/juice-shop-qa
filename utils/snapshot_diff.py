import json
from pathlib import Path
from typing import Any

from utils.config_loader import PROJECT_ROOT

DEFAULT_IGNORE_KEYS: set[str] = {"createdAt", "updatedAt", "deletedAt"}


def load_snapshot(relative_path: str) -> Any:
    """加载基准快照 JSON 文件"""
    path: Path = PROJECT_ROOT / relative_path
    return json.loads(path.read_text(encoding="utf-8"))


def _is_type_compatible(expected: Any, actual: Any) -> bool:
    """判断两个标量值类型是否兼容（注意 JSON 里 int 和 float 均属于 number，且 bool 是 int 子类要单独排除！）"""
    if isinstance(expected, bool) or isinstance(actual, bool):
        return type(expected) is type(actual)
    if isinstance(expected, (int, float)) and isinstance(actual, (int, float)):
        return True
    return type(expected) is type(actual)


def diff_structure(
    expected: Any,
    actual: Any,
    ignore_keys: set[str] | None = None,
    path: str = "$",
) -> list[str]:
    """
    递归接口基准快照结构 Diff 引擎（自动化契约回归高频考点！）：
    对比基准快照 expected 与实时接口响应 actual，返回所有差异列表（空列表表示完全兼容）：
    - dict：检查基准里的每个字段（跳过 ignore_keys），缺失则记录，存在则递归比对子值
    - list：检查列表非空，并递归比对首元素 expected[0] vs actual[0]
    - 标量：调用 _is_type_compatible 检查类型是否漂移（例如后端把 price 从 float 1.99 改成 str "1.99"）
    """
    ignored = ignore_keys if ignore_keys is not None else DEFAULT_IGNORE_KEYS
    diffs: list[str] = []

    if isinstance(expected, dict):
        if not isinstance(actual, dict):
            return [f"{path}: 类型漂移（期望 dict, 实际 {type(actual).__name__}）"]
        # TODO 1: 遍历 expected.items() 中的 (key, exp_val)：
        #         - 如果 key in ignored：continue（跳过动态时间戳等白名单字段）
        #         - 如果 key not in actual：diffs.append(f"{path}.{key}: 缺失必需字段")
        #         - 否则递归调用 diffs.extend(diff_structure(exp_val, actual[key], ignored, f"{path}.{key}"))
        #         最后 return diffs
        for key,exp_val in expected.items():
            if key in ignored:
                continue
            if key not in actual:
                diffs.append(f"{path}.{key}: 缺失必需字段")
            else:
                diffs.extend(diff_structure(exp_val,actual[key],ignored,f"{path}.{key}"))
        return diffs

    if isinstance(expected, list):
        if not isinstance(actual, list):
            return [f"{path}: 类型漂移（期望 list, 实际 {type(actual).__name__}）"]
        if expected and not actual:
            return [f"{path}: 列表为空，预期至少包含 1 个元素"]
        if expected and actual:
            diffs.extend(diff_structure(expected[0], actual[0], ignored, f"{path}[0]"))
        return diffs

    # TODO 2: 标量类型校验：
    #         如果 not _is_type_compatible(expected, actual)：
    #         diffs.append(f"{path}: 类型漂移（期望 {type(expected).__name__}, 实际 {type(actual).__name__}）")
    #         返回 diffs
    if not _is_type_compatible(expected,actual):
        diffs.append(f"{path}: 类型漂移（期望 {type(expected).__name__}, 实际 {type(actual).__name__}）")
    return diffs
