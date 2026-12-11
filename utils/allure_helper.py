import json
import os
import platform
from pathlib import Path

from utils.config_loader import load_config


def write_allure_environment(results_dir: Path) -> None:
    """
    写入 environment.properties，点亮 Allure 首页的 ENVIRONMENT 面板。
    Allure 要求每行格式为：Key=Value
    """
    cfg = load_config()
    env_info = {
        "Project": "juice-shop-qa",
        "Target": "OWASP Juice Shop",
        "Env": cfg.get("env", "local"),
        "BaseURL": cfg.get("base_url", ""),
        "Python": platform.python_version(),
        "Platform": platform.system(),
        "RunMode": "GitHub Actions CI" if os.getenv("GITHUB_ACTIONS") == "true" else "Local",
    }

    # TODO 1: 确保 results_dir 目录存在：results_dir.mkdir(parents=True, exist_ok=True)
    # TODO 2: 打开 results_dir / "environment.properties"（mode="w", encoding="utf-8"）
    #         遍历 env_info.items()，把每一项按 f"{k}={v}\n" 写入文件
    results_dir.mkdir(parents=True,exist_ok=True)
    with open(results_dir / "environment.properties", mode="w", encoding="utf-8") as f:
            f.writelines(f"{k}={v}\n" for k, v in env_info.items())



def write_allure_categories(results_dir: Path) -> None:
    """写入 categories.json，点亮 Allure 的 CATEGORIES 缺陷自动分类面板"""
    categories = [
        {
            "name": "已知高危缺陷 (Known P0/P1 Bugs)",
            "matchedStatuses": ["skipped"],
            "messageRegex": ".*(BUG-0|越权|SQL|提权|负数|并发|幂等).*",
        },
        {
            "name": "业务断言失败 (Product Defect)",
            "matchedStatuses": ["failed"],
            "messageRegex": ".*AssertionError.*",
        },
        {
            "name": "环境或网络异常 (Infra Error)",
            "matchedStatuses": ["broken"],
        },
    ]
    results_dir.mkdir(parents=True, exist_ok=True)
    (results_dir / "categories.json").write_text(
        json.dumps(categories, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def write_allure_executor(results_dir: Path) -> None:
    """写入 executor.json，点亮 EXECUTORS 面板并为 TREND 趋势图提供构建号"""
    is_ci = os.getenv("GITHUB_ACTIONS") == "true"
    if is_ci:
        server = os.getenv("GITHUB_SERVER_URL", "https://github.com")
        repo = os.getenv("GITHUB_REPOSITORY", "yangdayi-qa/juice-shop-qa")
        run_id = os.getenv("GITHUB_RUN_ID", "0")
        run_num = os.getenv("GITHUB_RUN_NUMBER", "1")
        executor = {
            "name": "GitHub Actions",
            "type": "github",
            "buildOrder": int(run_num) if run_num.isdigit() else 1,
            "buildName": f"GitHub Actions #{run_num}",
            "buildUrl": f"{server}/{repo}/actions/runs/{run_id}",
            "reportName": "Juice Shop QA Allure Report",
        }
    else:
        executor = {
            "name": "Local MacBook",
            "type": "local",
            "buildOrder": 1,
            "buildName": "Local Pytest Run",
            "reportName": "Juice Shop QA Allure Report",
        }

    results_dir.mkdir(parents=True, exist_ok=True)
    (results_dir / "executor.json").write_text(
        json.dumps(executor, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def generate_allure_metadata(results_dir: str) -> None:
    """统一生成 Allure 所需的 3 个元数据文件"""
    path = Path(results_dir)
    write_allure_environment(path)
    write_allure_categories(path)
    write_allure_executor(path)
