# -*- coding: utf-8 -*-
"""Cross-location (会所) isolation: enforced at the query layer, identical 404
bodies to prevent existence leaks, with control cases proving B still sees B.
"""
from __future__ import annotations

from tests.conftest import call_as

NOT_FOUND_BODY = {"detail": "Not Found"}


def test_list_instances_blind_to_other_site(client):
    r = call_as(client, "u-sup", "GET", "/api/sop/instances")  # 会所 A 主管
    assert r.status_code == 200
    ids = [row["id"] for row in r.json()]
    assert "ins-2" not in ids          # 会所 B 实例不可见
    assert "ins-1" in ids              # 本会所实例可见


def test_list_todos_blind_to_other_site(client):
    r = call_as(client, "u-sup", "GET", "/api/sop/todos/team")
    assert r.status_code == 200
    ids = [row["id"] for row in r.json()]
    assert "td-3" not in ids           # 会所 B 待办不可见


def test_team_todos_limited_to_own_site(client):
    r = call_as(client, "u-sup", "GET", "/api/sop/todos/team")
    ids = {row["id"] for row in r.json()}
    assert ids == {"td-1", "td-2"}     # 恰为本会所待办全集


def test_detail_cross_site_instance_404_equal_body(client):
    r = call_as(client, "u-sup", "GET", "/api/sop/instances/ins-2")  # A 主管看 B 实例
    assert r.status_code == 404
    assert r.json() == NOT_FOUND_BODY


def test_feedback_cross_site_404(client):
    # 会所 A 的模板负责岗位（会员经理）对 B 实例反馈 → 404（先于权限判定）
    r = call_as(client, "u-member", "POST", "/api/sop/instances/ins-2/feedback",
                json_body={"comment": "fictional"})
    assert r.status_code == 404
    assert r.json() == NOT_FOUND_BODY


def test_reassign_cross_site_404(client):
    r = call_as(client, "u-sup", "POST", "/api/sop/instances/ins-2/reassign",
                json_body={"new_executor_id": "u-ops"})
    assert r.status_code == 404
    assert r.json() == NOT_FOUND_BODY


def test_cancel_cross_site_404(client):
    r = call_as(client, "u-sup", "POST", "/api/sop/instances/ins-2/cancel")
    assert r.status_code == 404
    assert r.json() == NOT_FOUND_BODY


def test_todo_action_cross_site_404(client):
    # A 会所执行人试图操作 B 会所待办 → 404（scope 先于动作判定）
    r = call_as(client, "u-ops", "POST", "/api/sop/todos/td-3/start")
    assert r.status_code == 404
    assert r.json() == NOT_FOUND_BODY


def test_control_b_supervisor_sees_b(client):
    # 对照组：B 主管仍正常看到 B 会所实例与待办
    r = call_as(client, "u-sup-b", "GET", "/api/sop/instances/ins-2")
    assert r.status_code == 200
    r = call_as(client, "u-sup-b", "GET", "/api/sop/todos/team")
    assert r.status_code == 200
    ids = {row["id"] for row in r.json()}
    assert ids == {"td-3"}


def test_control_cross_site_missing_id_same_as_cross_site_existing(client):
    # 不存在的 id 与跨会所存在的 id 返回完全相同的 404 体（防存在性泄漏）
    r_missing = call_as(client, "u-sup", "GET", "/api/sop/instances/ins-nope")
    r_cross = call_as(client, "u-sup", "GET", "/api/sop/instances/ins-2")
    assert r_missing.status_code == 404 and r_cross.status_code == 404
    assert r_missing.json() == r_cross.json() == NOT_FOUND_BODY


def test_app_factory_yields_fresh_state(client):
    # 反「工厂单例化」：client1 发起新实例后，第二个 build_app() 实例看不到它
    from fastapi.testclient import TestClient
    from app.main import build_app

    r = call_as(client, "u-ops", "POST", "/api/sop/templates/tpl-1/instances")
    assert r.status_code == 201
    new_id = r.json()["instance"]

    with TestClient(build_app()) as client2:
        r2 = call_as(client2, "u-ops", "GET", "/api/sop/instances")
        ids = {row["id"] for row in r2.json()}
        assert new_id not in ids          # 全新状态：client1 的变更不可见
        assert "ins-1" in ids             # 种子数据齐全
