# -*- coding: utf-8 -*-
"""Shared fixtures: app client + authenticated test helpers."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest
from fastapi.testclient import TestClient

from app.main import build_app


# user ids by role at 会所 A (see app/iam.py)
ROLE_USER = {
    "前台": "u-front",
    "运营专员": "u-ops",
    "会员经理": "u-member",
    "商机经理": "u-bizopp",
    "招商顾问": "u-bd",
    "运营主管": "u-sup",
    "知识管理员": "u-kb",
    "管理层": "u-mgmt",
}


@pytest.fixture()
def client():
    # App factory: every test gets a FRESH IAM + SOP store — no shared mutable
    # state between tests, no cleanup ordering hazards.
    with TestClient(build_app()) as c:
        yield c


def call_as(client, user_id: str, method: str, url: str, json_body: dict | None = None):
    return client.request(method, url, json=json_body, headers={"X-User-Id": user_id})


def as_role(client, role: str, method: str, url: str, json_body: dict | None = None):
    return call_as(client, ROLE_USER[role], method, url, json_body)
