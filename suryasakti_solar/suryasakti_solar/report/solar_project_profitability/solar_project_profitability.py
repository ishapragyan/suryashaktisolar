import frappe
from frappe import _
from frappe.utils import flt


def execute(filters=None):
	filters = frappe._dict(filters or {})
	columns = [
		{"fieldname": "project", "label": _("Solar Project"), "fieldtype": "Link", "options": "Solar Project", "width": 140},
		{"fieldname": "project_name", "label": _("Project Name"), "fieldtype": "Data", "width": 180},
		{"fieldname": "customer", "label": _("Customer"), "fieldtype": "Link", "options": "Customer", "width": 150},
		{"fieldname": "solar_project_stage", "label": _("Stage"), "fieldtype": "Data", "width": 140},
		{"fieldname": "system_capacity_kw", "label": _("Capacity (kW)"), "fieldtype": "Float", "width": 100},
		{"fieldname": "contract_value", "label": _("Contract Value"), "fieldtype": "Currency", "width": 130},
		{"fieldname": "invoiced_revenue", "label": _("Invoiced Revenue"), "fieldtype": "Currency", "width": 130},
		{"fieldname": "received_amount", "label": _("Received"), "fieldtype": "Currency", "width": 120},
		{"fieldname": "outstanding_receivable", "label": _("Outstanding"), "fieldtype": "Currency", "width": 120},
		{"fieldname": "billed_purchases", "label": _("Purchase Invoices"), "fieldtype": "Currency", "width": 130},
		{"fieldname": "purchase_cost", "label": _("Purchase Cost"), "fieldtype": "Currency", "width": 120},
		{"fieldname": "material_cost", "label": _("Material Consumed"), "fieldtype": "Currency", "width": 130},
		{"fieldname": "gross_margin", "label": _("Gross Margin"), "fieldtype": "Currency", "width": 130},
		{"fieldname": "margin_pct", "label": _("Margin %"), "fieldtype": "Percent", "width": 95},
	]

	proj_filters = {}
	if filters.get("company"):
		proj_filters["company"] = filters.company
	if filters.get("project"):
		proj_filters["name"] = filters.project
	if filters.get("status"):
		proj_filters["status"] = filters.status
	if filters.get("solar_project_stage"):
		proj_filters["solar_project_stage"] = filters.solar_project_stage

	projects = frappe.get_list(
		"Solar Project",
		filters=proj_filters,
		fields=[
			"name",
			"project_name",
			"customer",
			"solar_project_stage",
			"system_capacity_kw",
			"estimated_costing",
		],
		order_by="modified desc",
		limit_page_length=0,
	)

	proj_names = [p.name for p in projects]
	so_map = {}
	si_map = {}
	pi_map = {}
	se_map = {}
	if proj_names:
		for so in frappe.get_list(
			"Sales Order",
			filters={"solar_project": ["in", proj_names], "docstatus": 1},
			fields=["solar_project", "base_grand_total"],
			limit_page_length=0,
		):
			so_map[so.solar_project] = so_map.get(so.solar_project, 0.0) + flt(so.base_grand_total)

		for si in frappe.get_list(
			"Sales Invoice",
			filters={"solar_project": ["in", proj_names], "docstatus": 1},
			fields=["solar_project", "base_grand_total", "outstanding_amount"],
			limit_page_length=0,
		):
			entry = si_map.setdefault(si.solar_project, {"invoiced": 0.0, "outstanding": 0.0})
			entry["invoiced"] += flt(si.base_grand_total)
			entry["outstanding"] += flt(si.outstanding_amount)

		for pi in frappe.get_list(
			"Purchase Invoice",
			filters={"solar_project": ["in", proj_names], "docstatus": 1},
			fields=["solar_project", "base_grand_total"],
			limit_page_length=0,
		):
			pi_map[pi.solar_project] = pi_map.get(pi.solar_project, 0.0) + flt(pi.base_grand_total)

		for se in frappe.get_list(
			"Stock Entry",
			filters={
				"solar_project": ["in", proj_names],
				"docstatus": 1,
				"purpose": ["in", ["Material Issue", "Material Transfer"]],
			},
			fields=["solar_project", "total_outgoing_value"],
			limit_page_length=0,
		):
			se_map[se.solar_project] = se_map.get(se.solar_project, 0.0) + flt(se.total_outgoing_value)

	data = []
	for p in projects:
		si_info = si_map.get(p.name, {})
		invoiced = flt(si_info.get("invoiced"))
		outstanding = flt(si_info.get("outstanding"))
		received = max(0.0, invoiced - outstanding)
		billed_purchases = flt(pi_map.get(p.name))
		purchase_cost = billed_purchases
		material_cost = flt(se_map.get(p.name))
		contract_val = flt(so_map.get(p.name)) or flt(p.estimated_costing)
		margin = invoiced - purchase_cost - material_cost
		margin_pct = round((margin / invoiced) * 100.0, 2) if invoiced > 0 else 0.0

		data.append(
			{
				"project": p.name,
				"project_name": p.project_name,
				"customer": p.customer,
				"solar_project_stage": p.solar_project_stage,
				"system_capacity_kw": flt(p.system_capacity_kw),
				"contract_value": contract_val,
				"invoiced_revenue": invoiced,
				"received_amount": received,
				"outstanding_receivable": outstanding,
				"billed_purchases": billed_purchases,
				"purchase_cost": purchase_cost,
				"material_cost": material_cost,
				"gross_margin": margin,
				"margin_pct": margin_pct,
			}
		)

	return columns, data
