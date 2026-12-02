import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, flt, nowdate


class SolarServiceVisit(Document):
	"""Field service visit linked to an Issue, Project, Customer, and optional Parts Stock Entry."""

	def validate(self):
		"""Sync Customer/Project from Issue and validate customer rating."""
		if not self.issue or not frappe.db.exists("Issue", self.issue):
			frappe.throw(_("A valid Service Request (Issue) is required."))

		issue_data = frappe.db.get_value(
			"Issue", self.issue, ["customer", "solar_project", "solar_installation"], as_dict=True
		)
		if issue_data:
			self.customer = self.customer or issue_data.customer
			self.project = self.project or issue_data.get("solar_project")
			self.installation = self.installation or issue_data.get("solar_installation")

		if self.rating is not None and self.rating != 0 and not (1 <= cint(self.rating) <= 5):
			frappe.throw(_("Customer Rating must be between 1 and 5."))

	def on_update(self):
		"""Sync Issue service_stage and resolution details when visit completes."""
		if not self.issue or not frappe.db.has_column("Issue", "service_stage"):
			return
		stage_map = {
			"Scheduled": "Scheduled",
			"In Progress": "In Progress",
			"Waiting for Parts": "Waiting for Parts",
			"Completed": "Resolved",
		}
		target_stage = stage_map.get(self.visit_status)
		if target_stage:
			updates = {"service_stage": target_stage}
			if self.visit_status == "Completed" and self.resolution_notes:
				updates["resolution_details"] = self.resolution_notes
				updates["status"] = "Resolved"
			frappe.db.set_value("Issue", self.issue, updates)


@frappe.whitelist()
def create_parts_stock_entry(visit_name, item_code, qty, warehouse):
	"""Issue replacement spare parts via standard ERPNext Stock Entry (Material Issue)."""
	visit = frappe.get_doc("Solar Service Visit", visit_name)
	visit.check_permission("write")
	frappe.has_permission("Stock Entry", "create", throw=True)

	if flt(qty) <= 0:
		frappe.throw(_("Quantity must be greater than 0."))

	company = (
		frappe.db.get_value("Solar Project", visit.project, "company") if visit.project else None
	) or frappe.db.get_value("Warehouse", warehouse, "company")

	se = frappe.get_doc(
		{
			"doctype": "Stock Entry",
			"stock_entry_type": "Material Issue",
			"company": company,
			"solar_project": visit.project,
			"posting_date": nowdate(),
			"items": [{"item_code": item_code, "qty": flt(qty), "s_warehouse": warehouse}],
		}
	).insert()
	se.submit()

	visit.stock_entry = se.name
	summary_line = f"{item_code} x {flt(qty)} ({warehouse}) [{se.name}]"
	visit.parts_used_summary = f"{visit.parts_used_summary}\n{summary_line}".strip() if visit.parts_used_summary else summary_line
	visit.save()
	return {"stock_entry": se.name}
