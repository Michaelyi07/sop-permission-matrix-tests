# SOP Permission & Data-Scope Test Suite

Permission and data-scope tests for the SOP module across the eight
order-named roles (前台、运营专员、会员经理、商机经理、招商顾问、运营主管、
知识管理员、管理层), with cross-location (会所) isolation, a generated
Markdown permission matrix and a per-gate verification log. All data
fictional; no client name; the platform self-reference is the
order-designated placeholder 「会员空间平台」.

## What is inside

| Path | Content |
|---|---|
| `permission_table.py` | `ROLE_ACTIONS` / object-level rules — **single source of truth**, imported by the app (enforcement), the matrix generator, and the tests |
| `app/iam.py` | S2-IAM stub (users, 8 roles, 会所 A/B, auth dependency) |
| `app/sop.py` | SOP in-memory domain (templates / instances / todos / business objects) with query-layer site scoping |
| `app/main.py` | FastAPI routes with permission enforcement |
| `tests/test_sop_permissions.py` | Role×action parametrized matrix tests (6 role-gated actions × 8 roles), todo executor-or-delegatee rules, feedback responsible-role rules |
| `tests/test_location_isolation.py` | Cross-会所 blindness at the query layer, identical 404 bodies, B-sees-B control cases |
| `tests/test_object_access.py` | Manual initiation requires object ACL; no role bypass (supervisor included); empty-ACL object denies all roles |
| `tests/test_matrix_doc.py` | Committed matrix doc must equal a fresh render from the table |
| `generate_matrix.py` | Renders `docs/sop_permission_matrix.md` from the table |
| `docs/sop_permission_matrix.md` | The 岗位 × 动作 permission matrix (order-verbatim rule list included) |
| `verification_log.md` | Real commands and raw outputs |

## Permission matrix (岗位 × 动作)

See `docs/sop_permission_matrix.md` (generated from `permission_table.py`;
the version embedded below is identical — equality is asserted by
`tests/test_matrix_doc.py::test_matrix_doc_matches_table_render`).

| 动作 \ 岗位 | 前台 | 运营专员 | 会员经理 | 商机经理 | 招商顾问 | 运营主管 | 知识管理员 | 管理层 |
|---|---|---|---|---|---|---|---|---|
| 模板草稿编辑 | ✗ | ✓ | ✗ | ✗ | ✗ | ✓ | ✓ | ✗ |
| 发布 | ✗ | ✗ | ✗ | ✗ | ✗ | ✓ | ✓ | ✗ |
| 停用 | ✗ | ✗ | ✗ | ✗ | ✗ | ✓ | ✓ | ✗ |
| 手动发起实例 | 按对象规则 | 按对象规则 | 按对象规则 | 按对象规则 | 按对象规则 | 按对象规则 | 按对象规则 | 按对象规则 |
| 待办开始 | 按对象规则 | 按对象规则 | 按对象规则 | 按对象规则 | 按对象规则 | 按对象规则 | 按对象规则 | 按对象规则 |
| 待办完成 | 按对象规则 | 按对象规则 | 按对象规则 | 按对象规则 | 按对象规则 | 按对象规则 | 按对象规则 | 按对象规则 |
| 待办跳过 | 按对象规则 | 按对象规则 | 按对象规则 | 按对象规则 | 按对象规则 | 按对象规则 | 按对象规则 | 按对象规则 |
| 改派实例 | ✗ | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | ✗ |
| 取消实例 | ✗ | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | ✗ |
| 反馈处理 | 按对象规则 | 按对象规则 | 按对象规则 | 按对象规则 | 按对象规则 | 按对象规则 | 按对象规则 | 按对象规则 |
| 团队待办查看（限本会所） | ✗ | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | ✗ |

Object-level rules (the 「按对象规则」 expansion):

- **手动发起实例**：需对业务对象有访问权（对象 ACL；任何角色都不豁免，含运营主管）
- **待办开始 / 完成 / 跳过**：仅执行人或被委托人（主管也不例外）
- **反馈处理**：模板负责岗位（示例模板 tpl-1 的负责岗位=会员经理）

## 口径说明（order-verbatim rules + documented choices)

Order rules (verbatim): 发布与停用（仅运营主管与知识管理员）；待办开始 /
完成 / 跳过（仅执行人或被委托人）；改派与取消实例（仅主管）；手动发起实例
（需对业务对象有访问权）；反馈处理（模板负责岗位）；团队待办查看（主管，
限本会所）；跨会所隔离（会所 A 的主管看不到会所 B 的实例与待办）。

Documented implementation choices:

1. 「仅主管」 maps to **运营主管** — the only supervisor role among the eight.
2. 模板草稿编辑 has no 「仅」 clause in the order; editor set = 运营专员、
   运营主管、知识管理员 (day-to-day SOP maintenance roles); everyone else 403.
3. 管理层 holds no SOP privileges (fail-closed), including team todo viewing.
4. Every role is site-scoped: no role sees another 会所's instances or todos.

## Status-code semantics

| Case | Code | Body |
|---|---|---|
| Role lacks a role-gated action / todo not executor-or-delegatee / feedback not responsible role | 403 | `{"detail": {"error": "permission_denied"}}` |
| Manual initiation without object ACL | 403 | `{"detail": {"error": "no_object_access"}}` |
| Cross-site or missing entity (list/detail/action) | 404 | `{"detail": "Not Found"}` — identical body for missing and cross-site ids (existence-leak prevention) |
| Unknown X-User-Id | 401 | `{"detail": "Unauthorized"}` |

## 集成点（S2-IAM 桩）

| Dependency | Order | Stub shape | Swap point |
|---|---|---|---|
| S2-IAM (identity, roles, data scope) | S2-IAM | `app/iam.py`: `User(id, name, role, site_id)`; auth dependency resolves `X-User-Id` header | Replace `make_auth` with real token verification + role/site resolution |
| SOP endpoints | S3-SOP module | `app/sop.py` in-memory store (`make_store()` seed) | Swap the store for the real SQLAlchemy service; keep `permission_table.py` as the shared policy source |
| Object ACL | business-object access | `BusinessObject.acl_user_ids` | Replace with the real object-ACL service |

## Running

```bash
python generate_matrix.py     # regenerate the matrix doc (idempotent)
python -m pytest -q           # 96 tests, all pass
python -m pytest -v           # per-case output; test ids match matrix cells
                              # (on Windows consoles CJK ids may render as
                              #  \uXXXX escapes — decode before eyeballing)
```

Environment: Python 3.13.14, FastAPI 0.165.0, pytest 9.2.0, httpx 0.28.1.
No database required (in-memory stubs per the order's 「可先用接口桩或 mock」).
