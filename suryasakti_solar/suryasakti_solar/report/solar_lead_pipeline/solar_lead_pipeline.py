import frappe
from frappe import _


def execute(filters=None):
	filters = frappe._dict(filters or {})
	columns = [
		{"fieldname": "name", "label": _("Lead ID"), "fieldtype": "Link", "options": "Lead", "width": 150},
		{"fieldname": "lead_name", "label": _("Contact Person"), "fieldtype": "Data", "width": 160},
		{"fieldname": "company_name", "label": _("Customer / Company"), "fieldtype": "Data", "width": 160},
		{"fieldname": "solar_stage", "label": _("Solar Stage"), "fieldtype": "Data", "width": 140},
		{"fieldname": "customer_category", "label": _("Category"), "fieldtype": "Data", "width": 110},
		{"fieldname": "solar_requirement", "label": _("Requirement"), "fieldtype": "Data", "width": 110},
		{"fieldname": "estimated_capacity_kw", "label": _("Capacity (kW)"), "fieldtype": "Float", "width": 110},
		{"fieldname": "lead_priority", "label": _("Priority"), "fieldtype": "Data", "width": 90},
		{"fieldname": "utm_source", "label": _("Source"), "fieldtype": "Data", "width": 120},
		{"fieldname": "expected_closing_date", "label": _("Expected Close"), "fieldtype": "Date", "width": 110},
		{"fieldname": "lead_owner", "label": _("Owner"), "fieldtype": "Link", "options": "User", "width": 140},
	]

	query_filters = {}
	if filters.get("solar_stage"):
		query_filters["solar_stage"] = filters.solar_stage
	if filters.get("customer_category"):
		query_filters["customer_category"] = filters.customer_category
	if filters.get("from_date") and filters.get("to_date"):
		query_filters["creation"] = ["between", [filters.from_date, f"{filters.to_date} 23:59:59"]]

	data = frappe.get_list(
		"Lead",
		filters=query_filters,
		fields=[c["fieldname"] for c in columns],
		order_by="modified desc",
		limit_page_length=0,
	)

	stage_counts = {}
	for row in data:
		key = row.get("solar_stage") or "Unassigned"
		stage_counts[key] = stage_counts.get(key, 0) + 1

	chart = {
		"data": {
			"labels": list(stage_counts.keys()),
			"datasets": [{"name": _("Leads"), "values": list(stage_counts.values())}],
		},
		"type": "bar",
		"colors": ["#15803d"],
	}
	return columns, data, None, chart
