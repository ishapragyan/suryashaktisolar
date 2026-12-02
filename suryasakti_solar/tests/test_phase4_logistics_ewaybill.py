import json

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import nowdate

from suryasakti_solar.suryasakti_solar.doctype.solar_e_way_bill.solar_e_way_bill import (
	generate_ewaybill_record,
	has_live_india_compliance_credentials,
	make_solar_eway_bill_from_delivery_note,
	update_ewaybill_lifecycle,
	validate_ewaybill_record,
)
from suryasakti_solar.suryasakti_solar.page.solar_logistics.solar_logistics import (
	get_logistics_dashboard,
)


class IntegrationTestPhase4LogisticsEwayBill(IntegrationTestCase):
	"""Scenario C: Delivery Note -> Solar E-Way Bill validation, Demo Mode restriction, and lifecycle."""

	def _create_delivery_note(self, suffix):
		company = "Growgix Technologies"
		wh = "Main Warehouse - GG"
		item = frappe.get_doc(
			{
				"doctype": "Item",
				"item_code": f"_Test EWB Panel {suffix}",
				"item_name": f"Solar EWB Panel {suffix}",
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
				"customer_name": f"EWB Solar Buyer {suffix}",
				"customer_group": frappe.db.get_value("Customer Group", {"is_group": 0}, "name") or "All Customer Groups",
				"territory": frappe.db.get_value("Territory", {"is_group": 0}, "name") or "All Territories",
			}
		).insert()

		project = frappe.get_doc(
			{
				"doctype": "Solar Project",
				"project_name": f"_Test EWB Project {suffix}",
				"company": company,
				"customer": customer.name,
			}
		).insert()

		# Receive stock first via Stock Entry Material Receipt so DN submission succeeds cleanly
		se = frappe.get_doc(
			{
				"doctype": "Stock Entry",
				"stock_entry_type": "Material Receipt",
				"company": company,
				"posting_date": nowdate(),
				"items": [{"item_code": item.name, "qty": 10, "t_warehouse": wh, "basic_rate": 10000}],
			}
		).insert()
		se.submit()

		dn = frappe.get_doc(
			{
				"doctype": "Delivery Note",
				"customer": customer.name,
				"company": company,
				"solar_project": project.name,
				"posting_date": nowdate(),
				"items": [{"item_code": item.name, "qty": 5, "rate": 15000, "warehouse": wh}],
			}
		).insert()
		dn.submit()
		return dn, project

	def test_live_credentials_not_faked_and_demo_mode_explicit(self):
		live_ready, _reason = has_live_india_compliance_credentials("Growgix Technologies")
		self.assertFalse(live_ready)

		dn, project = self._create_delivery_note("01")
		res = make_solar_eway_bill_from_delivery_note(dn.name)
		self.assertTrue(res["created"])

		# Duplicate active Solar E-Way Bill for same Delivery Note returns existing instead of duplicating
		res2 = make_solar_eway_bill_from_delivery_note(dn.name)
		self.assertFalse(res2["created"])
		self.assertEqual(res["solar_eway_bill"], res2["solar_eway_bill"])

		ewb = frappe.get_doc("Solar E-Way Bill", res["solar_eway_bill"])
		self.assertEqual(ewb.project, project.name)
		self.assertIn("85414012", ewb.hsn_summary or "")

		# Missing vehicle/distance fails validation cleanly
		self.assertRaises(frappe.ValidationError, validate_ewaybill_record, ewb.name)
		ewb.reload()
		self.assertEqual(ewb.status, "Failed")

		# Complete transport details and validate
		ewb.place_of_supply = "27-Maharashtra"
		ewb.vehicle_no = "MH12AB1234"
		ewb.distance_km = 45
		ewb.save()
		validate_ewaybill_record(ewb.name)
		ewb.reload()
		self.assertEqual(ewb.status, "Ready for Generation")

		# Live generation blocked when allow_demo_mode=0
		self.assertRaises(frappe.ValidationError, generate_ewaybill_record, ewb.name, 0)

		# Explicit Demo Mode succeeds and marks simulated clearly
		generate_ewaybill_record(ewb.name, allow_demo_mode=1)
		ewb.reload()
		self.assertEqual(ewb.status, "Generated")
		self.assertEqual(ewb.is_demo_simulated, 1)
		self.assertTrue(ewb.e_waybill_number.startswith("DEMO-EWB-"))
		resp = json.loads(ewb.api_response)
		self.assertTrue(resp["simulated"])
		self.assertFalse(resp["official"])

		# Lifecycle transitions & Logistics dashboard
		update_ewaybill_lifecycle(ewb.name, "in_transit")
		update_ewaybill_lifecycle(ewb.name, "delivered")
		ewb.reload()
		self.assertEqual(ewb.status, "Delivered")

		dash = get_logistics_dashboard("Growgix Technologies")
		self.assertGreaterEqual(dash["counts"]["total"], 1)
		self.assertGreaterEqual(dash["counts"]["Generated"], 1)
