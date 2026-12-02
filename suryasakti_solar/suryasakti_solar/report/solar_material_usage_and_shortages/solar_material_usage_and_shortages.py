import frappe
from frappe import _
from frappe.utils import flt


def execute(filters=None):
	filters = frappe._dict(filters or {})
	columns = [
		{"fieldname": "requirement", "label": _("Material Plan"), "fieldtype": "Link", "options": "Solar Material Requirement", "width": 140},
		{"fieldname": "project", "label": _("Solar Project"), "fieldtype": "Link", "options": "Solar Project", "width": 140},
		{"fieldname": "item_code", "label": _("Item"), "fieldtype": "Link", "options": "Item", "width": 140},
		{"fieldname": "item_name", "label": _("Item Name"), "fieldtype": "Data", "width": 160},
		{"fieldname": "required_qty", "label": _("Required"), "fieldtype": "Float", "width": 90},
		{"fieldname": "available_qty", "label": _("Available"), "fieldtype": "Float", "width": 90},
		{"fieldname": "reserved_qty", "label": _("Reserved"), "fieldtype": "Float", "width": 90},
		{"fieldname": "ordered_qty", "label": _("Ordered"), "fieldtype": "Float", "width": 90},
		{"fieldname": "issued_qty", "label": _("Issued"), "fieldtype": "Float", "width": 90},
		{"fieldname": "pending_qty", "label": _("Pending"), "fieldtype": "Float", "width": 90},
		{"fieldname": "shortage_qty", "label": _("Shortage"), "fieldtype": "Float", "width": 95},
		{"fieldname": "procurement_status", "label": _("Status"), "fieldtype": "Data", "width": 130},
	]

	mrp_filters = {}
	if filters.get("company"):
		mrp_filters["company"] = filters.company
	if filters.get("project"):
		mrp_filters["project"] = filters.project
	if filters.get("status"):
		mrp_filters["status"] = filters.status

	mrps = frappe.get_list("Solar Material Requirement", filters=mrp_filters, fields=["name", "project"], limit_page_length=0)
	if not mrps:
		return columns, []

	proj_map = {m.name: m.project for m in mrps}
	rows = frappe.get_all(
		"Solar Material Requirement Item",
		filters={"parent": ["in", list(proj_map.keys())]},
		fields=[
			"parent",
			"item_code",
			"item_name",
			"required_qty",
			"available_qty",
			"reserved_qty",
			"ordered_qty",
			"issued_qty",
			"pending_qty",
			"shortage_qty",
			"procurement_status",
		],
		order_by="parent desc, idx asc",
	)

	data = [
		{
			"requirement": r.parent,
			"project": proj_map.get(r.parent),
			"item_code": r.item_code,
			"item_name": r.item_name,
			"required_qty": flt(r.required_qty),
			"available_qty": flt(r.available_qty),
			"reserved_qty": flt(r.reserved_qty),
			"ordered_qty": flt(r.ordered_qty),
			"issued_qty": flt(r.issued_qty),
			"pending_qty": flt(r.pending_qty),
			"shortage_qty": flt(r.shortage_qty),
			"procurement_status": r.procurement_status,
		}
		for r in rows
	]
	return columns, data
