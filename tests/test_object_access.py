# -*- coding: utf-8 -*-
"""Manual instance initiation requires business-object access (ACL); no role
bypasses it — a supervisor without ACL is still denied.
"""
from __future__ import annotations

from tests.conftest import as_role, call_as

INITIATE = "/api/sop/templates/tpl-1/instances"       # tpl-1.object_id = obj-1


def test_user_with_object_access_initiates(client):
    r = as_role(client, "运营专员", "POST", INITIATE)  # u-ops ∈ obj-1 ACL
    assert r.status_code == 201
    assert r.json()["ok"] is True


def test_user_without_object_access_denied(client):
    r = as_role(client, "前台", "POST", INITIATE)      # u-front ∉ obj-1 ACL
    assert r.status_code == 403
    assert r.json()["detail"]["error"] == "no_object_access"


def test_supervisor_without_object_access_still_denied(client):
    # 角色不豁免对象 ACL：主管无访问权 → 403
    r = as_role(client, "运营主管", "POST", INITIATE)  # u-sup ∉ obj-1 ACL
    assert r.status_code == 403
    assert r.json()["detail"]["error"] == "no_object_access"


def test_knowledge_admin_without_object_access_denied(client):
    r = as_role(client, "知识管理员", "POST", INITIATE)
    assert r.status_code == 403
    assert r.json()["detail"]["error"] == "no_object_access"


def test_empty_acl_object_denies_every_role(client):
    # tpl-5 关联 obj-2（ACL 为空）：全部 8 岗位尝试发起均 403
    import permission_table as pt
    for role in pt.ROLES:
        r = as_role(client, role, "POST", "/api/sop/templates/tpl-5/instances")
        assert r.status_code == 403, f"role={role}"
        assert r.json()["detail"]["error"] == "no_object_access"


def test_cross_site_template_initiate_404(client):
    # B 会所模板对 A 会所用户不可见（404 先于 ACL 判定）
    r = call_as(client, "u-ops", "POST", "/api/sop/templates/tpl-4/instances")
    assert r.status_code == 404
    assert r.json() == {"detail": "Not Found"}
