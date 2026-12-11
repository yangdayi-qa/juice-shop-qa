"""基于 Faker 的电商动态测试数据工厂（避免硬编码脏数据与并发冲突）"""

import uuid
from typing import Any

from faker import Faker

fake = Faker("en_US")


def make_user(prefix: str = "qa", password: str = "QaPassword@123") -> dict[str, Any]:
    """生成全局唯一的随机注册用户载荷（适配 OWASP Juice Shop /api/Users/）"""
    email = f"{prefix}_{uuid.uuid4().hex[:8]}@test.local"
    return {
        "email": email,
        "password": password,
        "passwordRepeat": password,
        "securityQuestion": {
            "id": 1,
            "question": "Your eldest siblings middle name?",
        },
        "securityAnswer": fake.first_name(),
    }


def make_card() -> dict[str, Any]:
    """生成符合 Juice Shop 校验规则的随机 16 位测试支付卡"""
    return {
        "fullName": fake.name()[:30],
        "cardNum": fake.random_int(min=4000000000000000, max=4999999999999999),
        "expMonth": fake.random_int(min=1, max=12),
        "expYear": fake.random_int(min=2080, max=2099),
    }


def make_address() -> dict[str, Any]:
    """
    生成符合 Juice Shop /api/Addresss/ 校验规则的随机收货地址。
    注意 Juice Shop 后端校验：mobileNum 必须是 10 位整数，zipCode 不超过 8 位。
    """
    # TODO 1: 返回包含以下 7 个字段的字典（用全局 fake 对象动态生成）：
    #         "country": fake.country()[:30]
    #         "fullName": fake.name()[:30]
    #         "mobileNum": fake.random_int(min=1000000000, max=9999999999)
    #         "zipCode": fake.postcode()[:8]
    #         "streetAddress": fake.street_address()[:60]
    #         "city": fake.city()[:30]
    #         "state": fake.state_abbr()
    return {
        "country": fake.country()[:30],
        "fullName": fake.name()[:30],
        "mobileNum": fake.random_int(min=1000000000, max=9999999999),
        "zipCode": fake.postcode()[:8],
        "streetAddress": fake.street_address()[:60],
        "city": fake.city()[:30],
        "state": fake.state_abbr()
    }
