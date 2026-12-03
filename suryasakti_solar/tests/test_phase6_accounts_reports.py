import frappe
from erpnext.accounts.doctype.payment_entry.payment_entry import get_payment_entry
from erpnext.buying.doctype.purchase_order.purchase_order import make_purchase_invoice, make_purchase_receipt
from erpnext.selling.doctype.sales_order.sales_order import make_delivery_note, make_sales_invoice
from frappe.desk.query_report import run as run_query_report
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, nowdate

from suryasakti_solar.api.project_hub import get_project_hub_data
from suryasakti_solar.setup.defaults import get_company_context


class IntegrationTestPhase6AccountsReports(IntegrationTestCase):
	"""Scenario F (Purchase & Sales financial cycles) and all 6 Suryasakti Script Reports."""

	def test_scenario_f_financial_flows_and_profitability_report(self):
		ctx = get_company_context(create_if_missing=True)
		company = ctx.company
		wh = ctx.warehouse
		supplier = frappe.db.get_value("Supplier", {}, "name") or frappe.get_doc(
			{"doctype": "Supplier", "supplier_name": "_Test Fin Supplier", "supplier_group": ctx.supplier_group}
		).insert().name

		customer = frappe.get_doc(
			{
				"doctype": "Customer",
				"customer_name": "_Test Fin Solar Customer",
				"customer_group": ctx.customer_group,
				"territory": ctx.territory,
			}
		).insert()

		item = frappe.get_doc(
			{
				"doctype": "Item",
				"item_code": "_Test Fin Solar Panel",
				"item_name": "Fin Solar Panel 550W",
				"item_group": "Solar Panels",
				"stock_uom": "Nos",
				"gst_hsn_code": "85414012",
				"is_stock_item": 1,
				"default_warehouse": wh,
			}
		).insert()

		project = frappe.get_doc(
			{
				"doctype": "Solar Project",
				"project_name": "_Test Fin Solar Project",
				"company": company,
				"customer": customer.name,
				"system_capacity_kw": 5.5,
			}
		).insert()

		# 1. Purchase Cycle: PO -> PR -> PI -> Payment Entry (Pay)
		po = frappe.get_doc(
			{
				"doctype": "Purchase Order",
				"supplier": supplier,
				"company": company,
				"solar_project": project.name,
				"transaction_date": nowdate(),
				"schedule_date": add_days(nowdate(), 5),
				"items": [{"item_code": item.name, "qty": 10, "rate": 12000, "warehouse": wh, "solar_project": project.name}],
			}
		).insert()
		po.submit()

		pr = make_purchase_receipt(po.name)
		pr.solar_project = project.name
		pr.insert()
		pr.submit()

		pi = make_purchase_invoice(po.name)
		pi.solar_project = project.name
		pi.insert()
		pi.submit()

		pe_pay = get_payment_entry("Purchase Invoice", pi.name, bank_account=ctx.cash_account)
		pe_pay.reference_no = "PAY-DEMO-01"
		pe_pay.reference_date = nowdate()
		pe_pay.insert()
		pe_pay.submit()
		pi.reload()
		self.assertEqual(pi.outstanding_amount, 0)

		# 2. Sales Cycle: SO -> DN -> SI -> Payment Entry (Receive)
		so = frappe.get_doc(
			{
				"doctype": "Sales Order",
				"customer": customer.name,
				"company": company,
				"solar_project": project.name,
				"transaction_date": nowdate(),
				"delivery_date": add_days(nowdate(), 7),
				"items": [{"item_code": item.name, "qty": 10, "rate": 18000, "warehouse": wh}],
			}
		).insert()
		so.submit()

		dn = make_delivery_note(so.name)
		dn.solar_project = project.name
		dn.insert()
		dn.submit()

		si = make_sales_invoice(so.name)
		si.solar_project = project.name
		si.insert()
		si.submit()

		pe_rec = get_payment_entry("Sales Invoice", si.name, bank_account=ctx.cash_account)
		pe_rec.reference_no = "REC-DEMO-01"
		pe_rec.reference_date = nowdate()
		pe_rec.insert()
		pe_rec.submit()
		si.reload()
		self.assertEqual(si.outstanding_amount, 0)

		# 3. Verify Project Hub Financials & Profitability Report
		hub = get_project_hub_data(project.name)
		self.assertEqual(hub["project"]["invoiced_total"], 180000.0)
		self.assertEqual(hub["project"]["expense_total"], 120000.0)
		self.assertEqual(hub["project"]["outstanding_payments"], 0.0)
		self.assertEqual(len(hub["sales_invoices"]), 1)
		self.assertEqual(len(hub["purchase_invoices"]), 1)

		prof = run_query_report("Solar Project Profitability", {"company": company, "project": project.name})
		project_rows = [r for r in prof["result"] if isinstance(r, dict)]
		self.assertEqual(len(project_rows), 1)
		row = project_rows[0]
		self.assertEqual(row["invoiced_revenue"], 180000.0)
		self.assertEqual(row["billed_purchases"], 120000.0)
		self.assertEqual(row["purchase_cost"], 120000.0)
		self.assertEqual(row["gross_margin"], 60000.0)

	def test_all_six_script_reports_execute_cleanly(self):
		ctx = get_company_context(create_if_missing=True)
		reports = [
			("Solar Lead Pipeline", {}),
			("Solar Project Profitability", {"company": ctx.company}),
			("Solar Material Usage and Shortages", {"company": ctx.company}),
			("Solar E-Way Bill Status", {"company": ctx.company}),
			("Solar Installation Progress", {}),
			("Solar Service and Warranty History", {}),
		]
		for name, fltrs in reports:
			res = run_query_report(name, fltrs)
			self.assertIn("columns", res, f"{name} missing columns")
			self.assertIn("result", res, f"{name} missing result")
