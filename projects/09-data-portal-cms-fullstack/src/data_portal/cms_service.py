"""RBAC-protected Data Portal & CMS catalog service with publish lifecycle."""

from __future__ import annotations

from dataclasses import dataclass, field, replace


class UnauthorizedRoleError(PermissionError):
    """Raised when a user's role is not allowed to perform an operation."""


class InvalidTransitionError(ValueError):
    """Raised on an invalid content lifecycle state transition."""


_VALID_ROLES: frozenset[str] = frozenset({"viewer", "editor", "admin"})
_VALID_TRANSITIONS: dict[str, set[str]] = {
    "draft": {"published", "archived"},
    "published": {"archived"},
    "archived": {"draft"},
}


@dataclass
class PortalItem:
    item_id: str
    title: str
    category: str
    status: str = "draft"
    tags: tuple[str, ...] = field(default_factory=tuple)


class DataPortalCmsService:
    """In-memory clean-room service demonstrating RBAC, publish workflow, and pagination."""

    def __init__(self) -> None:
        self._items: dict[str, PortalItem] = {}
        self._audit_log: list[dict[str, str]] = []

    @property
    def audit_log(self) -> tuple[dict[str, str], ...]:
        """Return a read-only defensive snapshot of the audit log."""
        return tuple(dict(entry) for entry in self._audit_log)

    def create_item(self, item: PortalItem, actor_role: str) -> PortalItem:
        if actor_role not in {"editor", "admin"}:
            raise UnauthorizedRoleError(f"Role '{actor_role}' cannot create portal items.")
        if item.status != "draft":
            raise InvalidTransitionError("New portal items must start in 'draft' status.")
        if not isinstance(item.item_id, str) or not item.item_id.strip():
            raise ValueError("item_id must be a non-empty string.")
        if not isinstance(item.title, str) or not item.title.strip():
            raise ValueError("title must be a non-empty string.")
        if not isinstance(item.category, str) or not item.category.strip():
            raise ValueError("category must be a non-empty string.")
        if item.item_id in self._items:
            raise ValueError(f"Duplicate item_id '{item.item_id}'.")

        stored = replace(item, tags=tuple(item.tags))
        self._items[stored.item_id] = stored
        self._audit_log.append({"action": "create", "item_id": stored.item_id, "role": actor_role})
        return replace(stored)

    def transition_status(self, item_id: str, new_status: str, actor_role: str) -> PortalItem:
        if actor_role != "admin":
            raise UnauthorizedRoleError("Only 'admin' can publish or archive items.")
        item = self._items.get(item_id)
        if item is None:
            raise KeyError(f"Item '{item_id}' not found.")
        if new_status not in _VALID_TRANSITIONS.get(item.status, set()):
            raise InvalidTransitionError(f"Cannot transition from '{item.status}' to '{new_status}'.")
        item.status = new_status
        self._audit_log.append({"action": f"status:{new_status}", "item_id": item_id, "role": actor_role})
        return replace(item)

    def list_items(
        self,
        actor_role: str,
        query: str = "",
        page: int = 1,
        page_size: int = 10,
    ) -> dict[str, object]:
        if actor_role not in _VALID_ROLES:
            raise UnauthorizedRoleError(f"Unknown or unauthorized role '{actor_role}'.")
        if isinstance(page, bool) or not isinstance(page, int) or page < 1:
            raise ValueError(f"page must be an integer >= 1, got {page!r}")
        if isinstance(page_size, bool) or not isinstance(page_size, int) or not (1 <= page_size <= 100):
            raise ValueError(f"page_size must be an integer between 1 and 100, got {page_size!r}")

        needle = query.strip().lower()
        visible = [
            replace(it)
            for it in self._items.values()
            if (actor_role in {"editor", "admin"} or it.status == "published")
            and (not needle or needle in it.title.lower() or needle in it.category.lower())
        ]
        visible.sort(key=lambda x: x.item_id)
        start = (page - 1) * page_size
        return {
            "total": len(visible),
            "page": page,
            "page_size": page_size,
            "items": visible[start : start + page_size],
        }
