from unittest.mock import MagicMock, patch

import allure
import pytest

from utils.notifier import build_feishu_payload, send_feishu_alert

pytestmark = pytest.mark.smoke


@allure.feature("DevOps 告警与通知模块")
@allure.story("未配置 Webhook 时优雅跳过不报错")
def test_feishu_alert_skipped_without_webhook(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("FEISHU_WEBHOOK", raising=False)
    assert send_feishu_alert(passed=12, xfailed=8, failed=0) is False


@allure.feature("DevOps 告警与通知模块")
@allure.story("Mock 飞书 Webhook 验证告警消息体与成功回执")
def test_feishu_alert_sends_payload_with_mock():
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {"code": 0, "msg": "success"}

    with patch("utils.notifier.requests.post", return_value=mock_resp) as mock_post:
        ok = send_feishu_alert(
            passed=14,
            xfailed=8,
            failed=0,
            webhook_url="https://open.feishu.cn/open-apis/bot/v2/hook/mock-token",
        )
        assert ok is True
        mock_post.assert_called_once()
        sent_payload = mock_post.call_args.kwargs["json"]
        assert sent_payload == build_feishu_payload(
            "juice-shop-qa CI 战报",
            14,
            8,
            0,
            "https://yangdayi-qa.github.io/juice-shop-qa/",
        )
