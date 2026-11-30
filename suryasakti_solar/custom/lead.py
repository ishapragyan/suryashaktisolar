import frappe
from frappe import _
from frappe.utils import add_days, flt, nowdate


def validate_solar_lead(doc, method=None):
	"""Validate solar numeric bounds and prevent duplicate active leads by mobile/email."""
	for fieldname, label in (
		("estimated_capacity_kw", "Estimated System Capacity (kW)"),
		("monthly_consumption_kwh", "Monthly Electricity Consumption (kWh)"),
		("monthly_electricity_bill", "Monthly Electricity Bill"),
	):
		value = doc.get(fieldname)
		if value is not None and flt(value) < 0:
			frappe.throw(_("{0} cannot be negative.").format(_(label)))

	_check_duplicate_lead_contact(doc)


def _check_duplicate_lead_contact(doc):
	for fieldname, label in (("mobile_no", "Mobile No"), ("email_id", "Email Address")):
		value = (doc.get(fieldname) or "").strip()
		if not value:
			continue
		filters = {
			fieldname: value,
			"status": ["not in", ["Do Not Contact"]],
		}
		if not doc.is_new():
			filters["name"] = ["!=", doc.name]
		duplicate = frappe.db.exists("Lead", filters)
		if duplicate:
			frappe.throw(
				_("A Lead ({0}) with {1} {2} already exists.").format(duplicate, _(label), value)
			)


def create_lead_followup_todo(doc, method=None):
	"""Create an initial follow-up ToDo when a new Lead has a lead_owner assigned."""
	if not doc.lead_owner or doc.flags.in_test_skip_todo:
		return
	if frappe.db.exists("ToDo", {"reference_type": "Lead", "reference_name": doc.name, "status": "Open"}):
		return
	lead_title = doc.company_name or doc.lead_name or doc.name
	frappe.get_doc(
		{
			"doctype": "ToDo",
			"allocated_to": doc.lead_owner,
			"reference_type": "Lead",
			"reference_name": doc.name,
			"date": add_days(nowdate(), 1),
			"description": _("Follow up on solar enquiry for {0}").format(lead_title),
		}
	).insert(ignore_permissions=True)


def get_lead_dashboard_data(data):
	"""Append Solar Site Survey to the Lead Connections tab."""
	transactions = data.setdefault("transactions", [])
	transactions.insert(0, {"label": _("Solar Assessment"), "items": ["Solar Site Survey"]})
	return data
