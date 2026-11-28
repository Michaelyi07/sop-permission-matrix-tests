# -*- coding: utf-8 -*-
"""FastAPI routes for the SOP module with permission enforcement.

build_app() is an app FACTORY: every call creates a fresh IAM + SOP store, so
each test runs against an isolated state (no cross-test mutation, no cleanup
ordering hazards). Routes close over the per-instance store/iam.

Every role-gated route checks permission_table.ROLE_ACTIONS; object-level
rules (manual initiation ACL, todo executor/delegatee, feedback responsible
role) are enforced in the route body with the order's verbatim semantics.
Error codes: 401 unauthenticated / 403 {"error":"permission_denied"}
(or {"error":"no_object_access"}) / 404 {"detail":"Not Found"} with an
identical body for cross-site misses (existence-leak prevention).
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel

import permission_table as pt
from app.iam import User, make_auth, make_iam
from app.sop import NOT_FOUND, Instance, make_store


class DraftBody(BaseModel):
    content: str = "updated draft"


class ReassignBody(BaseModel):
    new_executor_id: str


class FeedbackBody(BaseModel):
    comment: str = "fictional feedback"


def build_app() -> FastAPI:
    """App factory — fresh IAM + SOP state per call (test isolation)."""
    iam = make_iam()
    store = make_store()
    auth = make_auth(iam)
    app = FastAPI(title="SOP permission test stub (fictional data)")

    def deny(code: str = pt.DENIED_CODE) -> HTTPException:
        return HTTPException(status_code=403, detail={"error": code})

    # ---------------- templates ----------------

    @app.put("/api/sop/templates/{template_id}/draft")
    def edit_draft(template_id: str, body: DraftBody, user: User = Depends(auth)):
        tpl = store.templates.get(template_id)
        if tpl is None or tpl.site_id != user.site_id:
            raise HTTPException(status_code=404, detail=NOT_FOUND["detail"])
        if not pt.role_allowed("template_draft_edit", user.role):
            raise deny()
        return {"ok": True, "template": tpl.id, "status": tpl.status}

    @app.post("/api/sop/templates/{template_id}/publish")
    def publish(template_id: str, user: User = Depends(auth)):
        tpl = store.templates.get(template_id)
        if tpl is None or tpl.site_id != user.site_id:
            raise HTTPException(status_code=404, detail=NOT_FOUND["detail"])
        if not pt.role_allowed("template_publish", user.role):
            raise deny()
        tpl.status = "published"
        return {"ok": True, "template": tpl.id, "status": tpl.status}

    @app.post("/api/sop/templates/{template_id}/deactivate")
    def deactivate(template_id: str, user: User = Depends(auth)):
        tpl = store.templates.get(template_id)
        if tpl is None or tpl.site_id != user.site_id:
            raise HTTPException(status_code=404, detail=NOT_FOUND["detail"])
        if not pt.role_allowed("template_deactivate", user.role):
            raise deny()
        tpl.status = "deactivated"
        return {"ok": True, "template": tpl.id, "status": tpl.status}

    # ---------------- manual instance initiation (object ACL) ----------------

    @app.post("/api/sop/templates/{template_id}/instances")
    def initiate(template_id: str, user: User = Depends(auth)):
        tpl = store.templates.get(template_id)
        if tpl is None or tpl.site_id != user.site_id:
            raise HTTPException(status_code=404, detail=NOT_FOUND["detail"])
        obj = store.objects.get(tpl.object_id)
        if obj is None or user.id not in obj.acl_user_ids:
            # order: 手动发起实例需对业务对象有访问权 — no role bypasses the ACL
            raise deny(pt.NO_OBJECT_ACCESS_CODE)
        inst = store.add_instance(
            Instance(id=f"ins-{len(store.instances) + 1:03d}",
                     template_id=tpl.id, site_id=tpl.site_id))
        return JSONResponse(status_code=201, content={"ok": True, "instance": inst.id})

    # ---------------- instances: reassign / cancel (仅主管) ----------------

    @app.post("/api/sop/instances/{instance_id}/reassign")
    def reassign(instance_id: str, body: ReassignBody, user: User = Depends(auth)):
        inst = store.get_instance_scoped(instance_id, user.site_id)
        if inst is None:
            raise HTTPException(status_code=404, detail=NOT_FOUND["detail"])
        if not pt.role_allowed("instance_reassign", user.role):
            raise deny()
        if body.new_executor_id not in iam.users:
            raise HTTPException(status_code=404, detail=NOT_FOUND["detail"])
        for todo in store.todos.values():
            if todo.instance_id == inst.id:
                todo.executor_id = body.new_executor_id
        return {"ok": True, "instance": inst.id, "executor": body.new_executor_id}

    @app.post("/api/sop/instances/{instance_id}/cancel")
    def cancel(instance_id: str, user: User = Depends(auth)):
        inst = store.get_instance_scoped(instance_id, user.site_id)
        if inst is None:
            raise HTTPException(status_code=404, detail=NOT_FOUND["detail"])
        if not pt.role_allowed("instance_cancel", user.role):
            raise deny()
        inst.status = "cancelled"
        return {"ok": True, "instance": inst.id, "status": inst.status}

    @app.get("/api/sop/instances")
    def list_instances(user: User = Depends(auth)):
        return [{"id": i.id, "template_id": i.template_id, "status": i.status}
                for i in store.instances_of_site(user.site_id)]

    @app.get("/api/sop/instances/{instance_id}")
    def instance_detail(instance_id: str, user: User = Depends(auth)):
        inst = store.get_instance_scoped(instance_id, user.site_id)
        if inst is None:
            raise HTTPException(status_code=404, detail=NOT_FOUND["detail"])
        return {"id": inst.id, "template_id": inst.template_id, "status": inst.status}

    # ---------------- todos: start / complete / skip (执行人或被委托人) ----------------

    def _todo_action(todo_id: str, user: User, action: str, new_status: str):
        todo = store.get_todo_scoped(todo_id, user.site_id)
        if todo is None:
            raise HTTPException(status_code=404, detail=NOT_FOUND["detail"])
        # order: 仅执行人或被委托人 — supervisors included in the denial
        if user.id not in (todo.executor_id, todo.delegatee_id):
            raise deny()
        todo.status = new_status
        return {"ok": True, "todo": todo.id, "status": todo.status, "action": action}

    @app.post("/api/sop/todos/{todo_id}/start")
    def todo_start(todo_id: str, user: User = Depends(auth)):
        return _todo_action(todo_id, user, "start", "in_progress")

    @app.post("/api/sop/todos/{todo_id}/complete")
    def todo_complete(todo_id: str, user: User = Depends(auth)):
        return _todo_action(todo_id, user, "complete", "completed")

    @app.post("/api/sop/todos/{todo_id}/skip")
    def todo_skip(todo_id: str, user: User = Depends(auth)):
        return _todo_action(todo_id, user, "skip", "skipped")

    # ---------------- feedback (模板负责岗位) ----------------

    @app.post("/api/sop/instances/{instance_id}/feedback")
    def feedback(instance_id: str, body: FeedbackBody, user: User = Depends(auth)):
        inst = store.get_instance_scoped(instance_id, user.site_id)
        if inst is None:
            raise HTTPException(status_code=404, detail=NOT_FOUND["detail"])
        tpl = store.templates[inst.template_id]
        if user.role != tpl.responsible_role:
            raise deny()
        return {"ok": True, "instance": inst.id, "handled_by": user.role}

    # ---------------- team todos (主管，限本会所) ----------------

    @app.get("/api/sop/todos/team")
    def team_todos(user: User = Depends(auth)):
        if not pt.role_allowed("team_todo_view", user.role):
            raise deny()
        return [{"id": t.id, "title": t.title, "status": t.status}
                for t in store.todos_of_site(user.site_id)]

    # expose per-instance context for tests (client.app.state.store)
    app.state.iam = iam
    app.state.store = store
    return app
