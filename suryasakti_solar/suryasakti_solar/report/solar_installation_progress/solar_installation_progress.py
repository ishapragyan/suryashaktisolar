import frappe
from frappe import _


def execute(filters=None):
	filters = frappe._dict(filters or {})
	columns = [
		{"fieldname": "name", "label": _("Installation"), "fieldtype": "Link", "options": "Solar Installation", "width": 140},
		{"fieldname": "project", "label": _("Solar Project"), "fieldtype": "Link", "options": "Solar Project", "width": 140},
		{"fieldname": "customer", "label": _("Customer"), "fieldtype": "Link", "options": "Customer", "width": 150},
		{"fieldname": "stage", "label": _("Stage"), "fieldtype": "Data", "width": 175},
		{"fieldname": "completion_percentage", "label": _("Checklist %"), "fieldtype": "Percent", "width": 100},
		{"fieldname": "team_leader", "label": _("Team Leader"), "fieldtype": "Link", "options": "Employee", "width": 130},
		{"fieldname": "planned_completion", "label": _("Planned Date"), "fieldtype": "Date", "width": 110},
		{"fieldname": "actual_completion", "label": _("Actual Date"), "fieldtype": "Date", "width": 110},
		{"fieldname": "qc_result", "label": _("Latest QC"), "fieldtype": "Data", "width": 120},
		{"fieldname": "commissioning_status", "label": _("Commissioning"), "fieldtype": "Data", "width": 120},
		{"fieldname": "handover_status", "label": _("Handover"), "fieldtype": "Data", "width": 110},
	]

	query_filters = {}
	if filters.get("project"):
		query_filters["project"] = filters.project
	if filters.get("stage"):
		query_filters["stage"] = filters.stage
	if filters.get("team_leader"):
		query_filters["team_leader"] = filters.team_leader

	installations = frappe.get_list(
		"Solar Installation",
		filters=query_filters,
		fields=[
			"name",
			"project",
			"customer",
			"stage",
			"completion_percentage",
			"team_leader",
			"planned_completion",
			"actual_completion",
		],
		order_by="modified desc",
		limit_page_length=0,
	)
	if not installations:
		return columns, []

	inst_names = [i.name for i in installations]
	qc_map = {
		r.installation: r.inspection_result
		for r in frappe.get_all(
			"Installation Inspection",
			filters={"installation": ["in", inst_names]},
			fields=["installation", "inspection_result"],
			order_by="creation asc",
		)
	}
	com_map = {
		r.installation: r.status
		for r in frappe.get_all(
			"Solar Commissioning",
			filters={"installation": ["in", inst_names]},
			fields=["installation", "status"],
			order_by="creation asc",
		)
	}
	hnd_map = {
		r.installation: r.status
		for r in frappe.get_all(
			"Solar Handover",
			filters={"installation": ["in", inst_names]},
			fields=["installation", "status"],
			order_by="creation asc",
		)
	}

	data = [
		{
			**row,
			"qc_result": qc_map.get(row.name, "Pending"),
			"commissioning_status": com_map.get(row.name, "Not Started"),
			"handover_status": hnd_map.get(row.name, "Pending"),
		}
		for row in installations
	]
	return columns, data
