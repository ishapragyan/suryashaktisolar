import frappe
from frappe import _
from frappe.utils import flt


def validate_solar_issue(doc, method=None):
	"""Validate solar service fields and auto-fill capacity/warranty from Solar Project/Handover."""
	if doc.get("system_capacity_kw") is not None and flt(doc.system_capacity_kw) < 0:
		frappe.throw(_("System Capacity (kW) cannot be negative."))

	solar_project = doc.get("solar_project")
	if solar_project and not doc.get("system_capacity_kw"):
		cap = frappe.db.get_value("Solar Project", solar_project, "system_capacity_kw")
		if cap:
			doc.system_capacity_kw = cap

	if solar_project and not doc.get("warranty_status"):
		handover = frappe.db.get_value(
			"Solar Handover", {"project": solar_project, "status": "Completed"}, "warranty_end_date"
		)
		if handover:
			doc.warranty_status = "In Warranty" if str(handover) >= frappe.utils.nowdate() else "Out of Warranty"

	if doc.get("assigned_technician") and doc.get("service_stage") in (None, "", "New"):
		doc.service_stage = "Assigned"


def get_issue_dashboard_data(data):
	"""Append Solar Service Visit to Issue Connections tab."""
	transactions = data.setdefault("transactions", [])
	transactions.insert(0, {"label": _("Field Service"), "items": ["Solar Service Visit"]})
	return data
