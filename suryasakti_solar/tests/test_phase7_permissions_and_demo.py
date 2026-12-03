import frappe
from frappe.desk.query_report import run as run_query_report
from frappe.tests import IntegrationTestCase
from frappe.utils import nowdate

from suryasakti_solar.api.dashboard import get_executive_dashboard
from suryasakti_solar.api.permissions import has_app_permission
from suryasakti_solar.api.project_hub import get_project_hub_data
from suryasakti_solar.setup.defaults import get_company_context
from suryasakti_solar.setup.demo_data import seed_demo_data
from suryasakti_solar.suryasakti_solar.doctype.solar_e_way_bill.solar_e_way_bill import (
	generate_ewaybill_record,
	make_solar_eway_bill_from_delivery_note,
	validate_ewaybill_record,
)
from suryasakti_solar.suryasakti_solar.page.solar_documents.solar_documents import (
	get_documents_and_photos,
)
from suryasakti_solar.suryasakti_solar.page.solar_logistics.solar_logistics import (
	get_logistics_dashboard,
)


class IntegrationTestPhase7PermissionsAndDemo(IntegrationTestCase):
	"""Phase 7: Server-side role enforcement, idempotent demo seeding, and end-to-end demo queries."""

	def _ensure_test_user(self, email, first_name, roles):
		if frappe.db.exists("User", email):
			user = frappe.get_doc("User", email)
		else:
			user = frappe.get_doc(
				{
					"doctype": "User",
					"email": email,
					"first_name": first_name,
					"user_type": "System User",
					"send_welcome_email": 0,
				}
			)
			user.insert(ignore_permissions=True)
		user.set("roles", [{"role": r} for r in roles])
		user.save(ignore_permissions=True)
		return user.name

	def _create_sample_ewb(self):
		ctx = get_company_context(create_if_missing=True)
		company = ctx.company
		wh = ctx.warehouse
		item = frappe.get_doc(
			{
				"doctype": "Item",
				"item_code": "_Test P7 Perm Panel",
				"item_name": "P7 Perm Solar Panel",
				"item_group": "Solar Panels",
				"stock_uom": "Nos",
				"gst_hsn_code": "85414012",
				"is_stock_item": 1,
				"default_warehouse": wh,
			}
		).insert()

		customer = frappe.get_doc(
			{
				"doctype": "Customer",
				"customer_name": "_Test P7 Perm Buyer",
				"customer_group": ctx.customer_group,
				"territory": ctx.territory,
			}
		).insert()

		se = frappe.get_doc(
			{
				"doctype": "Stock Entry",
				"stock_entry_type": "Material Receipt",
				"company": company,
				"posting_date": nowdate(),
				"items": [{"item_code": item.name, "qty": 5, "t_warehouse": wh, "basic_rate": 10000}],
			}
		).insert()
		se.submit()

		dn = frappe.get_doc(
			{
				"doctype": "Delivery Note",
				"customer": customer.name,
				"company": company,
				"posting_date": nowdate(),
				"items": [{"item_code": item.name, "qty": 2, "rate": 15000, "warehouse": wh}],
			}
		).insert()
		dn.submit()

		ewb_name = make_solar_eway_bill_from_delivery_note(dn.name)["solar_eway_bill"]
		frappe.db.set_value(
			"Solar E-Way Bill",
			ewb_name,
			{
				"place_of_supply": "27-Maharashtra",
				"transporter_name": "P7 Test Logistics",
				"vehicle_no": "MH12PQ4321",
				"distance_km": 95,
			},
		)
		return ewb_name

	def test_role_enforcement_and_dashboard_visibility(self):
		ewb_name = self._create_sample_ewb()
		tech_user = self._ensure_test_user(
			"_test_p7_tech@suryasakti.example",
			"Tech",
			["Installation Technician"],
		)
		logistics_user = self._ensure_test_user(
			"_test_p7_logistics@suryasakti.example",
			"Logistics",
			["Logistics Executive"],
		)

		try:
			frappe.set_user(tech_user)
			self.assertTrue(has_app_permission(tech_user))
			# Installation Technician cannot run admin demo seeder or generate E-Way Bills
			self.assertRaises(frappe.PermissionError, seed_demo_data)
			self.assertRaises(frappe.PermissionError, generate_ewaybill_record, ewb_name, 1)

			# Restricted sales/finance KPIs are withheld from users without DocType read rights
			ctx = get_company_context(create_if_missing=True)
			dash = get_executive_dashboard(company=ctx.company)
			self.assertIsNone(dash["kpis"]["revenue_total"])
			self.assertIsNone(dash["kpis"]["outstanding_payments"])
			self.assertIsNone(dash["kpis"]["confirmed_sales_count"])

			# Logistics Executive is authorized to validate and generate Demo Mode E-Way Bills
			frappe.set_user(logistics_user)
			val_res = validate_ewaybill_record(ewb_name)
			self.assertEqual(val_res["status"], "Ready for Generation")
			gen_res = generate_ewaybill_record(ewb_name, allow_demo_mode=1)
			self.assertEqual(gen_res["status"], "Generated")
			self.assertEqual(gen_res["is_demo_simulated"], 1)
			self.assertTrue((gen_res["e_waybill_number"] or "").startswith("DEMO-EWB-"))
		finally:
			frappe.set_user("Administrator")

	def test_seed_demo_data_idempotent_and_populates_modules(self):
		res1 = seed_demo_data()
		self.assertEqual(res1["status"], "ok")
		self.assertTrue(frappe.db.exists("Solar Project", res1["project"]))

		vikram_sp = res1["project"]
		apex_project = frappe.db.get_value("Solar Project", {"project_name": "DEMO - Apex Cold Storage 25kW"}, "name")
		self.assertTrue(apex_project)

		all_doctypes = [
			"Lead",
			"Solar Site Survey",
			"Sales Order",
			"Solar Material Requirement",
			"Solar E-Way Bill",
			"Solar Installation",
			"Installation Inspection",
			"Solar Commissioning",
			"Solar Handover",
			"Issue",
			"Solar Service Visit",
		]
		counts_after_first = {dt: frappe.db.count(dt) for dt in all_doctypes}
		for dt in ("Solar Site Survey", "Solar Material Requirement", "Solar E-Way Bill", "Solar Installation"):
			self.assertGreaterEqual(
				frappe.db.count(dt, {"project": vikram_sp}),
				1,
				f"Expected at least 1 {dt} for {vikram_sp}",
			)
		for dt in ("Sales Order", "Issue"):
			self.assertGreaterEqual(
				frappe.db.count(dt, {"solar_project": vikram_sp}),
				1,
				f"Expected at least 1 {dt} for {vikram_sp}",
			)
		for dt in ("Installation Inspection", "Solar Commissioning", "Solar Handover"):
			self.assertGreaterEqual(
				frappe.db.count(dt, {"project": apex_project}),
				1,
				f"Expected at least 1 {dt} for {apex_project}",
			)
		self.assertGreaterEqual(frappe.db.count("Solar Service Visit"), 1)

		# Second run must not duplicate seeded records
		res2 = seed_demo_data()
		self.assertEqual(res2["status"], "ok")
		counts_after_second = {dt: frappe.db.count(dt) for dt in all_doctypes}
		self.assertEqual(counts_after_first, counts_after_second)

		# Guardrails: preserve existing Growgix data when present, and ensure no fake Company GSTIN
		ctx = get_company_context(create_if_missing=True)
		if "growgix_builder_suite" in frappe.get_installed_apps() and frappe.db.exists("Project", "PROJ-0002"):
			self.assertEqual(frappe.db.get_value("Project", "PROJ-0002", "project_name"), "Suryasakti solar")
			self.assertTrue(frappe.db.exists("Unit", "A-101"))
			self.assertTrue(frappe.db.exists("Unit", "A-102"))
		self.assertFalse(frappe.db.get_value("Company", ctx.company, "gstin"))

		# Live dashboards, Project Hub, Logistics, Documents, and all 6 Script Reports return seeded data
		dash = get_executive_dashboard(ctx.company)
		self.assertGreaterEqual(dash["kpis"]["active_projects"], 1)
		self.assertGreater(dash["kpis"]["revenue_total"] or 0, 0)

		hub = get_project_hub_data(vikram_sp)
		self.assertEqual(hub["project"]["name"], vikram_sp)
		self.assertGreater(hub["project"]["invoiced_total"], 0)
		self.assertGreater(hub["project"]["expense_total"], 0)
		self.assertGreaterEqual(len(hub["sales_orders"]), 1)
		self.assertGreaterEqual(len(hub["solar_eway_bills"]), 1)
		self.assertGreaterEqual(len(hub["installations"]), 1)

		logistics = get_logistics_dashboard(ctx.company)
		self.assertGreaterEqual(len(logistics["eway_bills"]), 1)

		docs = get_documents_and_photos(vikram_sp)
		self.assertIn("photos", docs)
		self.assertIn("documents", docs)

		reports = [
			("Solar Lead Pipeline", {}),
			("Solar Project Profitability", {"company": ctx.company}),
			("Solar Material Usage and Shortages", {"company": ctx.company}),
			("Solar E-Way Bill Status", {"company": ctx.company}),
			("Solar Installation Progress", {}),
			("Solar Service and Warranty History", {}),
		]
		for report_name, fltrs in reports:
			out = run_query_report(report_name, fltrs)
			rows = [r for r in out.get("result", []) if isinstance(r, (dict, list))]
			self.assertGreaterEqual(len(rows), 1, f"Expected non-empty rows for {report_name}")
