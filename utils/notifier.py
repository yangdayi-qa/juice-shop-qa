import os

import requests

from utils.logger import get_logger

logger = get_logger(__name__)


def build_feishu_payload(title: str, passed: int, xfailed: int, failed: int, report_url: str) -> dict:
    """构造飞书机器人文本消息体（也可轻松扩展为 interactive 富文本卡片）"""
    status_icon = "✅ 通过" if failed == 0 else "❌ 存在失败"
    text = (
        f"[{title}] {status_icon}\n"
        f"- 通过: {passed} | 已知缺陷(XFAIL): {xfailed} | 失败: {failed}\n"
        f"- 在线 Allure 报告: {report_url}"
    )
    return {"msg_type": "text", "content": {"text": text}}


def send_feishu_alert(
    passed: int,
    xfailed: int,
    failed: int,
    webhook_url: str | None = None,
    report_url: str = "https://yangdayi-qa.github.io/juice-shop-qa/",
) -> bool:
    """
    发送飞书群告警通知（企业 CI 标配）：
    - 若未配置 FEISHU_WEBHOOK 环境变量且未传 webhook_url，优雅跳过并返回 False
    - 发送成功（HTTP 200 且 code == 0）返回 True
    """
    url = webhook_url or os.getenv("FEISHU_WEBHOOK")
    if not url:
        logger.info("未配置 FEISHU_WEBHOOK，跳过飞书通知")
        return False

    payload = build_feishu_payload("juice-shop-qa CI 战报", passed, xfailed, failed, report_url)
    # TODO 1: 使用 requests.post(url, json=payload, timeout=5) 发送通知拿到 resp
    # TODO 2: 若 resp.status_code == 200 且 resp.json().get("code", 0) == 0，返回 True，否则返回 False
    resp = requests.post(url,json=payload,timeout=5)
    if resp.status_code == 200 and resp.json().get("code",0) == 0:
        return True
    else:
        return False
