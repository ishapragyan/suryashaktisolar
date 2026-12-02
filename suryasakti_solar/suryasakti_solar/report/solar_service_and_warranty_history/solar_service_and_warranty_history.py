import frappe
from frappe import _


def execute(filters=None):
	filters = frappe._dict(filters or {})
	columns = [
		{"fieldname": "name", "label": _("Service Request"), "fieldtype": "Link", "options": "Issue", "width": 140},
		{"fieldname": "subject", "label": _("Subject"), "fieldtype": "Data", "width": 200},
		{"fieldname": "customer", "label": _("Customer"), "fieldtype": "Link", "options": "Customer", "width": 150},
		{"fieldname": "project", "label": _("Solar Project"), "fieldtype": "Link", "options": "Solar Project", "width": 140},
		{"fieldname": "complaint_category", "label": _("Category"), "fieldtype": "Data", "width": 130},
		{"fieldname": "warranty_status", "label": _("Warranty"), "fieldtype": "Data", "width": 120},
		{"fieldname": "service_stage", "label": _("Service Stage"), "fieldtype": "Data", "width": 120},
		{"fieldname": "assigned_technician", "label": _("Technician"), "fieldtype": "Link", "options": "Employee", "width": 130},
		{"fieldname": "visit_count", "label": _("Visits"), "fieldtype": "Int", "width": 75},
		{"fieldname": "latest_visit_status", "label": _("Latest Visit"), "fieldtype": "Data", "width": 120},
		{"fieldname": "parts_used", "label": _("Parts Used"), "fieldtype": "Data", "width": 180},
	]

	query_filters = {}
	if filters.get("project"):
		query_filters["solar_project"] = filters.get("project")
	for field in ("customer", "warranty_status", "complaint_category", "service_stage"):
		if filters.get(field):
			query_filters[field] = filters.get(field)

	raw_issues = frappe.get_list(
		"Issue",
		filters=query_filters,
		fields=[
			"name",
			"subject",
			"customer",
			"solar_project as project",
			"project as erpnext_project",
			"complaint_category",
			"warranty_status",
			"service_stage",
			"assigned_technician",
		],
		order_by="modified desc",
		limit_page_length=0,
	)
	issues = [i for i in raw_issues if i.project or not i.erpnext_project]
	if not issues:
		return columns, []

	issue_names = [i.name for i in issues]
	visits = frappe.get_all(
		"Solar Service Visit",
		filters={"issue": ["in", issue_names]},
		fields=["issue", "visit_status", "parts_used_summary"],
		order_by="creation asc",
	)
	visit_stats = {}
	for v in visits:
		entry = visit_stats.setdefault(v.issue, {"count": 0, "latest": "-", "parts": []})
		entry["count"] += 1
		entry["latest"] = v.visit_status
		if v.parts_used_summary:
			entry["parts"].append(v.parts_used_summary)

	data = [
		{
			**i,
			"visit_count": visit_stats.get(i.name, {}).get("count", 0),
			"latest_visit_status": visit_stats.get(i.name, {}).get("latest", "-"),
			"parts_used": "; ".join(visit_stats.get(i.name, {}).get("parts", [])) or "-",
		}
		for i in issues
	]
	return columns, data
