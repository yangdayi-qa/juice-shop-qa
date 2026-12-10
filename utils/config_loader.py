import os
from pathlib import Path
from typing import Any, Dict
import yaml

# 自动定位项目根目录（utils/config_loader.py 的上一级的上一级 = 项目根目录）
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG_PATH = PROJECT_ROOT / "config" / "settings.yaml"


def load_config(config_path: Path = DEFAULT_CONFIG_PATH) -> Dict[str, Any]:
    """
    加载 YAML 环境配置，并支持环境变量（BASE_URL / TIMEOUT）优先覆盖（12-Factor 原则）
    返回示例：{"env": "local", "base_url": "http://127.0.0.1:3000", "timeout": 10}
    """
    # TODO 1: 使用 with open(config_path, "r", encoding="utf-8") as f: 打开配置文件
    #         用 config = yaml.safe_load(f) 读取成字典（如果文件为空则兜底为 {}）
    # TODO 2: 环境变量优先覆盖 base_url：
    #         如果 os.getenv("BASE_URL") 有值，就覆盖 config["base_url"]（顺手用 .rstrip("/") 去掉末尾多余斜杠）
    #         否则也确保 config["base_url"] 去掉末尾斜杠
    # TODO 3: 环境变量优先覆盖 timeout：
    #         如果 os.getenv("TIMEOUT") 有值，转成 int 后覆盖 config["timeout"]
    # TODO 4: 返回 config 字典
    with open(config_path,"r",encoding="utf-8") as f:
        config = yaml.safe_load(f) or {}
    env_url = os.getenv("BASE_URL")
    if env_url:
        config["base_url"] = env_url
    config["base_url"] = config["base_url"].rstrip("/")
    env_timeout = os.getenv("TIMEOUT")
    if env_timeout:
        config["timeout"] = int(env_timeout)
    return config




if __name__ == "__main__":
    cfg = load_config()
    print("当前生效配置:", cfg)
    assert cfg["base_url"] == "http://127.0.0.1:3000"
    assert isinstance(cfg["timeout"], int)
    print("自测通过！")
