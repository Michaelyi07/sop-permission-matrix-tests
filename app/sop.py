# -*- coding: utf-8 -*-
"""SOP in-memory domain: templates, instances, todos, business objects.

Site (会所) scoping is enforced at the query layer here — presentation cannot
un-see data. Cross-site access returns 404 with the SAME body everywhere
(existence-leak prevention; see tests/test_location_isolation.py).
"""
from __future__ import annotations

from dataclasses import dataclass, field

NOT_FOUND = {"detail": "Not Found"}  # every 404 uses this exact body


@dataclass
class BusinessObject:
    id: str
    acl_user_ids: set = field(default_factory=set)  # 对象访问权 (S2-CRM 对象 ACL 桩)


@dataclass
class Template:
    id: str
    title: str
    site_id: str
    responsible_role: str      # 反馈处理的模板负责岗位
    object_id: str             # 关联业务对象（手动发起实例需其访问权）
    status: str = "draft"      # draft | published | deactivated


@dataclass
class Instance:
    id: str
    template_id: str
    site_id: str
    status: str = "active"     # active | cancelled | completed


@dataclass
class Todo:
    id: str
    instance_id: str
    site_id: str
    title: str
    executor_id: str
    delegatee_id: str | None = None
    status: str = "pending"    # pending | in_progress | completed | skipped


@dataclass
class SOPStore:
    objects: dict = field(default_factory=dict)
    templates: dict = field(default_factory=dict)
    instances: dict = field(default_factory=dict)
    todos: dict = field(default_factory=dict)

    def add_object(self, o: BusinessObject) -> BusinessObject:
        self.objects[o.id] = o
        return o

    def add_template(self, t: Template) -> Template:
        self.templates[t.id] = t
        return t

    def add_instance(self, i: Instance) -> Instance:
        self.instances[i.id] = i
        return i

    def add_todo(self, t: Todo) -> Todo:
        self.todos[t.id] = t
        return t

    # ---- query-layer site scoping ----
    def instances_of_site(self, site_id: str) -> list:
        return [i for i in self.instances.values() if i.site_id == site_id]

    def todos_of_site(self, site_id: str) -> list:
        return [t for t in self.todos.values() if t.site_id == site_id]

    def get_instance_scoped(self, instance_id: str, site_id: str) -> Instance | None:
        inst = self.instances.get(instance_id)
        if inst is None or inst.site_id != site_id:
            return None  # cross-site == not found (no existence leak)
        return inst

    def get_todo_scoped(self, todo_id: str, site_id: str) -> Todo | None:
        todo = self.todos.get(todo_id)
        if todo is None or todo.site_id != site_id:
            return None
        return todo


def make_store() -> SOPStore:
    """Seed fictional data across two 会所 for the test suite."""
    s = SOPStore()

    # business objects: OBJ1 grants ACL to the 运营专员 of site-A only
    s.add_object(BusinessObject(id="obj-1", acl_user_ids={"u-ops"}))
    s.add_object(BusinessObject(id="obj-2", acl_user_ids=set()))  # nobody

    # templates (T3 stays in draft for edit/publish tests)
    s.add_template(Template(id="tpl-1", title="会员回访 SOP", site_id="site-A",
                            responsible_role="会员经理", object_id="obj-1",
                            status="published"))
    s.add_template(Template(id="tpl-2", title="商机跟进 SOP", site_id="site-A",
                            responsible_role="商机经理", object_id="obj-1",
                            status="published"))
    s.add_template(Template(id="tpl-3", title="入驻材料核验 SOP", site_id="site-A",
                            responsible_role="运营专员", object_id="obj-1",
                            status="draft"))
    s.add_template(Template(id="tpl-4", title="B 会所活动执行 SOP", site_id="site-B",
                            responsible_role="会员经理", object_id="obj-1",
                            status="published"))
    # tpl-5 references the empty-ACL object (obj-2): manual initiation must be
    # denied for every role — the ACL, not the role, decides
    s.add_template(Template(id="tpl-5", title="无关联对象访问权模板", site_id="site-A",
                            responsible_role="前台", object_id="obj-2",
                            status="published"))

    # instances
    s.add_instance(Instance(id="ins-1", template_id="tpl-1", site_id="site-A"))
    s.add_instance(Instance(id="ins-2", template_id="tpl-4", site_id="site-B"))
    # dedicated instance WITHOUT todos: reassign/cancel matrix tests act here so
    # the allow-case cannot disturb todo-executor state used by other tests
    s.add_instance(Instance(id="ins-9", template_id="tpl-2", site_id="site-A"))

    # todos: TD1 executor=运营专员A; TD2 executor=前台A with delegatee=运营专员A
    s.add_todo(Todo(id="td-1", instance_id="ins-1", site_id="site-A",
                    title="拨打回访电话", executor_id="u-ops"))
    s.add_todo(Todo(id="td-2", instance_id="ins-1", site_id="site-A",
                    title="整理回访记录", executor_id="u-front", delegatee_id="u-ops"))
    s.add_todo(Todo(id="td-3", instance_id="ins-2", site_id="site-B",
                    title="B 会所场地准备", executor_id="u-ops-b"))
    return s
