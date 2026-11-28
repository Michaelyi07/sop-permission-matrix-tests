# -*- coding: utf-8 -*-
"""Matrix-doc equality gate: the committed docs/sop_permission_matrix.md must
equal a fresh render from permission_table (README claims = generated truth).
"""
from __future__ import annotations

from pathlib import Path

import generate_matrix
import permission_table as pt


def test_matrix_doc_matches_table_render():
    committed = (Path(generate_matrix.OUT)).read_text(encoding="utf-8")
    assert committed == generate_matrix.render(), \
        "docs/sop_permission_matrix.md is stale — rerun generate_matrix.py"


def test_matrix_enumerates_all_eight_roles():
    text = Path(generate_matrix.OUT).read_text(encoding="utf-8")
    for role in pt.ROLES:
        assert role in text, f"role missing from matrix doc: {role}"


def test_matrix_enumerates_all_actions():
    text = Path(generate_matrix.OUT).read_text(encoding="utf-8")
    for action in pt.ACTION_ORDER:
        assert pt.ACTION_LABELS[action] in text, f"action missing: {action}"


def test_only_clauses_land_in_footnotes():
    text = Path(generate_matrix.OUT).read_text(encoding="utf-8")
    for phrase in ("仅运营主管与知识管理员", "仅执行人或被委托人",
                   "限本会所", "对象 ACL", "模板负责岗位"):
        assert phrase in text, f"order verbatim rule missing from matrix: {phrase}"
