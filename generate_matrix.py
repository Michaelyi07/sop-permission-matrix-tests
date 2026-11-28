# -*- coding: utf-8 -*-
"""Matrix generator: renders docs/sop_permission_matrix.md from
permission_table (single source of truth). Rerunning must be idempotent —
tests/test_matrix_doc.py asserts the committed doc matches a fresh render.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).resolve().parent))

import permission_table as pt

OUT = Path(__file__).resolve().parent / "docs" / "sop_permission_matrix.md"

FOOTNOTES = {
    "instance_initiate": "需对业务对象有访问权（对象 ACL；任何角色都不豁免，含运营主管）",
    "todo_start": "仅执行人或被委托人（主管也不例外）",
    "todo_complete": "仅执行人或被委托人（主管也不例外）",
    "todo_skip": "仅执行人或被委托人（主管也不例外）",
    "feedback_handle": "模板负责岗位（示例模板 tpl-1 的负责岗位=会员经理）",
}


def render() -> str:
    lines = []
    lines.append("# SOP 模块权限矩阵（岗位 × 动作）")
    lines.append("")
    lines.append("由 `permission_table.ROLE_ACTIONS` 单源生成（generate_matrix.py）；")
    lines.append("与测试用例一一对应（tests/test_matrix_doc.py 断言）。全部岗位名为订单原文逐字口径。")
    lines.append("")
    header = "| 动作 \\ 岗位 | " + " | ".join(pt.ROLES) + " |"
    sep = "|---|" + "---|" * len(pt.ROLES)
    lines += [header, sep]
    for action in pt.ACTION_ORDER:
        cells = [pt.matrix_cell(action, role) for role in pt.ROLES]
        lines.append(f"| {pt.ACTION_LABELS[action]} | " + " | ".join(cells) + " |")
    lines += ["", "## 对象级规则（「按对象规则」的展开）", ""]
    for action in pt.ACTION_ORDER:
        if action in FOOTNOTES:
            lines.append(f"- **{pt.ACTION_LABELS[action]}**：{FOOTNOTES[action]}")
    lines += [
        "",
        "## 订单原文规则对照（逐字）",
        "",
        "- 发布与停用（仅运营主管与知识管理员）",
        "- 待办开始 / 完成 / 跳过（仅执行人或被委托人）",
        "- 改派与取消实例（仅主管）",
        "- 手动发起实例（需对业务对象有访问权）",
        "- 反馈处理（模板负责岗位）",
        "- 团队待办查看（主管，限本会所）",
        "- 跨会所隔离：会所 A 的主管看不到会所 B 的实例与待办",
        "",
        "## 口径说明",
        "",
        "- 「仅主管」映射为 **运营主管**（8 岗位中唯一主管角色）。",
        "- 模板草稿编辑订单未限定「仅」，实现口径 = 运营专员、运营主管、知识管理员（SOP 日常维护岗）；其余岗位 403。",
        "- 管理层无任何 SOP 特权（fail-closed）。",
        "- 全部岗位按会所（site）隔离：任何角色都看不到其他会所的实例与待办。",
        "- ✓=允许；✗=403 permission_denied；对象级动作的允许与否取决于实体状态，见上表展开。",
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    OUT.write_text(render(), encoding="utf-8")
    print(f"matrix written: {OUT}")


if __name__ == "__main__":
    main()
