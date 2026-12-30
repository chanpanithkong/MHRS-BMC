from dataclasses import dataclass
from typing import Callable
import uuid

from fastapi import Depends, Header
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db, set_rls_branch_context
from app.core.exceptions import forbidden, unauthorized
from app.core.rbac import DEFAULT_RBAC_MATRIX
from app.core.security import decode_token
from app.models.iam import Permission, Role, RolePermission, User, UserSession

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass
class Principal:
    user: User
    role_code: str
    session_id: uuid.UUID
    active_branch_id: uuid.UUID | None
    permissions: dict[str, dict[str, bool]]

    @property
    def is_hq_admin(self) -> bool:
        return self.role_code == "hq_admin"

    @property
    def effective_branch_id(self) -> uuid.UUID | None:
        """Non-HQ staff are strictly locked to their assigned user.branch_id (BR-BRN-01, SEC-05)."""
        if self.is_hq_admin:
            return self.active_branch_id
        return self.user.branch_id

    def can(self, module: str, action: str) -> bool:
        if self.is_hq_admin:
            return True
        return bool(self.permissions.get(module, {}).get(action, False))


async def _load_role_permissions(db: AsyncSession, role_code: str) -> dict[str, dict[str, bool]]:
    base = {
        mod: dict(flags)
        for mod, flags in DEFAULT_RBAC_MATRIX.get(role_code, {}).items()
    }
    res = await db.execute(
        select(Permission.module_code, Permission.action_code)
        .join(RolePermission, RolePermission.permission_id == Permission.id)
        .join(Role, Role.id == RolePermission.role_id)
        .where(Role.code == role_code)
    )
    rows = res.all()
    if rows:
        db_matrix: dict[str, dict[str, bool]] = {}
        for mod, act in rows:
            db_matrix.setdefault(mod, {})[act] = True
        return db_matrix
    return base


async def get_current_principal(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    x_branch_id: str | None = Header(default=None, alias="X-Branch-Id"),
    db: AsyncSession = Depends(get_db),
) -> Principal:
    if not credentials:
        raise unauthorized("UNAUTHORIZED", "Missing bearer token")

    payload = decode_token(credentials.credentials)
    if not payload or payload.get("type") != "access":
        raise unauthorized("UNAUTHORIZED", "Invalid or expired access token")

    try:
        user_id = uuid.UUID(payload["sub"])
        session_id = uuid.UUID(payload["sid"])
    except (KeyError, ValueError):
        raise unauthorized("UNAUTHORIZED", "Malformed token claims")

    sess = (
        await db.execute(
            select(UserSession).where(
                UserSession.id == session_id,
                UserSession.user_id == user_id,
                UserSession.revoked_at.is_(None),
            )
        )
    ).scalar_one_or_none()
    if not sess:
        raise unauthorized("UNAUTHORIZED", "Session has been revoked")

    user = (
        await db.execute(select(User).where(User.id == user_id, User.is_active.is_(True)))
    ).scalar_one_or_none()
    if not user:
        raise unauthorized("UNAUTHORIZED", "User account inactive or not found")

    role_code = user.role_code
    active_branch: uuid.UUID | None = user.branch_id
    if role_code == "hq_admin":
        if x_branch_id:
            if x_branch_id.upper() == "ALL":
                active_branch = None
            else:
                try:
                    active_branch = uuid.UUID(x_branch_id)
                except ValueError:
                    active_branch = None
        elif sess.active_branch_id:
            active_branch = sess.active_branch_id
        elif payload.get("active_branch_id"):
            try:
                active_branch = uuid.UUID(payload["active_branch_id"])
            except ValueError:
                active_branch = None
    else:
        # Strict branch isolation for non-HQ staff (BR-BRN-01, SEC-05)
        active_branch = user.branch_id

    await set_rls_branch_context(db, str(active_branch) if active_branch else None)
    perms = await _load_role_permissions(db, role_code)

    return Principal(
        user=user,
        role_code=role_code,
        session_id=session_id,
        active_branch_id=active_branch,
        permissions=perms,
    )


def require_permission(module: str, action: str) -> Callable:
    async def _checker(principal: Principal = Depends(get_current_principal)) -> Principal:
        if not principal.can(module, action):
            raise forbidden(
                "FORBIDDEN",
                f"Role '{principal.role_code}' lacks '{module}:{action}' permission",
            )
        return principal

    return _checker
