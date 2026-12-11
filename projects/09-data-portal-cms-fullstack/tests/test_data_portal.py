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


if __name__ == "__main__":
    unittest.main()
