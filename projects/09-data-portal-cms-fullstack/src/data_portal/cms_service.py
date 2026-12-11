"""RBAC-protected Data Portal & CMS catalog service with publish lifecycle."""

from __future__ import annotations

from dataclasses import dataclass, field


class UnauthorizedRoleError(PermissionError):
    """Raised when a user's role is not allowed to perform an operation."""


class InvalidTransitionError(ValueError):
    """Raised on an invalid content lifecycle state transition."""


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
        self.audit_log: list[dict[str, str]] = []

    def create_item(self, item: PortalItem, actor_role: str) -> PortalItem:
        if actor_role not in {"editor", "admin"}:
            raise UnauthorizedRoleError(f"Role '{actor_role}' cannot create portal items.")
        if item.item_id in self._items:
            raise ValueError(f"Duplicate item_id '{item.item_id}'.")
        self._items[item.item_id] = item
        self.audit_log.append({"action": "create", "item_id": item.item_id, "role": actor_role})
        return item

    def transition_status(self, item_id: str, new_status: str, actor_role: str) -> PortalItem:
        if actor_role != "admin":
            raise UnauthorizedRoleError("Only 'admin' can publish or archive items.")
        item = self._items.get(item_id)
        if item is None:
            raise KeyError(f"Item '{item_id}' not found.")
        if new_status not in _VALID_TRANSITIONS.get(item.status, set()):
            raise InvalidTransitionError(f"Cannot transition from '{item.status}' to '{new_status}'.")
        item.status = new_status
        self.audit_log.append({"action": f"status:{new_status}", "item_id": item_id, "role": actor_role})
        return item

    def list_items(
        self,
        actor_role: str,
        query: str = "",
        page: int = 1,
        page_size: int = 10,
    ) -> dict[str, object]:
        needle = query.strip().lower()
        visible = [
            it
            for it in self._items.values()
            if (actor_role in {"editor", "admin"} or it.status == "published")
            and (not needle or needle in it.title.lower() or needle in it.category.lower())
        ]
        visible.sort(key=lambda x: x.item_id)
        start = max(page - 1, 0) * page_size
        return {
            "total": len(visible),
            "page": page,
            "page_size": page_size,
            "items": visible[start : start + page_size],
        }
