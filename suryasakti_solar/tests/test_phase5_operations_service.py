import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import nowdate

from suryasakti_solar.suryasakti_solar.doctype.solar_installation.solar_installation import (
	make_commissioning,
	make_handover,
	make_quality_inspection,
)
from suryasakti_solar.suryasakti_solar.doctype.solar_service_visit.solar_service_visit import (
	create_parts_stock_entry,
)
from suryasakti_solar.suryasakti_solar.page.solar_documents.solar_documents import (
	get_documents_and_photos,
)


class IntegrationTestPhase5OperationsService(IntegrationTestCase):
	"""Scenarios D & E: Installation -> QC -> Commissioning -> Handover, Documents, and Service."""

	def _seed_project_and_employee(self, suffix):
		company = "Growgix Technologies"
		customer = frappe.get_doc(
			{
				"doctype": "Customer",
				"customer_name": f"Ops Solar Customer {suffix}",
				"customer_group": frappe.db.get_value("Customer Group", {"is_group": 0}, "name") or "All Customer Groups",
				"territory": frappe.db.get_value("Territory", {"is_group": 0}, "name") or "All Territories",
			}
		).insert()
		project = frappe.get_doc(
			{
				"doctype": "Solar Project",
				"project_name": f"_Test Ops Project {suffix}",
				"company": company,
				"customer": customer.name,
				"system_capacity_kw": 10.0,
			}
		).insert()
		employee = frappe.db.get_value("Employee", {"status": "Active"}, "name") or frappe.get_doc(
			{
				"doctype": "Employee",
				"first_name": "Solar",
				"last_name": f"Tech {suffix}",
				"gender": "Prefer not to say",
				"date_of_birth": "1995-01-01",
				"date_of_joining": "2024-01-01",
				"company": company,
			}
		).insert().name
		return company, customer, project, employee

	def test_scenario_d_and_e_installation_qc_commissioning_handover_and_service(self):
		company, customer, project, employee = self._seed_project_and_employee("01")
		wh = "Main Warehouse - GG"

		# 1. Create Solar Installation -> default 10 checklist items seeded
		inst = frappe.get_doc(
			{
				"doctype": "Solar Installation",
				"project": project.name,
				"team_leader": employee,
				"installation_date": nowdate(),
			}
		).insert()
		self.assertEqual(len(inst.checklist), 10)
		self.assertEqual(inst.completion_percentage, 0.0)

		for row in inst.checklist[:5]:
			row.status = "Completed"
		inst.save()
		self.assertEqual(inst.completion_percentage, 50.0)

		# 2. Commissioning blocked until QC Passed
		com_res = make_commissioning(inst.name)
		com = frappe.get_doc("Solar Commissioning", com_res["commissioning"])
		com.status = "Completed"
		self.assertRaises(frappe.ValidationError, com.save)

		# 3. QC Inspection cannot pass with incomplete checks
		qc_res = make_quality_inspection(inst.name)
		qc = frappe.get_doc("Installation Inspection", qc_res["inspection"])
		qc.inspector = employee
		qc.inspection_result = "Passed"
		self.assertRaises(frappe.ValidationError, qc.save)

		# Complete all 7 mandatory QC checks -> Passed
		qc.reload()
		for f in (
			"electrical_safety_ok",
			"wiring_inspection_ok",
			"panel_alignment_ok",
			"mounting_inspection_ok",
			"inverter_config_ok",
			"earthing_verified_ok",
			"performance_testing_ok",
		):
			qc.set(f, 1)
		qc.inspection_result = "Passed"
		qc.save()

		inst.reload()
		self.assertEqual(inst.stage, "Quality inspection")

		# 4. Commissioning succeeds after QC Passed
		com.reload()
		com.commissioned_by = employee
		com.grid_sync_status = "Synchronized"
		com.status = "Completed"
		com.save()
		inst.reload()
		self.assertEqual(inst.stage, "Commissioning")

		# 5. Customer Handover activates warranty and completes Project stage
		hnd_res = make_handover(inst.name)
		hnd = frappe.get_doc("Solar Handover", hnd_res["handover"])
		hnd.customer_signoff = 1
		hnd.warranty_months = 60
		hnd.status = "Completed"
		hnd.save()

		inst.reload()
		project.reload()
		self.assertEqual(inst.stage, "Customer handover")
		self.assertEqual(project.solar_project_stage, "Completed")
		self.assertTrue(bool(hnd.warranty_end_date))

		# 6. Scenario E: After-Sales Service & Spare Part Stock Issue
		part = frappe.get_doc(
			{
				"doctype": "Item",
				"item_code": "_Test MC4 Connector 01",
				"item_name": "MC4 Connector Pair",
				"item_group": "Connectors",
				"stock_uom": "Nos",
				"gst_hsn_code": "85414012",
				"is_stock_item": 1,
				"default_warehouse": wh,
			}
		).insert()
		frappe.get_doc(
			{
				"doctype": "Stock Entry",
				"stock_entry_type": "Material Receipt",
				"company": company,
				"posting_date": nowdate(),
				"items": [{"item_code": part.name, "qty": 10, "t_warehouse": wh, "basic_rate": 150}],
			}
		).insert().submit()

		issue = frappe.get_doc(
			{
				"doctype": "Issue",
				"subject": "Inverter MC4 Loose Connection",
				"customer": customer.name,
				"solar_project": project.name,
				"solar_installation": inst.name,
				"complaint_category": "Wiring issue",
				"assigned_technician": employee,
			}
		).insert()
		self.assertEqual(issue.warranty_status, "In Warranty")
		self.assertEqual(issue.system_capacity_kw, 10.0)

		visit = frappe.get_doc(
			{
				"doctype": "Solar Service Visit",
				"issue": issue.name,
				"technician": employee,
				"visit_date": nowdate(),
			}
		).insert()

		se_res = create_parts_stock_entry(visit.name, part.name, 2, wh)
		self.assertTrue(frappe.db.exists("Stock Entry", se_res["stock_entry"]))

		visit.reload()
		visit.visit_status = "Completed"
		visit.resolution_notes = "Replaced MC4 connector and tested output."
		visit.rating = 5
		visit.save()

		issue.reload()
		self.assertEqual(issue.service_stage, "Resolved")
		self.assertEqual(issue.status, "Resolved")

		docs = get_documents_and_photos(project=project.name)
		self.assertIn("photos", docs)
		self.assertIn("documents", docs)
