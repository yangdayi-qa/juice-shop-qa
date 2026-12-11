import os
from typing import Any

import requests

from platform_app.runner import parse_pytest_summary


def diagnose_by_rules(log_output: str) -> dict[str, Any]:
    """
    确定性规则引擎诊断器（离线 0ms 响应，绝不产生 AI 幻觉）：
    根据 Pytest 终端日志中的异常特征，自动定界故障类别并给出可执行排查建议。
    """
    counts = parse_pytest_summary(log_output)
    text = log_output or ""

    # 1. 环境 / 网络连通性故障（最高优先级：靶场没启直接秒定位）
    if any(k in text for k in ("ConnectionRefusedError", "MaxRetryError", "NewConnectionError", "ReadTimeout")):
        return {
            "category": "环境/网络故障 (Infra Error)",
            "severity": "P0",
            "root_cause": "测试客户端无法连接被测服务，疑似目标容器未启动、端口未监听或代理拦截。",
            "suggestions": [
                "执行 `docker ps` 确认 juice-shop 容器处于 Up 状态",
                "检查环境变量 BASE_URL 与 config/env.yaml 端口是否一致",
                "确认 HttpClient 已设置 session.trust_env = False 屏蔽本机代理",
            ],
            "mode": "rule_engine",
        }

    # 2. 脚本自身代码/字段拼写错误（KeyError / AttributeError / TypeError / SyntaxError）
    # TODO 1: 判断若 ("KeyError", "AttributeError", "SyntaxError", "TypeError") 任一关键词在 text 中，
    #         返回 category="测试脚本缺陷 (Script Bug)"、severity="P1"、
    #         root_cause="用例代码存在字段名拼写、属性名错误或语法异常，非被测系统故障。"、
    #         suggestions=["按三眼定界法先看红色 E 行锁定具体字段/属性名", "运行 ruff check . 检查未定义/拼写问题"]、
    #         mode="rule_engine"
    if any(k in text for k in ("KeyError", "AttributeError", "SyntaxError", "TypeError")):
        return {
            "category": "测试脚本缺陷 (Script Bug)",
            "severity": "P1",
            "root_cause": "用例代码存在字段名拼写、属性名错误或语法异常，非被测系统故障。",
            "suggestions": [
                "按三眼定界法先看红色 E 行锁定具体字段/属性名",
                "运行 ruff check . 检查未定义/拼写问题",
            ],
            "mode": "rule_engine",
        }

    # 3. 业务断言或契约校验失败（AssertionError / ValidationError）
    if counts["failed"] > 0 and ("AssertionError" in text or "ValidationError" in text):
        return {
            "category": "业务断言/契约失败 (Product Defect)",
            "severity": "P1",
            "root_cause": f"检测到 {counts['failed']} 条用例断言或 JSONSchema 契约校验未通过，疑似后端接口行为变更或新引入缺陷。",
            "suggestions": [
                "查看 Allure 报告中的请求/响应 JSON 附件与 logs/test.log 状态码耗时",
                "核对后端最新接口变更，确认真 Bug 后按 docs/bug_reports.md 模板提单",
            ],
            "mode": "rule_engine",
        }

    # 4. 全部通过（含受控追踪的已知 XFAIL 缺陷）
    if counts["failed"] == 0:
        return {
            "category": "健康通过 (Healthy)",
            "severity": "INFO",
            "root_cause": f"本轮构建零意外失败：通过 {counts['passed']} 条，受控追踪已知缺陷 {counts['xfailed']} 条。",
            "suggestions": [
                "若某条已知缺陷开发已修复，Pytest 会触发 XPASS(strict) 提醒转正为永久回归用例",
            ],
            "mode": "rule_engine",
        }

    return {
        "category": "未知异常 (Unknown Error)",
        "severity": "P2",
        "root_cause": "日志未命中已知故障指纹，请结合完整堆栈人工复核。",
        "suggestions": ["检查完整终端输出与被测服务容器日志 `docker logs juice-shop --tail 50`"],
        "mode": "rule_engine",
    }


def diagnose_test_log(log_output: str) -> dict[str, Any]:
    """
    AI + 规则双引擎诊断入口：
    - 默认先跑确定性规则引擎拿到结构化定界结果（保底 + 防幻觉）
    - 若环境变量配置了 LLM_API_KEY，则追加调用 OpenAI 兼容大模型（如 DeepSeek）生成深度排查建议
    """
    result = diagnose_by_rules(log_output)
    api_key = os.getenv("LLM_API_KEY")
    # TODO 2: 如果 api_key 为空，直接 return result（零外网依赖，离线 100% 稳定）
    #         若 api_key 有值，保持下面的大模型调用逻辑
    if api_key is None:
        return result

    base_url = os.getenv("LLM_BASE_URL", "https://api.deepseek.com/v1").rstrip("/")
    model = os.getenv("LLM_MODEL", "deepseek-chat")
    try:
        resp = requests.post(
            f"{base_url}/chat/completions",
            headers={"Authorization": f"Bearer {api_key}"},
            json={
                "model": model,
                "messages": [
                    {
                        "role": "system",
                        "content": "你是资深测试开发专家，请用不超过 3 句话总结以下 Pytest 失败日志的根因与修复动作。",
                    },
                    {"role": "user", "content": log_output[-3000:]},
                ],
                "temperature": 0.2,
            },
            timeout=15,
        )
        if resp.status_code == 200:
            ai_text = resp.json()["choices"][0]["message"]["content"].strip()
            result["ai_insight"] = ai_text
            result["mode"] = f"rule_engine + {model}"
    except Exception:
        # 大模型超时或不可用时静默降级为规则引擎结果，绝不拖垮测试平台
        pass
    return result
