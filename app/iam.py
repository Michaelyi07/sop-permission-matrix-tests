# -*- coding: utf-8 -*-
"""S2-IAM stub — identity, roles and data scope.

The real S2-IAM issues signed tokens and resolves role/site memberships from
the identity service; this stub exposes the same interface shape for testing:
  - User(id, name, role, site_id)
  - auth dependency reading X-User-Id (unknown user -> 401)
Swap point for S2-IAM is documented in README「集成点（S2-IAM 桩）」.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from fastapi import Header, HTTPException

import permission_table as pt


@dataclass
class User:
    id: str
    name: str
    role: str
    site_id: str  # 会所 id; every role is site-scoped (fail-closed, README 口径)


@dataclass
class IAMStore:
    users: dict = field(default_factory=dict)

    def add_user(self, u: User) -> User:
        self.users[u.id] = u
        return u

    def get(self, user_id: str) -> User | None:
        return self.users.get(user_id)


def make_iam() -> IAMStore:
    """Seed the eight order-named roles at 会所 A, plus 会所 B counterparts."""
    store = IAMStore()
    a = "site-A"
    b = "site-B"
    for uid, name, role in [
        ("u-front", "前台甲", "前台"),
        ("u-ops", "运营专员乙", "运营专员"),
        ("u-member", "会员经理丙", "会员经理"),
        ("u-bizopp", "商机经理丁", "商机经理"),
        ("u-bd", "招商顾问戊", "招商顾问"),
        ("u-sup", "运营主管己", "运营主管"),
        ("u-kb", "知识管理员庚", "知识管理员"),
        ("u-mgmt", "管理层辛", "管理层"),
    ]:
        store.add_user(User(id=uid, name=name, role=role, site_id=a))
    # 会所 B counterparts (isolation control cases)
    for uid, name, role in [
        ("u-sup-b", "运营主管B", "运营主管"),
        ("u-ops-b", "运营专员B", "运营专员"),
        ("u-member-b", "会员经理B", "会员经理"),
    ]:
        store.add_user(User(id=uid, name=name, role=role, site_id=b))
    return store


def make_auth(store: IAMStore):
    """FastAPI dependency: resolve the caller from X-User-Id (stub auth)."""

    def auth(x_user_id: str = Header(default="")) -> User:
        user = store.get(x_user_id)
        if user is None:
            raise HTTPException(status_code=401, detail="Unauthorized")
        return user

    return auth


__all__ = ["User", "IAMStore", "make_iam", "make_auth", "pt"]
