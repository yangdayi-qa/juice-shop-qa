from typing import Any
import yaml
from utils.config_loader import PROJECT_ROOT


def load_yaml(relative_path: str) -> Any:
    """
    从项目根目录读取指定相对路径的 YAML 测试数据（如 "data/login_cases.yaml"）
    """
    # TODO 1: 拼接绝对路径：file_path = PROJECT_ROOT / relative_path
    # TODO 2: 使用 with open(file_path, "r", encoding="utf-8") as f: 打开文件
    # TODO 3: 返回 yaml.safe_load(f) or []
    file_path = PROJECT_ROOT / relative_path
    with open(file_path,"r",encoding="utf-8") as f:
        return yaml.safe_load(f) or []


if __name__ == "__main__":
    cases = load_yaml("data/login_cases.yaml")
    print(f"成功加载 {len(cases)} 条 YAML 测试用例:", [c["title"] for c in cases])
    assert len(cases) >= 3
    print("yaml_loader 自测通过！")
