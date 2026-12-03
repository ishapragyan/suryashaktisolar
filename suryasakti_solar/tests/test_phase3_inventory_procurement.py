import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, nowdate

from suryasakti_solar.api.project_hub import get_project_hub_data
from suryasakti_solar.setup.defaults import ensure_sample_customer, get_company_context
from suryasakti_solar.setup.inventory import SOLAR_ITEM_GROUPS, SOLAR_WAREHOUSE_NAMES
from suryasakti_solar.suryasakti_solar.doctype.solar_material_requirement.solar_material_requirement import (
	make_material_issue,
	make_material_request,
	make_purchase_order,
	recalculate_requirements,
)


class IntegrationTestPhase3InventoryProcurement(IntegrationTestCase):
	"""Scenario B: Project -> Material Requirement -> Shortage -> MR / PO -> Receipt -> Issue."""

	def test_solar_item_groups_and_warehouses_exist(self):
		ctx = get_company_context(create_if_missing=True)
		existing_groups = set(
			frappe.get_all("Item Group", filters={"name": ["in", list(SOLAR_ITEM_GROUPS)]}, pluck="name")
		)
		self.assertEqual(existing_groups, set(SOLAR_ITEM_GROUPS))

		for wh_name in SOLAR_WAREHOUSE_NAMES:
			self.assertTrue(frappe.db.exists("Warehouse", f"{wh_name} - {ctx.abbr}"))

	def test_material_requirement_validations(self):
		ctx = get_company_context(create_if_missing=True)
		item = frappe.get_doc(
			{
				"doctype": "Item",
				"item_code": "_Test MRP Val Item",
				"item_name": "Test MRP Val Panel",
				"item_group": "Solar Panels",
				"stock_uom": "Nos",
				"gst_hsn_code": "85414012",
				"is_stock_item": 1,
			}
		).insert()
		cust = ensure_sample_customer(ctx=ctx)
		proj = frappe.get_doc(
			{
				"doctype": "Solar Project",
				"project_name": "_Test MRP Val Project",
				"customer": cust,
				"company": ctx.company,
			}
		).insert()

		dup = frappe.get_doc(
			{
				"doctype": "Solar Material Requirement",
				"project": proj.name,
				"warehouse": ctx.warehouse,
				"items": [
					{"item_code": item.name, "required_qty": 5},
					{"item_code": item.name, "required_qty": 2},
				],
			}
		)
		self.assertRaises(frappe.ValidationError, dup.insert)

		zero_qty = frappe.get_doc(
			{
				"doctype": "Solar Material Requirement",
				"project": proj.name,
				"warehouse": ctx.warehouse,
				"items": [{"item_code": item.name, "required_qty": 0}],
			}
		)
		self.assertRaises(frappe.ValidationError, zero_qty.insert)

	def test_full_mrp_to_po_receipt_and_issue_flow(self):
		ctx = get_company_context(create_if_missing=True)
		company = ctx.company
		wh = ctx.warehouse
		supplier = frappe.db.get_value("Supplier", {}, "name") or frappe.get_doc(
			{
				"doctype": "Supplier",
				"supplier_name": "_Test Solar Supplier",
				"supplier_group": ctx.supplier_group,
			}
		).insert().name

		item = frappe.get_doc(
			{
				"doctype": "Item",
				"item_code": "_Test Solar Inv 5KW",
				"item_name": "Solar Inverter 5kW",
				"item_group": "Solar Inverters",
				"solar_category": "Solar Inverters",
				"stock_uom": "Nos",
				"gst_hsn_code": "85414012",
				"is_stock_item": 1,
				"default_warehouse": wh,
			}
		).insert()

		cust = ensure_sample_customer(ctx=ctx)
		project = frappe.get_doc(
			{
				"doctype": "Solar Project",
				"project_name": "_Test MRP Flow Project",
				"customer": cust,
				"company": company,
			}
		).insert()

		# 1. Create Material Requirement -> 10 unit shortage
		mrp = frappe.get_doc(
			{
				"doctype": "Solar Material Requirement",
				"project": project.name,
				"warehouse": wh,
				"required_by_date": add_days(nowdate(), 7),
				"items": [{"item_code": item.name, "required_qty": 10}],
			}
		).insert()
		self.assertEqual(mrp.status, "Shortage Pending")
		self.assertEqual(mrp.items[0].shortage_qty, 10)

		# 2. Generate Material Request from shortage
		mr_res = make_material_request(mrp.name)
		self.assertTrue(frappe.db.exists("Material Request", mr_res["material_request"]))

		# 3. Generate & Submit Purchase Order -> shortage clears to 0, ordered = 10
		po_res = make_purchase_order(mrp.name, supplier)
		po = frappe.get_doc("Purchase Order", po_res["purchase_order"])
		po.items[0].rate = 45000
		po.save()
		po.submit()

		recalculate_requirements(mrp.name)
		mrp.reload()
		self.assertEqual(mrp.items[0].ordered_qty, 10)
		self.assertEqual(mrp.items[0].shortage_qty, 0)
		self.assertEqual(mrp.status, "Procurement In Progress")

		# 4. Receive Stock via Purchase Receipt -> stock becomes available
		from erpnext.buying.doctype.purchase_order.purchase_order import make_purchase_receipt

		pr = make_purchase_receipt(po.name)
		pr.solar_project = project.name
		pr.insert()
		pr.submit()

		recalculate_requirements(mrp.name)
		mrp.reload()
		self.assertEqual(mrp.items[0].available_qty, 10)
		self.assertEqual(mrp.items[0].ordered_qty, 0)
		self.assertEqual(mrp.status, "Materials Ready")

		# 5. Issue Stock via Stock Entry -> issued = 10, status = Issued
		se_res = make_material_issue(mrp.name)
		se = frappe.get_doc("Stock Entry", se_res["stock_entry"])
		se.submit()

		recalculate_requirements(mrp.name)
		mrp.reload()
		self.assertEqual(mrp.items[0].issued_qty, 10)
		self.assertEqual(mrp.items[0].pending_qty, 0)
		self.assertEqual(mrp.status, "Issued")

		hub = get_project_hub_data(project.name)
		self.assertEqual(len(hub["material_planning"]), 1)
		self.assertEqual(len(hub["purchase_orders"]), 1)
		self.assertEqual(len(hub["purchase_receipts"]), 1)
		self.assertEqual(len(hub["stock_entries"]), 1)
