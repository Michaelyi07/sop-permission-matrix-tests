# -*- coding: utf-8 -*-
"""Permission-matrix tests: every (role, action) pair asserted exactly per
permission_table.ROLE_ACTIONS, with negative cases for every 「仅」 clause.

Test-ID convention: <action>[<role>] — the matrix doc must enumerate the same
set (asserted in test_matrix_doc.py).
"""
from __future__ import annotations

import pytest

import permission_table as pt
from tests.conftest import ROLE_USER, as_role, call_as

# template used for role-gated template actions (draft one, published one)
DRAFT_TPL = "/api/sop/templates/tpl-3/draft"
PUBLISH_TPL = "/api/sop/templates/tpl-1/publish"
DEACTIVATE_TPL = "/api/sop/templates/tpl-1/deactivate"
REASSIGN = "/api/sop/instances/ins-9/reassign"
CANCEL = "/api/sop/instances/ins-9/cancel"
TEAM_TODOS = "/api/sop/todos/team"


def param(action: str):
    """Parametrize over all 8 roles with allow/deny expectation from the table."""
    rows = []
    for role in pt.ROLES:
        expect = 200 if pt.role_allowed(action, role) else 403
        rows.append(pytest.param(role, expect, id=f"{action}[{role}]"))
    return rows


METHOD_URL = {
    "template_draft_edit": ("PUT", DRAFT_TPL, {"content": "fictional edit"}),
    "template_publish": ("POST", PUBLISH_TPL, None),
    "template_deactivate": ("POST", DEACTIVATE_TPL, None),
    "instance_reassign": ("POST", REASSIGN, {"new_executor_id": "u-ops"}),
    "instance_cancel": ("POST", CANCEL, None),
    "team_todo_view": ("GET", TEAM_TODOS, None),
}


@pytest.mark.parametrize("role,expect", param("template_draft_edit"))
def test_draft_edit(client, role, expect):
    method, url, body = METHOD_URL["template_draft_edit"]
    r = as_role(client, role, method, url, body)
    assert r.status_code == expect, f"role={role} expected={expect} got={r.status_code} {r.text}"
    if expect == 403:
        assert r.json()["detail"]["error"] == "permission_denied"


@pytest.mark.parametrize("role,expect", param("template_publish"))
def test_publish(client, role, expect):
    method, url, body = METHOD_URL["template_publish"]
    r = as_role(client, role, method, url, body)
    assert r.status_code == expect
    if expect == 403:
        assert r.json()["detail"]["error"] == "permission_denied"


@pytest.mark.parametrize("role,expect", param("template_deactivate"))
def test_deactivate(client, role, expect):
    method, url, body = METHOD_URL["template_deactivate"]
    r = as_role(client, role, method, url, body)
    assert r.status_code == expect
    if expect == 403:
        assert r.json()["detail"]["error"] == "permission_denied"


@pytest.mark.parametrize("role,expect", param("instance_reassign"))
def test_reassign(client, role, expect):
    method, url, body = METHOD_URL["instance_reassign"]
    r = as_role(client, role, method, url, body)
    assert r.status_code == expect
    if expect == 403:
        assert r.json()["detail"]["error"] == "permission_denied"


@pytest.mark.parametrize("role,expect", param("instance_cancel"))
def test_cancel(client, role, expect):
    method, url, body = METHOD_URL["instance_cancel"]
    r = as_role(client, role, method, url, body)
    assert r.status_code == expect
    if expect == 403:
        assert r.json()["detail"]["error"] == "permission_denied"


@pytest.mark.parametrize("role,expect", param("team_todo_view"))
def test_team_todo_view(client, role, expect):
    method, url, body = METHOD_URL["team_todo_view"]
    r = as_role(client, role, method, url, body)
    assert r.status_code == expect
    if expect == 403:
        assert r.json()["detail"]["error"] == "permission_denied"


# ---- todo start/complete/skip: 仅执行人或被委托人（主管也不例外） ----

TODO_START = "/api/sop/todos/td-1/start"      # executor = u-ops (运营专员)
TODO_COMPLETE = "/api/sop/todos/td-2/complete"  # executor=前台, delegatee=运营专员
TODO_SKIP = "/api/sop/todos/td-2/skip"

