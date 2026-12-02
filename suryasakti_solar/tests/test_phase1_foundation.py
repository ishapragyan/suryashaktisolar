import frappe
from frappe.tests import IntegrationTestCase

from suryasakti_solar.api.dashboard import NAVIGATION_SECTIONS, get_executive_dashboard
from suryasakti_solar.api.permissions import has_app_permission, require_suryasakti_access
from suryasakti_solar.setup.roles import SURYASAKTI_ROLES


class IntegrationTestPhase1Foundation(IntegrationTestCase):
	"""Verify Phase 1 roles, permissions, navigation, live dashboard, and coexistence."""

	def test_all_suryasakti_roles_exist(self):
		existing = set(frappe.get_all("Role", filters={"name": ["in", list(SURYASAKTI_ROLES)]}, pluck="name"))
		self.assertEqual(existing, set(SURYASAKTI_ROLES))

	def test_guest_denied_app_and_api_access(self):
		frappe.set_user("Guest")
		try:
			self.assertFalse(has_app_permission("Guest"))
			self.assertRaises(frappe.PermissionError, require_suryasakti_access)
		finally:
			frappe.set_user("Administrator")

	def test_navigation_has_14_sections_and_valid_targets(self):
		self.assertEqual(len(NAVIGATION_SECTIONS), 14)
		for section in NAVIGATION_SECTIONS:
			for item in section.get("items", []):
				if item.get("doctype"):
					self.assertTrue(frappe.db.exists("DocType", item["doctype"]), f"Missing DocType {item['doctype']}")
				if item.get("report"):
					self.assertTrue(frappe.db.exists("Report", item["report"]), f"Missing Report {item['report']}")

	def test_live_dashboard_reflects_real_database_records(self):
		data = get_executive_dashboard(company="Growgix Technologies")
		self.assertEqual(data["company"], "Growgix Technologies")
		self.assertGreaterEqual(data["kpis"]["active_projects"], 1)
		self.assertTrue(frappe.db.exists("Solar Project", {"legacy_erpnext_project": "PROJ-0002"}))

		baseline_projects = data["kpis"]["active_projects"]
		cust = frappe.db.get_value("Customer", {}, "name")
		proj = frappe.get_doc(
			{
				"doctype": "Solar Project",
				"project_name": "_Test Solar Live KPI Project",
				"customer": cust,
				"company": "Growgix Technologies",
				"status": "Open",
			}
		).insert()
		updated = get_executive_dashboard(company="Growgix Technologies")
		self.assertEqual(updated["kpis"]["active_projects"], baseline_projects + 1)
		self.assertEqual(proj.company, "Growgix Technologies")

	def test_growgix_builder_suite_preserved(self):
		self.assertTrue(frappe.db.exists("Workspace", "GrowGix Projects"))
		self.assertTrue(frappe.db.exists("Page", "unit-board"))
		self.assertTrue(frappe.db.exists("Unit", "A-101"))
		self.assertEqual(frappe.db.get_value("Project", "PROJ-0002", "project_name"), "Suryasakti solar")
