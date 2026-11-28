# -*- coding: utf-8 -*-
"""ROLE_ACTION_TABLE — the single source of truth for SOP permissions.

Imported by:
  - app/main.py        (enforcement at the route layer)
  - generate_matrix.py (renders docs/sop_permission_matrix.md)
  - tests/*            (parametrized assertions; matrix-doc equality)

Rule provenance (order brief verbatim):
  - 发布与停用 → 仅 运营主管、知识管理员
  - 待办 开始/完成/跳过 → 仅 执行人或被委托人（object-level, not role-based）
  - 改派与取消实例 → 仅 主管（mapped to 运营主管 — the only supervisor role)
  - 手动发起实例 → 需对业务对象有访问权 (object ACL, no role bypasses it)
  - 反馈处理 → 模板负责岗位 (template.responsible_role)
  - 团队待办查看 → 主管，限本会所
Roles (8, verbatim from the order):
  前台、运营专员、会员经理、商机经理、招商顾问、运营主管、知识管理员、管理层
Roles/actions with no explicit rule in the order (模板草稿编辑 editor set,
管理层 no privileges) are documented implementation choices — see README
「口径说明」 and the matrix footnotes.
"""
from __future__ import annotations

ROLES = ["前台", "运营专员", "会员经理", "商机经理", "招商顾问", "运营主管", "知识管理员", "管理层"]

SUPERVISOR_ROLE = "运营主管"  # the order's 「主管」 — the only supervisor role

# Role-gated actions: role -> allowed role set.
ROLE_ACTIONS = {
    "template_draft_edit": {"运营专员", "运营主管", "知识管理员"},  # documented choice
    "template_publish": {"运营主管", "知识管理员"},                 # order: 仅运营主管与知识管理员
    "template_deactivate": {"运营主管", "知识管理员"},              # order: 仅运营主管与知识管理员
    "instance_reassign": {SUPERVISOR_ROLE},                        # order: 仅主管
    "instance_cancel": {SUPERVISOR_ROLE},                          # order: 仅主管
    "team_todo_view": {SUPERVISOR_ROLE},                           # order: 主管，限本会所
}

# Object-level actions: not resolved by role alone.
OBJECT_ACTIONS = {
    "instance_initiate": "需对业务对象有访问权（对象 ACL；任何角色都不豁免）",
    "todo_start": "仅执行人或被委托人",
    "todo_complete": "仅执行人或被委托人",
    "todo_skip": "仅执行人或被委托人",
    "feedback_handle": "模板负责岗位（template.responsible_role）",
}

ACTION_LABELS = {
    "template_draft_edit": "模板草稿编辑",
    "template_publish": "发布",
    "template_deactivate": "停用",
    "instance_reassign": "改派实例",
    "instance_cancel": "取消实例",
    "team_todo_view": "团队待办查看（限本会所）",
    "instance_initiate": "手动发起实例",
    "todo_start": "待办开始",
    "todo_complete": "待办完成",
    "todo_skip": "待办跳过",
    "feedback_handle": "反馈处理",
}

ACTION_ORDER = [
    "template_draft_edit",
    "template_publish",
    "template_deactivate",
    "instance_initiate",
    "todo_start",
    "todo_complete",
    "todo_skip",
    "instance_reassign",
    "instance_cancel",
    "feedback_handle",
    "team_todo_view",
]

DENIED_CODE = "permission_denied"
NO_OBJECT_ACCESS_CODE = "no_object_access"


def role_allowed(action: str, role: str) -> bool:
    """Role-gated check. Object-level actions raise — they need entity context."""
    if action in OBJECT_ACTIONS:
        raise ValueError(f"{action} is object-level; use the entity-specific check")
    return role in ROLE_ACTIONS[action]


def matrix_cell(action: str, role: str) -> str:
    """Human-readable matrix cell (used by the generator and doc-equality test)."""
    if action in ROLE_ACTIONS:
        return "✓" if role in ROLE_ACTIONS[action] else "✗"
    return "按对象规则"  # object-level actions are role-independent