TODO_CASES = [
    # (todo url, acting user, expect, note)
    (TODO_START, "u-ops", 200, "executor starts own todo"),
    (TODO_START, "u-front", 403, "colleague is denied"),
    (TODO_START, "u-sup", 403, "supervisor is denied (仅执行人或被委托人)"),
    (TODO_START, "u-kb", 403, "knowledge admin is denied"),
    (TODO_COMPLETE, "u-ops", 200, "delegatee completes"),
    (TODO_COMPLETE, "u-front", 200, "executor completes"),
    (TODO_COMPLETE, "u-sup", 403, "supervisor is denied"),
    (TODO_COMPLETE, "u-mgmt", 403, "management is denied"),
    (TODO_SKIP, "u-ops", 200, "delegatee skips"),
    (TODO_SKIP, "u-front", 200, "executor skips"),
    (TODO_SKIP, "u-sup", 403, "supervisor is denied"),
    (TODO_SKIP, "u-bd", 403, "unrelated role is denied"),
]


@pytest.mark.parametrize("url,user,expect,note", TODO_CASES)
def test_todo_actions_executor_or_delegatee_only(client, url, user, expect, note):
    action = url.rsplit("/", 1)[-1]
    r = call_as(client, user, "POST", url)
    assert r.status_code == expect, f"{note}: got {r.status_code} {r.text}"
    if expect == 403:
        assert r.json()["detail"]["error"] == "permission_denied"


# ---- feedback: 模板负责岗位 (tpl-1.responsible_role = 会员经理) ----

FEEDBACK = "/api/sop/instances/ins-1/feedback"


@pytest.mark.parametrize("role", pt.ROLES, ids=[f"feedback_handle[{r}]" for r in pt.ROLES])
def test_feedback_responsible_role_only(client, role):
    # responsible role is read from the seeded template, not hardcoded —
    # keeps this test honest if the seed changes
    store = client.app.state.store
    responsible = store.templates["tpl-1"].responsible_role
    expect = 200 if role == responsible else 403
    r = as_role(client, role, "POST", FEEDBACK, {"comment": "fictional"})
    assert r.status_code == expect, f"role={role} got {r.status_code} {r.text}"
    if expect == 403:
        assert r.json()["detail"]["error"] == "permission_denied"


def test_feedback_second_template_data_driven(client):
    # ins-9 belongs to tpl-2 (responsible role = 商机经理) — proves the rule
    # reads template.responsible_role instead of a hardcoded role: a different
    # template flips which role passes
    store = client.app.state.store
    responsible = store.templates["tpl-2"].responsible_role
    r_ok = call_as(client, ROLE_USER[responsible], "POST",
                   "/api/sop/instances/ins-9/feedback", json_body={"comment": "fictional"})
    assert r_ok.status_code == 200
    # the responsible role of tpl-1 must be denied on tpl-2's instance
    other = "会员经理" if responsible != "会员经理" else "运营主管"
    r_denied = call_as(client, ROLE_USER[other], "POST",
                       "/api/sop/instances/ins-9/feedback", json_body={"comment": "fictional"})
    assert r_denied.status_code == 403
    assert r_denied.json()["detail"]["error"] == "permission_denied"


def test_unknown_user_401(client):
    r = client.request("GET", "/api/sop/instances", headers={"X-User-Id": "u-ghost"})
    assert r.status_code == 401


def test_missing_header_401(client):
    r = client.request("GET", "/api/sop/instances")
    assert r.status_code == 401


# ---- matrix/table sanity ----

def test_role_action_table_covers_all_order_named_roles():
    assert set(pt.ROLES) == {"前台", "运营专员", "会员经理", "商机经理",
                             "招商顾问", "运营主管", "知识管理员", "管理层"}


def test_publish_deactivate_restricted_exactly_per_order():
    assert pt.ROLE_ACTIONS["template_publish"] == {"运营主管", "知识管理员"}
    assert pt.ROLE_ACTIONS["template_deactivate"] == {"运营主管", "知识管理员"}


def test_supervisor_role_is_the_only_supervisor():
    assert pt.SUPERVISOR_ROLE == "运营主管"
    assert pt.ROLE_ACTIONS["instance_reassign"] == {"运营主管"}
    assert pt.ROLE_ACTIONS["instance_cancel"] == {"运营主管"}
    assert pt.ROLE_ACTIONS["team_todo_view"] == {"运营主管"}


def test_object_level_actions_never_role_resolved():
    for a in ("instance_initiate", "todo_start", "todo_complete", "todo_skip", "feedback_handle"):
        assert a in pt.OBJECT_ACTIONS and a not in pt.ROLE_ACTIONS


def test_parametrized_pair_count_exceeds_thirty():
    # 6 role-gated actions x 8 roles + 12 todo cases + 8 feedback cases
    total = 6 * len(pt.ROLES) + len(TODO_CASES) + len(pt.ROLES)
    assert total >= 30
