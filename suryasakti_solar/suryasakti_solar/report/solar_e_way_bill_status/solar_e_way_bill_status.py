import frappe
from frappe import _


def execute(filters=None):
	filters = frappe._dict(filters or {})
	columns = [
		{"fieldname": "name", "label": _("EWB Record"), "fieldtype": "Link", "options": "Solar E-Way Bill", "width": 140},
		{"fieldname": "project", "label": _("Solar Project"), "fieldtype": "Link", "options": "Solar Project", "width": 140},
		{"fieldname": "party_name", "label": _("Party"), "fieldtype": "Data", "width": 160},
		{"fieldname": "delivery_note", "label": _("Delivery Note"), "fieldtype": "Link", "options": "Delivery Note", "width": 140},
		{"fieldname": "e_waybill_number", "label": _("E-Way Bill No."), "fieldtype": "Data", "width": 160},
		{"fieldname": "is_demo_simulated", "label": _("Demo Simulated"), "fieldtype": "Check", "width": 100},
		{"fieldname": "transaction_value", "label": _("Value"), "fieldtype": "Currency", "width": 120},
		{"fieldname": "mode_of_transport", "label": _("Mode"), "fieldtype": "Data", "width": 90},
		{"fieldname": "vehicle_no", "label": _("Vehicle No."), "fieldtype": "Data", "width": 110},
		{"fieldname": "distance_km", "label": _("Distance (km)"), "fieldtype": "Int", "width": 100},
		{"fieldname": "valid_upto", "label": _("Valid Upto"), "fieldtype": "Datetime", "width": 145},
		{"fieldname": "status", "label": _("Status"), "fieldtype": "Data", "width": 130},
	]

	query_filters = {}
	if filters.get("company"):
		query_filters["company"] = filters.company
	if filters.get("project"):
		query_filters["project"] = filters.project
	if filters.get("status"):
		query_filters["status"] = filters.status
	if filters.get("demo_only"):
		query_filters["is_demo_simulated"] = 1

	data = frappe.get_list(
		"Solar E-Way Bill",
		filters=query_filters,
		fields=[c["fieldname"] for c in columns],
		order_by="modified desc",
		limit_page_length=0,
	)
	return columns, data
