import re
import subprocess
import sys
import time
from pathlib import Path

from platform_app.db import DEFAULT_DB_PATH, finish_run
from utils.config_loader import PROJECT_ROOT

# 严格白名单：坚决防范前端传入 "; rm -rf /" 等命令注入攻击！
ALLOWED_MARKERS: set[str] = {
    "all",
    "smoke",
    "auth",
    "shop",
    "checkout",
    "pipeline",
    "security",
    "ui",
    "platform",
    "concurrency",
    "contract",
}


def build_pytest_cmd(marker: str) -> list[str]:
    """
    安全构造 Pytest 子进程参数列表（绝不使用 shell=True 拼字符串！）：
    1. 若 marker 不在 ALLOWED_MARKERS 中，立刻抛出 ValueError(f"非法测试标签: {marker}")
    2. 基础命令：cmd = [sys.executable, "-m", "pytest", "-n", "4", "-rx"]
    3. 若 marker != "all"：cmd.extend(["-m", marker])
    4. 返回 cmd
    """
    # TODO 1: 按上面 4 步安全构造 pytest 命令列表
    if marker not in ALLOWED_MARKERS:
        raise ValueError(f"非法测试标签：{marker}")
    cmd = [sys.executable, "-m", "pytest", "-n", "4", "-rx"]
    if marker != "all":
        cmd.extend(["-m", marker])
    return cmd



def parse_pytest_summary(output: str) -> dict[str, int]:
    """
    从 Pytest 终端输出末尾汇总行解析通过/已知缺陷/失败用例数：
    例如："=== 16 passed, 8 xfailed in 4.46s ===" -> {"passed": 16, "xfailed": 8, "failed": 0}
    """
    def _extract(label: str) -> int:
        # TODO 2: 用 re.findall(rf"(\d+)\s+{label}", output) 提取所有匹配数字
        #         如果 matches 非空，返回 int(matches[-1])（取最后一行汇总数字），否则返回 0
        matches = re.findall(fr"(\d+)\s+{label}",output)
        return int(matches[-1]) if matches else 0

    return {
        "passed": _extract("passed"),
        "xfailed": _extract("xfailed"),
        "failed": _extract("failed") + _extract("error"),
    }


def execute_pytest_run(run_id: int, marker: str, db_path: Path = DEFAULT_DB_PATH) -> None:
    """后台异步执行 Pytest 并将结果与完整日志写入 SQLite"""
    cmd = build_pytest_cmd(marker)
    start = time.perf_counter()
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            text=True,
            timeout=180,
            check=False,
        )
        duration = time.perf_counter() - start
        log_output = (proc.stdout or "") + ("\n" + proc.stderr if proc.stderr else "")
        counts = parse_pytest_summary(log_output)
        status = "passed" if proc.returncode == 0 else "failed"
    except Exception as exc:
        duration = time.perf_counter() - start
        log_output = f"执行异常: {exc}"
        counts = {"passed": 0, "xfailed": 0, "failed": 1}
        status = "failed"

    finish_run(
        run_id=run_id,
        status=status,
        passed=counts["passed"],
        xfailed=counts["xfailed"],
        failed=counts["failed"],
        duration_sec=duration,
        log_output=log_output,
        db_path=db_path,
    )
