import frappe
from frappe.desk.query_report import run as run_query_report
from frappe.desk.search import search_link
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, nowdate

from suryasakti_solar.api.dashboard import get_executive_dashboard
from suryasakti_solar.api.project_hub import get_project_hub_data
from suryasakti_solar.custom.sales import create_or_link_solar_project
from suryasakti_solar.setup.defaults import ensure_sample_customer, get_company_context
from suryasakti_solar.setup.migrate_solar_projects import migrate_to_solar_projects
from suryasakti_solar.suryasakti_solar.doctype.solar_e_way_bill.solar_e_way_bill import (
	make_solar_eway_bill_from_delivery_note,
)
from suryasakti_solar.suryasakti_solar.page.solar_documents.solar_documents import (
	get_documents_and_photos,
)
from suryasakti_solar.suryasakti_solar.page.solar_logistics.solar_logistics import (
	get_logistics_dashboard,
)


class IntegrationTestSolarProjectIsolation(IntegrationTestCase):
	"""Verify strict bidirectional isolation between standard ERPNext Project and Solar Project."""

	def test_a_erpnext_project_invisible_in_suryasakti(self):
		"""Test A: Ordinary ERPNext Project must not appear in Solar Project lists, APIs, reports, or link searches."""
		ctx = get_company_context(create_if_missing=True)
		customer = ensure_sample_customer(ctx=ctx)
		sp_seed = frappe.get_doc(
			{
				"doctype": "Solar Project",
				"project_name": "_Test Solar Searchable Seed",
				"customer": customer,
				"company": ctx.company,
				"status": "Open",
			}
		).insert()

		dash_before = get_executive_dashboard(ctx.company)
		baseline_active = dash_before["kpis"]["active_projects"]

		erp_proj = frappe.get_doc(
			{
				"doctype": "Project",
				"project_name": "_Test Isolated Ordinary ERPNext Project",
				"company": ctx.company,
				"status": "Open",
			}
		).insert()

		self.assertFalse(frappe.db.exists("Solar Project", erp_proj.name))
		self.assertFalse(frappe.db.exists("Solar Project", {"project_name": erp_proj.project_name}))

		dash_after = get_executive_dashboard(ctx.company)
		self.assertEqual(dash_after["kpis"]["active_projects"], baseline_active)

		prof = run_query_report("Solar Project Profitability", {"company": ctx.company})
		prof_ids = {r.get("project") for r in prof["result"] if isinstance(r, dict)}
		self.assertNotIn(erp_proj.name, prof_ids)

		link_results = search_link("Solar Project", txt=erp_proj.project_name)
		self.assertEqual([r["value"] for r in link_results], [])

		solar_link_hits = search_link("Solar Project", txt=sp_seed.project_name)
		self.assertTrue(any(r["value"].startswith("SOL-PROJ-") for r in solar_link_hits))

	def test_b_solar_project_does_not_create_or_leak_into_erpnext_project(self):
		"""Test B: Creating Solar Project must not create ERPNext Project and must not appear in Project searches."""
		ctx = get_company_context(create_if_missing=True)
		customer = ensure_sample_customer(ctx=ctx)
		erp_count_before = frappe.db.count("Project")

		sp = frappe.get_doc(
			{
				"doctype": "Solar Project",
				"project_name": "_Test App Owned Solar Project Only",
				"customer": customer,
				"company": ctx.company,
				"system_capacity_kw": 12.5,
				"project_location": "Nagpur",
			}
		).insert()

		self.assertTrue(sp.name.startswith("SOL-PROJ-"))
		self.assertEqual(frappe.db.count("Project"), erp_count_before)
		self.assertFalse(frappe.db.exists("Project", sp.name))
		self.assertFalse(frappe.db.exists("Project", {"project_name": sp.project_name}))

		erp_link_results = search_link("Project", txt=sp.project_name)
		self.assertEqual([r["value"] for r in erp_link_results], [])

	def test_c_link_fields_and_workflows_target_solar_project(self):
		"""Test C: Custom DocTypes and standard ERPNext solar_project fields must strictly target Solar Project."""
		for dt in (
			"Solar Site Survey",
			"Solar Material Requirement",
			"Solar Installation",
			"Installation Inspection",
			"Solar Commissioning",
			"Solar Handover",
			"Solar E-Way Bill",
			"Solar Service Visit",
		):
			field = frappe.get_meta(dt).get_field("project")
			self.assertIsNotNone(field, f"{dt} missing project field")
			self.assertEqual(field.options, "Solar Project", f"{dt}.project must link to Solar Project")

		for dt in (
			"Quotation",
			"Sales Order",
			"Purchase Order",
			"Purchase Order Item",
			"Purchase Receipt",
			"Material Request",
			"Material Request Item",
			"Stock Entry",
			"Delivery Note",
			"Sales Invoice",
			"Purchase Invoice",
			"Payment Entry",
			"Task",
			"Issue",
		):
			field = frappe.get_meta(dt).get_field("solar_project")
			self.assertIsNotNone(field, f"{dt} missing solar_project custom field")
			self.assertEqual(field.options, "Solar Project", f"{dt}.solar_project must link to Solar Project")

		ctx = get_company_context(create_if_missing=True)
		customer = ensure_sample_customer(ctx=ctx)
		item_code = frappe.db.get_value("Item", {"is_stock_item": 1}, "name") or frappe.get_doc(
			{
				"doctype": "Item",
				"item_code": "_Test Isolation Panel",
				"item_name": "Test Isolation Panel",
				"item_group": "Solar Panels" if frappe.db.exists("Item Group", "Solar Panels") else "All Item Groups",
				"stock_uom": "Nos",
				"gst_hsn_code": "85414012",
				"is_stock_item": 1,
				"default_warehouse": ctx.warehouse,
			}
		).insert().name
		so = frappe.get_doc(
			{
				"doctype": "Sales Order",
				"customer": customer,
				"company": ctx.company,
				"transaction_date": nowdate(),
				"delivery_date": add_days(nowdate(), 7),
				"items": [{"item_code": item_code, "qty": 1, "rate": 50000}],
			}
		).insert()
		so.submit()

		erp_count_before = frappe.db.count("Project")
		res = create_or_link_solar_project(so.name)
		self.assertTrue(res["created"])
		self.assertTrue(frappe.db.exists("Solar Project", res["project"]))
		self.assertEqual(frappe.db.count("Project"), erp_count_before)
		so.reload()
		self.assertEqual(so.solar_project, res["project"])
		self.assertFalse(so.project)

	def test_d_backend_apis_reject_erpnext_project_and_never_fallback(self):
		"""Test D: Backend APIs, controllers, and reports must reject ERPNext Project and ignore standard .project."""
		ctx = get_company_context(create_if_missing=True)
		company = ctx.company
		wh = ctx.warehouse
		customer = ensure_sample_customer(ctx=ctx)
		item_code = frappe.db.get_value("Item", {"is_stock_item": 1}, "name") or frappe.get_doc(
			{
				"doctype": "Item",
				"item_code": "_Test Isolation Panel D",
				"item_name": "Test Isolation Panel D",
				"item_group": "Solar Panels" if frappe.db.exists("Item Group", "Solar Panels") else "All Item Groups",
				"stock_uom": "Nos",
				"gst_hsn_code": "85414012",
				"is_stock_item": 1,
				"default_warehouse": wh,
			}
		).insert().name

		erp_proj = frappe.get_doc(
			{
				"doctype": "Project",
				"project_name": "_Test Non-Solar ERPNext Parent",
				"company": company,
				"customer": customer,
				"status": "Open",
			}
		).insert()

		self.assertRaises(frappe.DoesNotExistError, get_project_hub_data, erp_proj.name)
		self.assertRaises(frappe.DoesNotExistError, get_documents_and_photos, erp_proj.name)

		bad_inst = frappe.get_doc(
			{
				"doctype": "Solar Installation",
				"project": erp_proj.name,
			}
		)
		self.assertRaises(frappe.ValidationError, bad_inst.insert)

		# ERPNext Delivery Note + Issue linked ONLY via standard .project (solar_project=None)
		frappe.get_doc(
			{
				"doctype": "Stock Entry",
				"stock_entry_type": "Material Receipt",
				"company": company,
				"posting_date": nowdate(),
				"items": [{"item_code": item_code, "qty": 5, "t_warehouse": wh, "basic_rate": 1000}],
			}
		).insert().submit()

		dn = frappe.get_doc(
			{
				"doctype": "Delivery Note",
				"customer": customer,
				"company": company,
				"project": erp_proj.name,
				"posting_date": nowdate(),
				"items": [{"item_code": item_code, "qty": 1, "rate": 2000, "warehouse": wh}],
			}
		).insert()
		dn.submit()

		ewb_res = make_solar_eway_bill_from_delivery_note(dn.name)
		ewb = frappe.get_doc("Solar E-Way Bill", ewb_res["solar_eway_bill"])
		self.assertFalse(ewb.project)

		logistics = get_logistics_dashboard(company)
		pending_dn_names = {d["name"] for d in logistics["pending_delivery_notes"]}
		self.assertNotIn(dn.name, pending_dn_names)

		issue = frappe.get_doc(
			{
				"doctype": "Issue",
				"subject": "_Test Standard ERPNext Project Issue",
				"customer": customer,
				"project": erp_proj.name,
			}
		).insert()
		svc_report = run_query_report("Solar Service and Warranty History", {})
		svc_names = {r.get("name") for r in svc_report["result"] if isinstance(r, dict)}
		self.assertNotIn(issue.name, svc_names)

		emp = frappe.db.get_value("Employee", {"status": "Active"}, "name") or frappe.get_doc(
			{
				"doctype": "Employee",
				"first_name": "Isolation",
				"last_name": "Tech",
				"gender": "Prefer not to say",
				"date_of_birth": "1995-01-01",
				"date_of_joining": "2024-01-01",
				"company": company,
			}
		).insert().name
		visit = frappe.get_doc(
			{
				"doctype": "Solar Service Visit",
				"issue": issue.name,
				"technician": emp,
				"visit_date": nowdate(),
			}
		).insert()
		self.assertFalse(visit.project)

	def test_migration_preserved_legacy_and_idempotent(self):
		"""Verify PROJ-0001..0003 and Growgix preserved when present, and migration dry-run is idempotent."""
		if "growgix_builder_suite" in frappe.get_installed_apps() and frappe.db.exists("Project", "PROJ-0002"):
			self.assertTrue(frappe.db.exists("Project", "PROJ-0001"))
			self.assertTrue(frappe.db.exists("Project", "PROJ-0002"))
			self.assertTrue(frappe.db.exists("Project", "PROJ-0003"))
			self.assertTrue(frappe.db.exists("Unit", "A-101"))
			self.assertTrue(frappe.db.exists("Unit", "A-102"))

			sp1 = frappe.db.get_value("Solar Project", {"legacy_erpnext_project": "PROJ-0002"}, "name")
			sp2 = frappe.db.get_value("Solar Project", {"legacy_erpnext_project": "PROJ-0003"}, "name")
			self.assertTrue(sp1)
			self.assertTrue(sp2)

			self.assertEqual(frappe.db.get_value("Sales Order", "SAL-ORD-2026-00001", "solar_project"), sp1)
			self.assertEqual(frappe.db.get_value("Sales Order", "SAL-ORD-2026-00001", "project"), "PROJ-0002")
			self.assertEqual(frappe.db.get_value("Sales Order", "SAL-ORD-2026-00002", "solar_project"), sp2)
			self.assertEqual(frappe.db.get_value("Sales Order", "SAL-ORD-2026-00002", "project"), "PROJ-0003")

		recheck = migrate_to_solar_projects(dry_run=True)
		self.assertEqual(recheck["summary"]["solar_projects_created"], 0)
		self.assertEqual(recheck["summary"]["custom_solar_records_updated"], 0)
		self.assertEqual(recheck["summary"]["erpnext_transactions_updated"], 0)

	def test_e_erpnext_project_role_cannot_access_solar_projects_and_suryasakti_roles_verified(self):
		"""Section 9: Standard ERPNext Projects Manager must not gain Solar Project access; Suryasakti roles enforced."""
		ctx = get_company_context(create_if_missing=True)
		erp_only_email = "_test_erp_proj_mgr_only@example.com"
		if frappe.db.exists("User", erp_only_email):
			u = frappe.get_doc("User", erp_only_email)
		else:
			u = frappe.get_doc(
				{
					"doctype": "User",
					"email": erp_only_email,
					"first_name": "ERPNext",
					"last_name": "ProjectsOnly",
					"user_type": "System User",
					"send_welcome_email": 0,
				}
			).insert(ignore_permissions=True)
		u.set("roles", [{"role": "Projects Manager"}, {"role": "Projects User"}])
		u.save(ignore_permissions=True)

		sp1 = frappe.db.get_value("Solar Project", {}, "name")
		if not sp1:
			cust = ensure_sample_customer(ctx=ctx)
			sp1 = frappe.get_doc(
				{
					"doctype": "Solar Project",
					"project_name": "_Test Role Isolation Solar Project",
					"customer": cust,
					"company": ctx.company,
				}
			).insert().name
		try:
			frappe.set_user(u.name)
			# Can access standard ERPNext Project, NOT Solar Project
			self.assertTrue(frappe.has_permission("Project", "read", user=u.name))
			self.assertFalse(frappe.has_permission("Solar Project", "read", user=u.name))
			self.assertFalse(frappe.has_permission("Solar Project", "create", user=u.name))
			self.assertRaises(frappe.PermissionError, frappe.get_list, "Solar Project")
			self.assertRaises(frappe.PermissionError, get_project_hub_data, sp1)
			dash = get_executive_dashboard(ctx.company)
			self.assertIsNone(dash["kpis"]["active_projects"])
			self.assertIsNone(dash["kpis"]["projects_under_installation"])
		finally:
			frappe.set_user("Administrator")

		# Verify expected Suryasakti roles have server-side Solar Project permissions configured
		perms = {
			row.role: row
			for row in frappe.get_meta("Solar Project").permissions
		}
		for role in (
			"ERP Administrator",
			"Management",
			"Sales Executive",
			"Sales Manager",
			"Project Manager",
			"Installation Supervisor",
			"Installation Technician",
			"Service Manager",
			"Accounts Manager",
			"Logistics Executive",
		):
			self.assertIn(role, perms, f"Missing Solar Project permission for {role}")
			self.assertEqual(perms[role].read, 1, f"{role} must have read permission on Solar Project")
		self.assertEqual(perms["Project Manager"].create, 1)
		self.assertEqual(perms["Project Manager"].write, 1)
		self.assertEqual(perms["Installation Technician"].create, 0)
		self.assertEqual(perms["Management"].write, 0)

	def test_f_standalone_new_company_context_and_warehouses(self):
		"""Verify Suryasakti Solar setup helpers resolve context and provision solar warehouses dynamically."""
		from suryasakti_solar.setup.inventory import SOLAR_WAREHOUSE_NAMES, ensure_solar_item_groups_and_warehouses

		ctx = get_company_context()
		self.assertTrue(bool(ctx.company))
		self.assertTrue(bool(ctx.abbr))
		self.assertEqual(ctx.warehouse, f"Main Warehouse - {ctx.abbr}")
		self.assertTrue(bool(ctx.cash_account))
		self.assertTrue(bool(ctx.customer_group))
		self.assertTrue(bool(ctx.supplier_group))
		self.assertTrue(bool(ctx.territory))

		returns_wh = f"Returns Warehouse - {ctx.abbr}"
		if frappe.db.exists("Warehouse", returns_wh):
			frappe.delete_doc("Warehouse", returns_wh, ignore_permissions=True)
		self.assertFalse(frappe.db.exists("Warehouse", returns_wh))

		ensure_solar_item_groups_and_warehouses()
		for wh_name in SOLAR_WAREHOUSE_NAMES:
			self.assertTrue(frappe.db.exists("Warehouse", f"{wh_name} - {ctx.abbr}"))

		if "hrms" not in frappe.get_installed_apps() or frappe.get_meta("Company").has_field(
			"default_payroll_payable_account"
		):
			comp = frappe.get_doc(
				{
					"doctype": "Company",
					"company_name": "_Test Standalone Solar Client Ltd",
					"abbr": "TSSC",
					"default_currency": "INR",
					"country": "India",
				}
			).insert(ignore_permissions=True)
			ensure_solar_item_groups_and_warehouses()
			new_ctx = get_company_context(company=comp.name)
			self.assertEqual(new_ctx.warehouse, "Main Warehouse - TSSC")
