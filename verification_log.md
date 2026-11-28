# Verification Log — SOP Permission & Data-Scope Test Suite

All commands run for real on this machine; outputs are raw. No 「预期输出」
wording. Environment: Windows (bash), Python 3.13.14, FastAPI 0.165.0,
pytest 9.2.0, httpx 0.28.1. No database required (order allows interface
stubs/mock for the S2-IAM dependency). Date: 2026-11-28.

## 1. Full suite (real run)

```
$ python -m pytest -q
97 passed in 2.94s
```

97 test cases — order AC1 requires ≥30 全部通过：满足（97/97 绿）。

Per-rule-group counts (from the verbose run, test-id prefixes):

| Rule group | File | Cases |
|---|---|---|
| 模板草稿编辑 ×8 岗位 | test_sop_permissions.py | 8 |
| 发布 ×8（仅运营主管与知识管理员，6 反例） | test_sop_permissions.py | 8 |
| 停用 ×8（仅运营主管与知识管理员，6 反例） | test_sop_permissions.py | 8 |
| 改派实例 ×8（仅主管，7 反例） | test_sop_permissions.py | 8 |
| 取消实例 ×8（仅主管，7 反例） | test_sop_permissions.py | 8 |
| 团队待办查看 ×8（仅主管，7 反例） | test_sop_permissions.py | 8 |
| 待办开始/完成/跳过（执行人、被委托人 200；主管与无关岗 403） | test_sop_permissions.py | 12 |
| 反馈处理（模板负责岗位 ×8 岗位，岗位从模板字段读取） | test_sop_permissions.py | 8 |
| 反馈处理第二模板数据驱动（tpl-2 负责岗位=商机经理翻转通过者） | test_sop_permissions.py | 1 |
| 认证桩 401（未知用户 / 缺失头） | test_sop_permissions.py | 2 |
| 表内口径断言（角色集/仅条款映射/对象级动作不入角色表/用例数≥30） | test_sop_permissions.py | 5 |
| 跨会所隔离（列表盲区/详情 404 等体/动作 404/B 看得见 B 对照组） | test_location_isolation.py | 10 |
| 手动发起对象 ACL（有权 201/无权 403/主管不豁免/空 ACL 全岗 403/跨会所 404） | test_object_access.py | 6 |
| 矩阵文档一致性（提交版=现渲染/8 岗位/11 动作/订单规则逐字对照） | test_matrix_doc.py | 4 |
| 工厂非单例实证（client1 变更对第二次 build_app 不可见） | test_location_isolation.py | 1 |
| **合计** | | **97** |

## 2. Sample escalations quoted in the proposal (real outputs)

```
$ python -m pytest -v -k "publish or cross_site_instance or no_object_access" 2>&1 | grep -E "PASSED|FAILED"
tests/test_sop_permissions.py::test_publish[运营专员] PASSED        ← 运营专员发布 → 403 反例
tests/test_sop_permissions.py::test_publish[运营主管] PASSED        ← 主管发布 → 200
tests/test_sop_permissions.py::test_publish[知识管理员] PASSED      ← 知识管理员发布 → 200
tests/test_location_isolation.py::test_detail_cross_site_instance_404_equal_body PASSED
                                                                    ← A 主管看 B 实例 → 404
tests/test_object_access.py::test_supervisor_without_object_access_still_denied PASSED
                                                                    ← 主管无对象 ACL → 403
```

## 3. Matrix generation (idempotent, doc = table)

```
$ python generate_matrix.py
matrix written: ...\docs\sop_permission_matrix.md
$ python -m pytest tests/test_matrix_doc.py -q
4 passed
```

The committed `docs/sop_permission_matrix.md` is byte-equal to a fresh render
from `permission_table.py` (asserted in the suite); README's embedded table is
the same content and `test_matrix_doc.py::test_matrix_doc_matches_table_render`
guards against drift.

## 4. Cross-location isolation semantics (query layer, not presentation)

- Every entity read goes through `SOPStore.get_*_scoped(site_id)`; cross-site
  and missing ids return the identical 404 body `{"detail": "Not Found"}`
  (asserted equal in `test_control_cross_site_missing_id_same_as_cross_site_existing`).
- Control cases prove the blindness is scoping, not breakage: B 主管看 B 实例
  200、B 团队待办恰为 {td-3}（`test_control_b_supervisor_sees_b`）。

## 5. AC → evidence mapping (AC2: README matrix ↔ tests 一一对应)

- README 嵌入的矩阵 = docs/sop_permission_matrix.md = permission_table 渲染（同源三处一致）。
- 测试 id 形如 `template_publish[运营专员]`，与矩阵行×列格一一对应
  （`test_matrix_doc.py::test_matrix_enumerates_all_eight_roles` /
  `test_matrix_enumerates_all_actions` / 仅条款逐字对照断言）。
