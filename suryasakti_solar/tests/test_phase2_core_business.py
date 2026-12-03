import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, nowdate

from suryasakti_solar.api.project_hub import get_project_hub_data
from suryasakti_solar.custom.sales import create_or_link_solar_project
from suryasakti_solar.setup.defaults import ensure_sample_customer, get_company_context
from suryasakti_solar.suryasakti_solar.doctype.solar_site_survey.solar_site_survey import (
	make_quotation_from_survey,
)


class IntegrationTestPhase2CoreBusiness(IntegrationTestCase):
	"""End-to-end Scenario A: Lead -> Site Survey -> Quotation -> Sales Order -> Project Hub."""

	def _ensure_test_item_and_customer(self, suffix):
		ctx = get_company_context(create_if_missing=True)
		company = ctx.company
		warehouse = ctx.warehouse
		if not frappe.db.exists("Item", f"_Test Solar Panel {suffix}"):
			item = frappe.get_doc(
				{
					"doctype": "Item",
					"item_code": f"_Test Solar Panel {suffix}",
					"item_name": f"Solar Panel 540W {suffix}",
					"item_group": "Solar Panels" if frappe.db.exists("Item Group", "Solar Panels") else "All Item Groups",
					"stock_uom": "Nos",
					"gst_hsn_code": "85414012",
					"is_stock_item": 1,
					"default_warehouse": warehouse,
				}
			).insert()
		else:
			item = frappe.get_doc("Item", f"_Test Solar Panel {suffix}")

		lead = frappe.get_doc(
			{
				"doctype": "Lead",
				"first_name": f"Rohan {suffix}",
				"mobile_no": f"98765432{suffix[-2:].zfill(2)}",
				"email_id": f"rohan.{suffix}@example.com",
				"customer_category": "Residential",
				"solar_requirement": "On-Grid",
				"estimated_capacity_kw": 5.0,
				"site_location": "Pune",
			}
		).insert()

		customer = frappe.get_doc(
			{
				"doctype": "Customer",
				"customer_name": f"Rohan Solar Client {suffix}",
				"customer_group": ctx.customer_group,
				"territory": ctx.territory,
				"lead_name": lead.name,
			}
		).insert()
		return company, item, lead, customer

	def test_duplicate_lead_and_negative_fields_rejected(self):
		self._ensure_test_item_and_customer("11")
		dup_lead = frappe.get_doc(
			{
				"doctype": "Lead",
				"first_name": "Duplicate Mobile",
				"mobile_no": "9876543211",
			}
		)
		self.assertRaises(frappe.ValidationError, dup_lead.insert)

		neg_lead = frappe.get_doc(
			{
				"doctype": "Lead",
				"first_name": "Negative Capacity",
				"mobile_no": "9876543299",
				"estimated_capacity_kw": -3,
			}
		)
		self.assertRaises(frappe.ValidationError, neg_lead.insert)

	def test_end_to_end_lead_to_project_hub_and_idempotency(self):
		company, item, lead, customer = self._ensure_test_item_and_customer("22")

		# 1. Create Site Survey (reuses existing Customer linked to Lead)
		survey = frappe.get_doc(
			{
				"doctype": "Solar Site Survey",
				"lead": lead.name,
				"survey_date": nowdate(),
				"survey_status": "Scheduled",
				"recommended_capacity_kw": 6.0,
				"available_roof_area": 600,
			}
		).insert()
		self.assertEqual(survey.customer, customer.name)

		# Unapproved survey cannot submit Quotation
		q_draft = frappe.get_doc(
			{
				"doctype": "Quotation",
				"quotation_to": "Customer",
				"party_name": customer.name,
				"company": company,
				"transaction_date": nowdate(),
				"valid_till": add_days(nowdate(), 15),
				"solar_site_survey": survey.name,
				"items": [{"item_code": item.name, "qty": 10, "rate": 18000}],
			}
		).insert()
		self.assertRaises(frappe.ValidationError, q_draft.submit)

		# 2. Approve Survey -> Lead stage updates -> Quotation from Survey
		survey.survey_status = "Approved"
		survey.save()
		self.assertEqual(frappe.db.get_value("Lead", lead.name, "solar_stage"), "Survey Completed")

		q_dict = make_quotation_from_survey(survey.name)
		self.assertEqual(q_dict["solar_site_survey"], survey.name)
		self.assertEqual(q_dict["system_capacity_kw"], 6.0)

		q_draft.reload()
		q_draft.submit()

		# 3. Convert Quotation -> Sales Order -> Idempotent Solar Project
		so = frappe.get_doc(
			{
				"doctype": "Sales Order",
				"customer": customer.name,
				"company": company,
				"transaction_date": nowdate(),
				"delivery_date": add_days(nowdate(), 14),
				"items": [
					{
						"item_code": item.name,
						"qty": 10,
						"rate": 18000,
						"prevdoc_docname": q_draft.name,
					}
				],
			}
		).insert()
		self.assertEqual(so.solar_site_survey, survey.name)
		self.assertEqual(so.system_capacity_kw, 6.0)
		so.submit()
		self.assertEqual(frappe.db.get_value("Lead", lead.name, "solar_stage"), "Converted")

		res1 = create_or_link_solar_project(so.name)
		res2 = create_or_link_solar_project(so.name)
		self.assertTrue(res1["created"])
		self.assertFalse(res2["created"])
		self.assertEqual(res1["project"], res2["project"])
		self.assertTrue(frappe.db.exists("Solar Project", res1["project"]))

		hub = get_project_hub_data(res1["project"])
		self.assertEqual(hub["project"]["system_capacity_kw"], 6.0)
		self.assertEqual(len(hub["sales_orders"]), 1)
		self.assertEqual(len(hub["surveys"]), 1)

	def test_existing_migrated_solar_project_hub_loads(self):
		sp_name = frappe.db.get_value("Solar Project", {"legacy_erpnext_project": "PROJ-0002"}, "name")
		if sp_name:
			hub = get_project_hub_data(sp_name)
			self.assertEqual(hub["project"]["name"], sp_name)
			self.assertEqual(hub["project"]["project_name"], "Suryasakti solar")
			return

		ctx = get_company_context(create_if_missing=True)
		cust = ensure_sample_customer(ctx=ctx)
		sp = frappe.get_doc(
			{
				"doctype": "Solar Project",
				"project_name": "_Test Standalone Hub Project",
				"company": ctx.company,
				"customer": cust,
				"system_capacity_kw": 10.0,
			}
		).insert()
		hub = get_project_hub_data(sp.name)
		self.assertEqual(hub["project"]["name"], sp.name)
		self.assertEqual(hub["project"]["project_name"], "_Test Standalone Hub Project")
