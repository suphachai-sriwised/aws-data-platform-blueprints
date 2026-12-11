"""Unit tests for the Data Portal & CMS blueprint."""

import unittest

from data_portal.cms_service import (
    DataPortalCmsService,
    InvalidTransitionError,
    PortalItem,
    UnauthorizedRoleError,
)


class TestDataPortalCms(unittest.TestCase):
    def test_rbac_publish_workflow_and_viewer_visibility(self) -> None:
        svc = DataPortalCmsService()
        svc.create_item(PortalItem("ds-01", "Retail Sales Catalog", "analytics"), actor_role="editor")

        # Viewer cannot see drafts
        self.assertEqual(svc.list_items(actor_role="viewer")["total"], 0)

        # Editor cannot publish
        with self.assertRaises(UnauthorizedRoleError):
            svc.transition_status("ds-01", "published", actor_role="editor")

        # Admin publishes -> viewer can now see it
        svc.transition_status("ds-01", "published", actor_role="admin")
        self.assertEqual(svc.list_items(actor_role="viewer")["total"], 1)
        self.assertEqual(len(svc.audit_log), 2)

    def test_rejects_invalid_state_transition(self) -> None:
        svc = DataPortalCmsService()
        svc.create_item(PortalItem("ds-02", "Inventory Summary", "ops"), actor_role="admin")
        svc.transition_status("ds-02", "published", actor_role="admin")
        with self.assertRaises(InvalidTransitionError):
            svc.transition_status("ds-02", "draft", actor_role="admin")

    def test_blocks_editor_publish_bypass_unknown_role_and_bad_pagination(self) -> None:
        svc = DataPortalCmsService()
        # Editor cannot bypass admin publish by creating directly in published status
        with self.assertRaises(InvalidTransitionError):
            svc.create_item(
                PortalItem("ds-03", "Unapproved Report", "finance", status="published"),
                actor_role="editor",
            )
        # Empty fields rejected
        with self.assertRaises(ValueError):
            svc.create_item(PortalItem("  ", "Title", "cat"), actor_role="editor")
        with self.assertRaises(ValueError):
            svc.create_item(PortalItem("ds-04", "  ", "cat"), actor_role="editor")
        with self.assertRaises(ValueError):
            svc.create_item(PortalItem("ds-04", "Title", ""), actor_role="editor")

        # Unknown role fails closed
        with self.assertRaises(UnauthorizedRoleError):
            svc.list_items(actor_role="guest")

        # Pagination bounds enforced
        with self.assertRaises(ValueError):
            svc.list_items(actor_role="viewer", page=0)
        with self.assertRaises(ValueError):
            svc.list_items(actor_role="viewer", page_size=0)
        with self.assertRaises(ValueError):
            svc.list_items(actor_role="viewer", page_size=101)

    def test_in_place_mutation_isolation_and_readonly_audit_log(self) -> None:
        svc = DataPortalCmsService()
        draft = PortalItem("ds-05", "Sensitive Draft", "finance")
        returned = svc.create_item(draft, actor_role="editor")

        # Mutating caller's original or returned item must not publish internal state
        draft.status = "published"
        returned.status = "published"
        self.assertEqual(svc.list_items(actor_role="viewer")["total"], 0)

        # Mutating items returned by list_items must not affect internal store
        editor_items = svc.list_items(actor_role="editor")["items"]
        assert isinstance(editor_items, list)
        editor_items[0].status = "published"
        self.assertEqual(svc.list_items(actor_role="viewer")["total"], 0)

        # Audit log is read-only and entries are defensively copied
        log = svc.audit_log
        self.assertIsInstance(log, tuple)
        log[0]["action"] = "tampered"
        self.assertEqual(svc.audit_log[0]["action"], "create")


if __name__ == "__main__":
    unittest.main()
